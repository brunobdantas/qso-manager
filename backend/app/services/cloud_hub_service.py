"""Connected QSO hub: snapshots, QRZ-first analysis and safe remote actions."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..adapters.cloud_logs import CloudProviderError, WRLCloudAdapter, records_to_adif
from ..adapters.providers import PROVIDERS, adapter_for
from ..adif.parser import ADIFParser
from .adif_comparison_service import ADIFComparisonService
from .cloud_snapshot_store import CloudSnapshotStore
from .credential_store import CredentialStore


class CloudHubService:
    PROVIDER_ORDER = ("QRZ", "WRL", "CLUBLOG", "EQSL", "HRDLOG", "HRD")
    REMOTE_PROVIDERS = ("QRZ", "WRL", "CLUBLOG", "EQSL", "HRDLOG")
    PROVIDER_LABELS = {
        "QRZ": "QRZ", "WRL": "World Radio League", "CLUBLOG": "Club Log",
        "EQSL": "eQSL", "HRDLOG": "HRDLog.net", "HRD": "Ham Radio Deluxe",
    }
    PROVIDER_NOTES = {
        "QRZ": "Base preferencial. CRUD oficial com edição limitada a campos seguros, pré-leitura exata e preservação de confirmações.",
        "WRL": "API oficial de leitura e escrita. Contatos possuem ID estável e podem ser incluídos, corrigidos e excluídos.",
        "CLUBLOG": "Download, inclusão e exclusão em tempo real; edição limitada à correção de indicativo via QSLCALL.",
        "EQSL": "OutBox em ADIF e inclusão por interface de logger. O download é uma representação normalizada; edição/exclusão remota não é exposta.",
        "HRDLOG": "CRUD oficial por chave ADIF. Sem leitura completa por API: o snapshot é reconciliado por export ADIF.",
        "HRD": "Snapshot local importado de um arquivo ADIF do Ham Radio Deluxe. É comparado com todas as fontes online e nunca altera o arquivo original.",
    }
    LOCAL_CAPABILITIES = {"read": True, "add": False, "update": False, "delete": False}

    def __init__(self, credentials: Optional[CredentialStore] = None, snapshots: Optional[CloudSnapshotStore] = None) -> None:
        self.credentials = credentials or CredentialStore()
        self.snapshots = snapshots or CloudSnapshotStore()
        self.comparator = ADIFComparisonService()
        self._batch_backups: Dict[str, Any] = {}

    def status(self) -> Dict[str, Any]:
        providers = []
        for provider in self.PROVIDER_ORDER:
            is_local = provider not in self.REMOTE_PROVIDERS
            cred = {} if is_local else self.credentials.get(provider)
            snapshot = self.snapshots.summary(provider)
            providers.append({
                "provider": provider,
                "label": self.PROVIDER_LABELS[provider],
                "configured": bool(snapshot["records"]) if is_local else bool(cred),
                "credentials": self.credentials.masked(cred),
                "capabilities": dict(self.LOCAL_CAPABILITIES if is_local else PROVIDERS[provider].capabilities),
                "snapshot": snapshot,
                "note": self.PROVIDER_NOTES[provider],
                "truth_priority": 1 if provider == "QRZ" else 2,
                "source_kind": "local_adif" if is_local else "remote_api",
            })
        return {
            "truth_source": "QRZ",
            "truth_policy": "QRZ é a fonte preferencial, mas ausência no QRZ não é tratada como prova automática: fontes independentes e snapshots recentes podem indicar que o QRZ está desatualizado.",
            "providers": providers,
        }

    def configure(self, provider: str, values: Dict[str, Any]) -> Dict[str, Any]:
        provider = self._provider(provider)
        clean = {k: v.strip() if isinstance(v, str) else v for k, v in values.items() if v not in (None, "")}
        existing = self.credentials.get(provider)
        secret_fields = {"api_key", "password", "app_password", "key"}
        for field in secret_fields:
            if field not in clean and field in existing:
                clean[field] = existing[field]
            elif isinstance(clean.get(field), str) and clean[field].startswith("••••") and field in existing:
                clean[field] = existing[field]
        merged = {**existing, **clean}
        self.credentials.set(provider, merged)
        return next(p for p in self.status()["providers"] if p["provider"] == provider)

    def disconnect(self, provider: str) -> Dict[str, Any]:
        provider = self._provider(provider)
        self.credentials.delete(provider)
        return {"ok": True, "provider": provider}

    def test(self, provider: str) -> Dict[str, Any]:
        provider = self._provider(provider)
        with adapter_for(provider, self._credentials(provider)) as adapter:
            result = adapter.test_connection()
        return {"provider": provider, **result}

    def sync(self, provider: str) -> Dict[str, Any]:
        provider = self._provider(provider)
        if not PROVIDERS[provider].capabilities.get("read"):
            raise CloudProviderError(f"{provider} does not expose a supported full-log read API")
        with adapter_for(provider, self._credentials(provider)) as adapter:
            if hasattr(adapter, "fetch_incremental"):
                result = adapter.fetch_incremental(self.snapshots.load(provider))
            else:
                result = adapter.fetch_all()
        records = result.get("records") or []
        metadata = result.get("metadata") or {}
        metadata.update({"source": "remote_api", "coverage": metadata.get("coverage") or "API_FULL_SYNC"})
        summary = self.snapshots.save(provider, records, metadata)
        return {"ok": True, **summary}

    def sync_all(self) -> Dict[str, Any]:
        results: List[Dict[str, Any]] = []
        for provider in self.REMOTE_PROVIDERS:
            if not PROVIDERS[provider].capabilities.get("read"):
                results.append({"provider": provider, "ok": False, "skipped": True, "error": "read not supported"})
                continue
            if not self.credentials.configured(provider):
                results.append({"provider": provider, "ok": False, "skipped": True, "error": "not configured"})
                continue
            try:
                results.append(self.sync(provider))
            except Exception as exc:
                results.append({"provider": provider, "ok": False, "error": str(exc)})
        return {"results": results, "analysis": self.analysis() if self.snapshots.summary("QRZ")["records"] else None}

    def import_adif_snapshot(self, provider: str, content: str, filename: str) -> Dict[str, Any]:
        """Replace a local source snapshot with a complete ADIF export."""
        provider = self._provider(provider)
        if provider in self.REMOTE_PROVIDERS:
            raise CloudProviderError(f"{provider} must be synchronized through its remote connection")
        if not content.strip():
            raise CloudProviderError("O arquivo ADIF está vazio")
        records, errors = ADIFParser().parse(content)
        if not records:
            detail = f": {errors[0]}" if errors else ""
            raise CloudProviderError(f"Nenhum QSO válido foi encontrado no arquivo ADIF{detail}")
        backup = self.snapshots.backup(provider)
        metadata = {
            "source": "local_adif",
            "coverage": "FULL_EXPORT",
            "filename": (filename or "ham-radio-deluxe.adi")[:255],
            "parse_errors": errors[:20],
        }
        summary = self.snapshots.save(provider, records, metadata)
        return {"ok": True, **summary, "backup": str(backup) if backup else None, "parse_errors": errors[:20]}

    def analysis(self) -> Dict[str, Any]:
        qrz = self.snapshots.load("QRZ")
        qrz_records = qrz.get("records") or []
        if not qrz_records:
            return {
                "ready": False,
                "reason": "Sincronize o QRZ primeiro. Ele é a base preferencial da análise.",
                "summary": {"qrz_records": 0, "qrz_stale_candidates": 0, "missing_elsewhere": 0, "field_differences": 0, "probable_duplicates": 0},
                "pairwise": {}, "qrz_stale_candidates": [], "missing_elsewhere": [], "field_differences": [], "probable_duplicates": [],
            }

        qrz_adif = records_to_adif(qrz_records)
        pairwise: Dict[str, Any] = {}
        stale_groups: Dict[tuple, Dict[str, Any]] = {}
        missing_elsewhere: List[Dict[str, Any]] = []
        fields: List[Dict[str, Any]] = []
        duplicates: List[Dict[str, Any]] = []

        for provider in self.PROVIDER_ORDER:
            if provider == "QRZ":
                continue
            snapshot = self.snapshots.load(provider)
            rows = snapshot.get("records") or []
            if not rows:
                continue
            comparison = self.comparator.compare(
                qrz_adif, records_to_adif(rows), "QRZ", provider,
                "API_FULL_SYNC", "API_FULL_SYNC", "qrz snapshot", f"{provider.lower()} snapshot",
            )
            pairwise[provider] = comparison

            for item in comparison.get("missing_in_a", []):
                key = self._evidence_key(item)
                group = stale_groups.setdefault(key, {
                    **item, "sources": [], "source_indexes": {}, "evidence_count": 0, "assessment": "QRZ_MAY_BE_STALE",
                })
                if provider not in group["sources"]:
                    group["sources"].append(provider)
                    group["source_indexes"][provider] = item.get("index")
                    group["evidence_count"] = len(group["sources"])

            for item in comparison.get("missing_in_b", []):
                missing_elsewhere.append({**item, "target": provider, "qrz_index": item.get("index"), "assessment": "TARGET_MAY_BE_STALE"})

            for item in comparison.get("field_differences", []):
                fields.append({**item, "provider": provider, "preferred_source": "QRZ"})

            for item in comparison.get("probable_duplicates", []):
                if item.get("source") == provider:
                    duplicates.append(item)

        stale_candidates = []
        for group in stale_groups.values():
            count = group.get("evidence_count", 0)
            group["assessment"] = "QRZ_LIKELY_STALE" if count >= 2 else "QRZ_MAY_BE_STALE"
            group["confidence"] = "HIGH" if count >= 2 else "REVIEW"
            group["reason"] = (
                f"Ausente no QRZ e corroborado por {count} fontes independentes: {', '.join(group['sources'])}."
                if count >= 2 else
                f"Ausente no QRZ, mas presente em {group['sources'][0]}. Revisar antes de adicionar à base preferencial."
            )
            stale_candidates.append(group)

        stale_candidates.sort(key=lambda x: (x.get("date") or "", x.get("time") or ""), reverse=True)
        missing_elsewhere.sort(key=lambda x: (x.get("date") or "", x.get("time") or ""), reverse=True)
        fields.sort(key=lambda x: (x.get("date") or "", x.get("time") or ""), reverse=True)

        return {
            "ready": True,
            "truth_source": "QRZ",
            "truth_note": "QRZ orienta o valor canônico, mas o sistema destaca evidências de desatualização em vez de apagar divergências automaticamente.",
            "snapshot_freshness": {p: self.snapshots.summary(p) for p in self.PROVIDER_ORDER},
            "summary": {
                "qrz_records": len(qrz_records),
                "qrz_stale_candidates": len(stale_candidates),
                "qrz_likely_stale": sum(1 for x in stale_candidates if x["assessment"] == "QRZ_LIKELY_STALE"),
                "missing_elsewhere": len(missing_elsewhere),
                "field_differences": len(fields),
                "probable_duplicates": len(duplicates),
            },
            "qrz_stale_candidates": stale_candidates,
            "missing_elsewhere": missing_elsewhere,
            "field_differences": fields,
            "probable_duplicates": duplicates,
            "pairwise": pairwise,
        }

    def search(self, call: str = "", limit: int = 200) -> Dict[str, Any]:
        call = call.strip().upper()
        rows: List[Dict[str, Any]] = []
        for provider in self.PROVIDER_ORDER:
            snapshot = self.snapshots.load(provider)
            for index, record in enumerate(snapshot.get("records") or []):
                rec_call = str(record.get("CALL") or "").upper()
                if call and call not in rec_call:
                    continue
                rows.append({"provider": provider, "index": index, "external_id": self._external_id(provider, record), "record": record})
                if len(rows) >= max(1, min(limit, 2000)):
                    return {"items": rows, "truncated": True}
        return {"items": rows, "truncated": False}

    def record(self, provider: str, index: int) -> Dict[str, Any]:
        provider = self._provider(provider)
        rows = self.snapshots.load(provider).get("records") or []
        if index < 0 or index >= len(rows):
            raise LookupError(f"{provider} snapshot record not found")
        row = rows[index]
        return {"provider": provider, "index": index, "external_id": self._external_id(provider, row), "record": row}

    def _backup(self, provider: str, batch: bool):
        """Copy the snapshot before a write; a batch needs only one copy.

        Within a batch the local snapshot does not change until the end, so
        copying it again for every QSO would only fill the disk.
        """
        if batch and provider in self._batch_backups:
            return self._batch_backups[provider]
        saved = self.snapshots.backup(provider)
        if batch:
            self._batch_backups[provider] = saved
        return saved

    def publish(
        self,
        source: str,
        index: int,
        target: str,
        confirm: bool = False,
        defer_snapshot: bool = False,
    ) -> Dict[str, Any]:
        source = self._provider(source)
        target = self._provider(target)
        if source == target:
            raise CloudProviderError("Source and target must be different")
        if not confirm:
            return {"dry_run": True, "source": source, "target": target, "qso": self.record(source, index), "capabilities": PROVIDERS[target].capabilities}
        if target not in self.REMOTE_PROVIDERS or not PROVIDERS[target].capabilities.get("add"):
            raise CloudProviderError(f"{target} does not support add")
        row = self.record(source, index)["record"]
        backup = self._backup(target, defer_snapshot)
        with adapter_for(target, self._credentials(target)) as adapter:
            result = adapter.add_qso(row)
            verification = None
            if target == "QRZ" and result.get("external_id") and hasattr(adapter, "fetch_logids"):
                verification = adapter.fetch_logids([str(result["external_id"])])
                if not verification.get("verified"):
                    raise CloudProviderError("QRZ insert returned success but exact re-FETCH verification failed")
        if target == "HRDLOG":
            patch = {"op": "append", "record": dict(row)}
        elif target == "WRL":
            patch = self._wrl_upsert_patch(result.get("data"))
        else:
            patch = None
        if patch and not defer_snapshot:
            self.apply_snapshot_patches(target, [patch])
        return {
            "ok": True, "source": source, "target": target,
            "backup": str(backup) if backup else None, "result": result,
            "verification": verification, "needs_resync": patch is None,
            "snapshot_patch": patch,
        }

    def update_remote(
        self,
        provider: str,
        index: int,
        changes: Dict[str, Any],
        confirm: bool = False,
        defer_snapshot: bool = False,
    ) -> Dict[str, Any]:
        provider = self._provider(provider)
        item = self.record(provider, index)
        if not PROVIDERS[provider].capabilities.get("update"):
            raise CloudProviderError(f"{provider} remote update is intentionally unavailable")
        if not confirm:
            return {"dry_run": True, "provider": provider, "qso": item, "changes": changes}
        capabilities = PROVIDERS[provider].capabilities
        external_id = item.get("external_id")
        if capabilities.get("requires_external_id") and not external_id:
            raise CloudProviderError(f"{provider} record has no stable external id")
        backup = self._backup(provider, defer_snapshot)
        patch = None
        with adapter_for(provider, self._credentials(provider)) as adapter:
            result = adapter.update_qso(external_id or "", changes, record=item["record"])
            if provider == "WRL":
                patch = self._wrl_upsert_patch(result.get("data"))
                if patch is None:
                    try:
                        patch = self._wrl_upsert_patch(adapter.get_contact(external_id or ""))
                    except CloudProviderError:
                        patch = None  # Fall back to a full download.
        if provider == "HRDLOG":
            patch = {"op": "update", "index": index, "changes": dict(changes)}
        if patch and not defer_snapshot:
            self.apply_snapshot_patches(provider, [patch])
        return {
            "ok": True, "backup": str(backup) if backup else None, "result": result,
            "needs_resync": patch is None, "snapshot_patch": patch,
        }

    def delete_remote(
        self,
        provider: str,
        index: int,
        confirm: bool = False,
        defer_snapshot: bool = False,
    ) -> Dict[str, Any]:
        provider = self._provider(provider)
        item = self.record(provider, index)
        if not PROVIDERS[provider].capabilities.get("delete"):
            raise CloudProviderError(f"{provider} remote delete is intentionally unavailable")
        if not confirm:
            return {"dry_run": True, "provider": provider, "qso": item}
        backup = self._backup(provider, defer_snapshot)
        with adapter_for(provider, self._credentials(provider)) as adapter:
            result = adapter.delete_qso(item.get("external_id") or "", record=item["record"])
        if provider == "HRDLOG":
            patch = {"op": "delete", "index": index}
        elif provider == "WRL" and item.get("external_id"):
            patch = {"op": "remove", "id": str(item["external_id"])}
        else:
            patch = None
        if patch and not defer_snapshot:
            self.apply_snapshot_patches(provider, [patch])
        return {
            "ok": True, "backup": str(backup) if backup else None, "result": result,
            "needs_resync": patch is None, "snapshot_patch": patch,
        }

    @staticmethod
    def _wrl_upsert_patch(contact: Any) -> Optional[Dict[str, Any]]:
        """The contact WRL returned after a write, in the same shape a download gives.

        WRL answers POST and PATCH with the whole stored contact, so the local
        snapshot can take it as is instead of downloading the whole log again
        (about two minutes for 28 thousand QSOs at 120 reads a minute).
        """
        if not isinstance(contact, dict) or not contact.get("id") or not contact.get("timestamp"):
            return None
        return {"op": "upsert", "record": WRLCloudAdapter._to_record(contact)}

    def _apply_wrl_patches(self, patches: List[Dict[str, Any]]) -> Dict[str, Any]:
        payload = self.snapshots.load("WRL")
        records = list(payload.get("records") or [])
        removed = {str(p.get("id")) for p in patches if p.get("op") == "remove" and p.get("id")}
        upserts: Dict[str, Dict[str, Any]] = {}
        for patch in patches:
            record = dict(patch.get("record") or {})
            if patch.get("op") == "upsert" and record.get("APP_WRL_ID"):
                upserts[str(record["APP_WRL_ID"])] = record
                removed.discard(str(record["APP_WRL_ID"]))
        kept: List[Dict[str, Any]] = []
        for record in records:
            wrl_id = str(record.get("APP_WRL_ID") or "")
            if wrl_id in removed:
                continue
            if wrl_id in upserts:
                record = upserts.pop(wrl_id)
            kept.append(record)
        kept.extend(upserts.values())
        kept.sort(key=lambda r: (str(r.get("QSO_DATE") or ""), str(r.get("TIME_ON") or "")), reverse=True)
        metadata = {
            **dict(payload.get("metadata") or {}),
            "last_managed_writes": len(patches),
        }
        summary = self.snapshots.save("WRL", kept, metadata)
        from .qso_manager_workspace import QSOManagerWorkspace
        QSOManagerWorkspace.invalidate_cache()
        return {"ok": True, **summary}

    def apply_snapshot_patches(self, provider: str, patches: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Apply confirmed write-only-provider changes atomically to its snapshot."""
        provider = self._provider(provider)
        if provider == "WRL":
            return self._apply_wrl_patches(patches)
        if provider != "HRDLOG":
            raise CloudProviderError("Managed snapshot patches are currently supported only for HRDLog")
        payload = self.snapshots.load(provider)
        records = list(payload.get("records") or [])
        updates = [p for p in patches if p.get("op") == "update"]
        deletes = [p for p in patches if p.get("op") == "delete"]
        appends = [p for p in patches if p.get("op") == "append"]
        for patch in updates:
            index = int(patch.get("index", -1))
            if 0 <= index < len(records):
                records[index] = {**records[index], **dict(patch.get("changes") or {})}
        for index in sorted({int(p.get("index", -1)) for p in deletes}, reverse=True):
            if 0 <= index < len(records):
                records.pop(index)
        for patch in appends:
            record = dict(patch.get("record") or {})
            if record:
                record["APP_QSOMANAGER_HRDLOG_STATUS"] = "managed_online"
                records.append(record)
        metadata = {
            **dict(payload.get("metadata") or {}),
            "source": "hrdlog_bootstrap_plus_online_crud",
            "coverage": "FULL_EXPORT",
            "managed_after_bootstrap": True,
            "last_managed_writes": len(patches),
        }
        summary = self.snapshots.save(provider, records, metadata)
        from .qso_manager_workspace import QSOManagerWorkspace
        QSOManagerWorkspace.invalidate_cache()
        return {"ok": True, **summary}

    @staticmethod
    def _evidence_key(item: Dict[str, Any]) -> tuple:
        time = str(item.get("time") or "")
        return (str(item.get("call") or "").upper(), item.get("date"), time[:5], str(item.get("band") or "").upper(), str(item.get("mode") or "").upper())

    @staticmethod
    def _external_id(provider: str, record: Dict[str, Any]) -> Optional[str]:
        keys = {"QRZ": ("APP_QRZLOG_LOGID", "QSO_ID"), "WRL": ("APP_WRL_ID",), "CLUBLOG": ("APP_CLUBLOG_QSO_ID",), "EQSL": ("APP_EQSL_ID",)}.get(provider, ())
        for key in keys:
            value = record.get(key)
            if value not in (None, ""):
                return str(value)
        return None

    def _credentials(self, provider: str) -> Dict[str, Any]:
        value = self.credentials.get(provider)
        if not value:
            raise CloudProviderError(f"{provider} is not configured")
        return value

    @classmethod
    def _provider(cls, provider: str) -> str:
        name = provider.strip().upper()
        if name not in cls.PROVIDER_ORDER:
            raise CloudProviderError(f"Unsupported provider: {provider}")
        return name
