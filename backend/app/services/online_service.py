"""Online provider service used by the QSO Manager product facade.

This layer keeps the v7 desktop intact while exposing the online-only model used
by the new mobile experience.  HRD local is intentionally excluded here.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from typing import Any, Dict, List, Optional

from ..adapters.cloud_logs import CloudProviderError, records_to_adif
from ..adapters.providers import PROVIDERS
from ..adapters.online_providers import EQSLInboxAdapter, HRDLogCloudAdapter, LoTWConfirmationAdapter
from ..adif.parser import ADIFParser
from ..core.version import __version__
from .advanced_analysis_service import AdvancedAnalysisService
from .award_master_session import AwardMasterSession
from .cloud_hub_fast_service import CloudHubService
from .cloud_snapshot_store import CloudSnapshotStore
from .credential_store import CredentialStore
from .fast_adif_comparison_service import FastADIFComparisonService
from .integrity_service import IntegrityStore
from .qso_manager_activity import QSOManagerActivityStore
from .qso_manager_workspace import QSOManagerWorkspace
from .review_queue import ReviewDecisions, cause_of, changes_of, groups_of, queue_key, signature_of



class OnlineService:
    LOG_PROVIDERS = ("QRZ", "WRL", "CLUBLOG", "EQSL", "HRDLOG")
    _provider_sync_locks_guard = threading.Lock()
    _provider_sync_locks: Dict[str, threading.Lock] = {}
    SYNC_PROVIDERS = ("QRZ", "WRL", "CLUBLOG", "EQSL", "EQSL_INBOX", "LOTW")
    DISPLAY_ORDER = ("QRZ", "WRL", "CLUBLOG", "EQSL", "EQSL_INBOX", "LOTW", "HRDLOG")

    LABELS = {
        "QRZ": "QRZ",
        "WRL": "World Radio League",
        "CLUBLOG": "Club Log",
        "EQSL": "eQSL OutBox",
        "EQSL_INBOX": "eQSL Inbox",
        "LOTW": "LoTW",
        "HRDLOG": "HRDLog.net",
    }

    NOTES = {
        "QRZ": "Logbook online completo; referência preferencial de consolidação.",
        "WRL": "Logbook online completo via Developer API.",
        "CLUBLOG": "Log online completo; download e publicação pelos endpoints do Club Log.",
        "EQSL": "OutBox online: QSOs enviados ao eQSL.",
        "EQSL_INBOX": "Inbox online: evidências de eQSLs recebidos.",
        "LOTW": "Log LoTW completo (QSOs aceitos + confirmações), com atualização incremental pelos cursores oficiais.",
        "HRDLOG": "CRUD oficial por chave ADIF. A leitura completa continua por reconciliação de um export ADIF.",
    }

    def __init__(
        self,
        credentials: Optional[CredentialStore] = None,
        snapshots: Optional[CloudSnapshotStore] = None,
    ) -> None:
        self.credentials = credentials or CredentialStore()
        self.snapshots = snapshots or CloudSnapshotStore()
        self.hub = CloudHubService(credentials=self.credentials, snapshots=self.snapshots)
        self.matcher = FastADIFComparisonService()
        self.advanced = AdvancedAnalysisService()

    @staticmethod
    def _normalize_provider(provider: str) -> str:
        name = str(provider or "").strip().upper()
        if name not in OnlineService.DISPLAY_ORDER:
            raise CloudProviderError(f"Unsupported provider: {provider}")
        return name

    def _credentials_for(self, provider: str) -> Dict[str, Any]:
        if provider == "EQSL_INBOX":
            return self.credentials.get("EQSL")
        return self.credentials.get(provider)

    def _configured(self, provider: str) -> bool:
        if provider == "EQSL_INBOX":
            return self.credentials.configured("EQSL")
        return self.credentials.configured(provider)

    def _capabilities(self, provider: str) -> Dict[str, Any]:
        if provider == "LOTW":
            return dict(LoTWConfirmationAdapter.capabilities)
        if provider == "EQSL_INBOX":
            return dict(EQSLInboxAdapter.capabilities)
        if provider == "HRDLOG":
            return dict(HRDLogCloudAdapter.capabilities)
        adapter = PROVIDERS.get(provider)
        return dict(adapter.capabilities) if adapter else {"read": False, "add": False, "update": False, "delete": False}

    def status(self) -> Dict[str, Any]:
        rows: List[Dict[str, Any]] = []
        for provider in self.DISPLAY_ORDER:
            credential_provider = "EQSL" if provider == "EQSL_INBOX" else provider
            creds = self.credentials.get(credential_provider)
            snapshot = self.snapshots.summary(provider)
            configured = self._configured(provider)
            rows.append({
                "provider": provider,
                "label": self.LABELS[provider],
                "configured": configured,
                "credentials": self.credentials.masked(creds),
                "snapshot": snapshot,
                "capabilities": self._capabilities(provider),
                "note": self.NOTES[provider],
                "source_kind": (
                    "hybrid_bootstrap_upload" if provider == "HRDLOG"
                    else "confirmation_api" if provider == "EQSL_INBOX"
                    else "remote_api"
                ),
                "comparison_role": (
                    "log_and_qsl_evidence" if provider == "LOTW"
                    else "qsl_evidence" if provider == "EQSL_INBOX"
                    else "log"
                ),
            })
        return {
            "version": __version__,
            "mobile_policy": "online_only",
            "truth_source": "QRZ",
            "providers": rows,
            "hrd_local_in_mobile": False,
            "hrdlog_policy": {
                "full_read_api": False,
                "bootstrap": "ADIF",
                "online_update": "realtime insert/update/delete by ADIF key",
                "direct_site_changes_detected": False,
            },
        }

    def configure(self, provider: str, values: Dict[str, Any]) -> Dict[str, Any]:
        provider = self._normalize_provider(provider)
        if provider == "EQSL_INBOX":
            provider = "EQSL"
        clean = {k: v.strip() if isinstance(v, str) else v for k, v in values.items() if v not in (None, "")}
        existing = self.credentials.get(provider)
        secret_fields = {"api_key", "password", "app_password", "key", "upload_code", "code"}
        for field in secret_fields:
            if field not in clean and field in existing:
                clean[field] = existing[field]
            elif isinstance(clean.get(field), str) and clean[field].startswith("••••") and field in existing:
                clean[field] = existing[field]
        self.credentials.set(provider, {**existing, **clean})
        return next(row for row in self.status()["providers"] if row["provider"] == provider)

    def disconnect(self, provider: str) -> Dict[str, Any]:
        provider = self._normalize_provider(provider)
        target = "EQSL" if provider == "EQSL_INBOX" else provider
        self.credentials.delete(target)
        return {"ok": True, "provider": target}

    def _adapter(self, provider: str):
        creds = self._credentials_for(provider)
        if not creds:
            raise CloudProviderError(f"{self.LABELS[provider]} is not configured")
        if provider == "LOTW":
            return LoTWConfirmationAdapter(creds)
        if provider == "EQSL_INBOX":
            return EQSLInboxAdapter(creds)
        if provider == "HRDLOG":
            return HRDLogCloudAdapter(creds)
        from ..adapters.providers import adapter_for
        return adapter_for(provider, creds)

    def test(self, provider: str) -> Dict[str, Any]:
        provider = self._normalize_provider(provider)
        with self._adapter(provider) as adapter:
            result = adapter.test_connection()
        return {"provider": provider, **result}

    @classmethod
    def _sync_lock(cls, provider: str) -> threading.Lock:
        with cls._provider_sync_locks_guard:
            lock = cls._provider_sync_locks.get(provider)
            if lock is None:
                lock = threading.Lock()
                cls._provider_sync_locks[provider] = lock
            return lock

    def sync(self, provider: str, progress=None, force_full: bool = False) -> Dict[str, Any]:
        provider = self._normalize_provider(provider)
        if provider == "HRDLOG":
            raise CloudProviderError("HRDLog uses ADIF bootstrap + realtime inserts; it has no supported full-log read sync")
        # Prevent two UI actions from downloading/writing the same provider
        # snapshot concurrently. Different providers still run in parallel.
        with self._sync_lock(provider):
            with self._adapter(provider) as adapter:
                if provider == "LOTW" and hasattr(adapter, "fetch_incremental"):
                    previous = self.snapshots.load("LOTW")
                    result = adapter.fetch_incremental(previous)
                elif provider == "WRL" and hasattr(adapter, "fetch_incremental"):
                    previous = self.snapshots.load("WRL")
                    result = adapter.fetch_incremental(
                        previous,
                        progress_callback=progress,
                        force_full=force_full,
                    )
                elif provider == "WRL" and progress is not None:
                    result = adapter.fetch_all(progress_callback=progress)
                else:
                    result = adapter.fetch_all()
            metadata = dict(result.get("metadata") or {})
            metadata.setdefault("coverage", "API_FULL_SYNC")
            metadata.setdefault("source", "remote_api")
            summary = self.snapshots.save(provider, result.get("records") or [], metadata)
            QSOManagerWorkspace.invalidate_cache()
            return {"ok": True, **summary}

    def sync_all(self) -> Dict[str, Any]:
        """Synchronize independent remote providers concurrently.

        This keeps the legacy blocking API compatible while removing the old
        one-provider-at-a-time bottleneck. The desktop uses the observable
        background coordinator for live progress; other clients still benefit
        from the same parallel execution here.
        """
        configured = [p for p in self.SYNC_PROVIDERS if self._configured(p)]
        by_provider: Dict[str, Dict[str, Any]] = {
            p: {"provider": p, "ok": False, "skipped": True, "error": "not configured"}
            for p in self.SYNC_PROVIDERS
            if p not in configured
        }
        workers = min(6, max(1, len(configured)))
        if configured:
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="qso-sync") as executor:
                futures = {executor.submit(self.sync, provider): provider for provider in configured}
                for future in as_completed(futures):
                    provider = futures[future]
                    try:
                        by_provider[provider] = future.result()
                    except Exception as exc:
                        by_provider[provider] = {"provider": provider, "ok": False, "error": str(exc)}
        results = [by_provider[p] for p in self.SYNC_PROVIDERS]
        QSOManagerWorkspace.invalidate_cache()
        return {"results": results, "dashboard": self.dashboard(), "parallelism": workers if configured else 0}

    def import_hrdlog_adif(self, content: str, filename: str = "hrdlog.adi") -> Dict[str, Any]:
        if not str(content or "").strip():
            raise CloudProviderError("O ADIF do HRDLog está vazio")
        records, errors = ADIFParser().parse(content)
        if not records:
            raise CloudProviderError("Nenhum QSO válido foi encontrado no ADIF do HRDLog")
        backup = self.snapshots.backup("HRDLOG")
        summary = self.snapshots.save("HRDLOG", records, {
            "source": "hrdlog_bootstrap_adif",
            "coverage": "FULL_EXPORT",
            "filename": (filename or "hrdlog.adi")[:255],
            "parse_errors": errors[:20],
            "managed_after_bootstrap": True,
        })
        QSOManagerWorkspace.invalidate_cache()
        return {
            "ok": True,
            **summary,
            "backup": str(backup) if backup else None,
            "parse_errors": errors[:20],
        }

    def hrdlog_plan(self, limit: int = 5000) -> Dict[str, Any]:
        qrz_records = self.snapshots.load("QRZ").get("records") or []
        hrd_records = self.snapshots.load("HRDLOG").get("records") or []
        if not qrz_records:
            raise CloudProviderError("Sincronize o QRZ antes de calcular atualizações do HRDLog")
        if self.snapshots.summary("HRDLOG").get("downloaded_at") is None:
            raise CloudProviderError("Importe primeiro um ADIF completo do HRDLog para criar a base de comparação")

        qrz_norm = self.matcher._normalize(qrz_records, "QRZ")
        hrd_norm = self.matcher._normalize(hrd_records, "HRDLOG")
        matched, unmatched_qrz, _unmatched_hrd, review = self.matcher._match(qrz_norm, hrd_norm)
        review_indexes = {left.index for left, _right, _evidence in review}
        duplicate_indexes = {
            index
            for group in self.matcher._probable_duplicates(qrz_norm)
            for index in (group.get("indexes") or [])
        }
        safe = [
            q for q in unmatched_qrz
            if q.index not in review_indexes and q.index not in duplicate_indexes
        ]
        blocked = [q for q in unmatched_qrz if q.index in review_indexes or q.index in duplicate_indexes]
        limit = max(1, min(int(limit), 5000))
        return {
            "qrz_records": len(qrz_records),
            "known_hrdlog_records": len(hrd_records),
            "matched": len(matched),
            "safe_missing": len(safe),
            "blocked_for_review": len(blocked),
            "candidates": [
                {**self.matcher._qso_view(q), "qrz_index": q.index}
                for q in safe[:limit]
            ],
            "truncated": len(safe) > limit,
            "policy": "Somente ausências de alta confiança; candidatos próximos e duplicidades não são enviados automaticamente.",
        }

    def push_hrdlog_missing(self, confirm: bool = False, limit: int = 500) -> Dict[str, Any]:
        plan = self.hrdlog_plan(limit=limit)
        if not confirm:
            return {"dry_run": True, **plan}
        if not self.credentials.configured("HRDLOG"):
            raise CloudProviderError("Configure Callsign + Upload Code do HRDLog antes do envio")

        qrz_records = self.snapshots.load("QRZ").get("records") or []
        known = list(self.snapshots.load("HRDLOG").get("records") or [])
        sent = []
        errors = []
        with HRDLogCloudAdapter(self.credentials.get("HRDLOG")) as adapter:
            for candidate in plan["candidates"]:
                index = int(candidate["qrz_index"])
                if index < 0 or index >= len(qrz_records):
                    continue
                record = dict(qrz_records[index])
                try:
                    result = adapter.add_qso(record)
                    record["APP_QSOMANAGER_HRDLOG_STATUS"] = result.get("status")
                    known.append(record)
                    sent.append({
                        "qrz_index": index,
                        "call": record.get("CALL"),
                        "status": result.get("status"),
                    })
                except Exception as exc:
                    errors.append({"qrz_index": index, "call": record.get("CALL"), "error": str(exc)})

        if sent:
            old = self.snapshots.load("HRDLOG").get("metadata") or {}
            metadata = {
                **old,
                "source": "hrdlog_bootstrap_plus_online",
                "coverage": "FULL_EXPORT",
                "managed_after_bootstrap": True,
                "online_managed_records": int(old.get("online_managed_records") or 0) + len(sent),
            }
            self.snapshots.save("HRDLOG", known, metadata)
            QSOManagerWorkspace.invalidate_cache()

        return {
            "ok": not errors,
            "attempted": len(plan["candidates"]),
            "sent_or_already_remote": len(sent),
            "errors": errors,
            "items": sent,
            "remaining_hint": max(0, int(plan["safe_missing"]) - len(sent)),
        }

    def _workspace(self) -> QSOManagerWorkspace:
        # The workspace shares our snapshot root/credentials.
        return QSOManagerWorkspace(hub=self.hub)

    def qsl_analysis(self) -> Dict[str, Any]:
        qrz = self.snapshots.load("QRZ").get("records") or []
        if not qrz:
            return {
                "ready": False,
                "summary": {"actionable_proposals": 0, "matched_confirmation_groups": 0, "unmatched_evidence": 0},
                "proposals": [],
                "confirmation_matrix": [],
                "conflicts": [],
                "unmatched_evidence": [],
            }
        evidence = []
        eqsl = self.snapshots.load("EQSL_INBOX").get("records") or []
        lotw = self.snapshots.load("LOTW").get("records") or []
        if eqsl:
            evidence.append({
                "source": "EQSL_INBOX",
                "content": records_to_adif(eqsl),
                "coverage": "API_FULL_SYNC",
                "kind": "EQSL",
                "assume_received": True,
            })
        if lotw:
            evidence.append({
                "source": "LOTW",
                "content": records_to_adif(lotw),
                "coverage": "API_FULL_SYNC",
                "kind": "LOTW",
                "assume_received": True,
            })
        if not evidence:
            return {
                "ready": False,
                "summary": {"actionable_proposals": 0, "matched_confirmation_groups": 0, "unmatched_evidence": 0},
                "proposals": [],
                "confirmation_matrix": [],
                "conflicts": [],
                "unmatched_evidence": [],
            }
        result = self.advanced.analyze_qsl({
            "source": "QRZ",
            "content": records_to_adif(qrz),
            "coverage": "API_FULL_SYNC",
        }, evidence)
        result["ready"] = True
        return result

    # The full analysis takes seconds on a large log; keep the last result while
    # the snapshots it came from are unchanged.
    _qsl_lock = threading.RLock()
    _qsl_cache: Optional[tuple] = None

    def qsl_page(self, limit: int = 100, offset: int = 0, service: str = "", q: str = "") -> Dict[str, Any]:
        """QSL analysis for the UI: the summary plus one page of proposals."""
        signature = [str(self.snapshots.root.resolve())]
        for provider in ("QRZ", "EQSL_INBOX", "LOTW"):
            try:
                stat = self.snapshots._path(provider).stat()
                signature.append((provider, stat.st_mtime_ns, stat.st_size))
            except FileNotFoundError:
                signature.append((provider, None, None))
        with OnlineService._qsl_lock:
            cached = OnlineService._qsl_cache
            if cached is None or cached[0] != signature:
                result = self.qsl_analysis()
                cached = (signature, {
                    "ready": result.get("ready"),
                    "summary": result.get("summary") or {},
                    "proposals": [
                        {k: v for k, v in item.items() if k != "matches"}
                        for item in result.get("proposals") or []
                    ],
                })
                OnlineService._qsl_cache = cached
        analysis = cached[1]
        service, q = service.strip().upper(), q.strip().upper()
        rows = [
            item for item in analysis["proposals"]
            if (not service or item.get("service") == service)
            and (not q or q in str((item.get("qso") or {}).get("call") or "").upper())
        ]
        offset = max(0, int(offset))
        limit = max(1, min(int(limit), 500))
        return {
            "ready": analysis["ready"],
            "summary": analysis["summary"],
            "proposals": rows[offset:offset + limit],
            "proposals_total": len(rows),
            "offset": offset,
        }

    def issues(
        self,
        limit: int = 100,
        qsl_result: Optional[Dict[str, Any]] = None,
        offset: int = 0,
        kind: str = "",
        q: str = "",
        cause: str = "",
    ) -> Dict[str, Any]:
        found = self._review_items()
        issues = [entry["item"] for entry in found["open"]]
        limit = max(1, min(int(limit), 1000))
        offset = max(0, int(offset))
        kind, q = kind.strip().upper(), q.strip().upper()
        # Filter before paging: a rare kind must not depend on being recent.
        selected = [
            item for item in issues
            if (not kind or kind in item["types"])
            and (not cause or item["cause"] == cause)
            and (not q or q in str(item["call"] or "").upper())
        ]
        return {
            "total": len(issues),
            "counts": found["counts"],
            "groups": groups_of(issues),
            "filtered_total": len(selected),
            "offset": offset,
            "items": selected[offset:offset + limit],
            "truncated": len(selected) > offset + limit,
            "definition": "Um item por QSO; QSL e diferenças somente informativas não entram nas pendências.",
        }

    def _review_decisions(self) -> ReviewDecisions:
        return ReviewDecisions(IntegrityStore(root=self.snapshots.root.parent))

    def _review_entry(self, workspace: Any, row: Dict[str, Any], configured_logs: set) -> Optional[Dict[str, Any]]:
        """The queue item of one QSO, or None when nothing needs review."""
        missing = [p for p in row.get("missing_in", []) if p in configured_logs]
        types = []
        messages = []
        if missing:
            types.append("MISSING")
            messages.append("Ausente em " + ", ".join(missing))
        if row.get("difference_count") and (
            row.get("difference_severity") != "INFO" or missing or row.get("duplicate")
        ):
            types.append("DIFFERENCE")
            messages.append("Campos divergentes: " + ", ".join(row.get("difference_fields") or []))
        if row.get("duplicate"):
            types.append("DUPLICATE")
            messages.append("Duplicidade provável")
        if not types:
            return None
        changes = changes_of(workspace, row)
        item = {
            "type": types[0],
            "types": types,
            "severity": "HIGH" if row.get("difference_severity") == "HIGH" else "REVIEW",
            "logical_id": row["logical_id"],
            "call": row["call"],
            "date": row["date"],
            "time": row["time"],
            "band": row["band"],
            "mode": row["mode"],
            "message": " · ".join(messages),
            "sources": row.get("providers", []),
            "missing_in": missing,
            "difference_fields": row.get("difference_fields") or [],
            "changes": changes,
        }
        item["cause"] = cause_of(item, changes)
        return {"item": item, "row": row, "signature": signature_of(row, missing, changes)}

    def _configured_logs(self, workspace: Any) -> set:
        active_logs = set(workspace.active_providers())
        return {
            p for p in self.LOG_PROVIDERS
            if p in active_logs and self.snapshots.summary(p).get("downloaded_at") is not None
        }

    def _review_items(self) -> Dict[str, Any]:
        """Every QSO that needs review, split by the user's local decisions."""
        workspace = self._workspace()
        rows, _ = workspace._cached()
        configured_logs = self._configured_logs(workspace)
        decisions = self._review_decisions()
        found: Dict[str, List[Dict[str, Any]]] = {"open": [], "kept": []}
        informational = 0
        for row in rows:
            entry = self._review_entry(workspace, row, configured_logs)
            if entry is None:
                informational += int(bool(row.get("difference_count")))
                continue
            found["kept" if decisions.is_kept(row, entry["signature"]) else "open"].append(entry)
        kinds = Counter(kind for entry in found["open"] for kind in entry["item"]["types"])
        return {
            **found,
            "counts": {
                "missing": kinds["MISSING"],
                "differences": kinds["DIFFERENCE"],
                "duplicates": kinds["DUPLICATE"],
                "informational": informational,
                "kept": len(found["kept"]),
                "qsl": sum(1 for row in rows if row.get("confirmed")),
            },
        }

    def keep_issues(
        self, cause: str = "", logical_ids: Optional[List[str]] = None, expected: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Take a group, or some QSOs, out of the queue. Local and undoable."""
        if not cause and not logical_ids:
            raise ValueError("Escolha um motivo ou ao menos um QSO")
        wanted = set(logical_ids or [])
        selected = [
            entry for entry in self._review_items()["open"]
            if (not cause or entry["item"]["cause"] == cause)
            and (not wanted or entry["item"]["logical_id"] in wanted)
        ]
        if not selected:
            raise ValueError("Nenhum QSO da fila corresponde à escolha; recalcule a Conciliação")
        if expected is not None and expected != len(selected):
            raise ValueError(
                f"A fila mudou: agora são {len(selected)} QSO(s), e não {expected}. Confira antes de decidir."
            )
        causes = {entry["item"]["cause"] for entry in selected}
        cause = causes.pop() if len(causes) == 1 else "mixed"
        for entry in selected:
            entry["key"] = queue_key(entry["row"])
        batch = self._review_decisions().keep(selected, cause, "Mantido como está e retirado da fila")
        QSOManagerActivityStore(root=self.snapshots.root.parent).append(
            "DECISION", f"{len(selected)} QSO(s) mantidos como estão e retirados da Conciliação",
            {"batch": batch, "cause": cause},
        )
        return {"batch": batch, "cause": cause, "kept": len(selected)}

    def undo_kept_issues(self, batch: str) -> Dict[str, Any]:
        restored = self._review_decisions().undo(batch)
        if not restored:
            raise ValueError("Essa decisão já foi desfeita ou não existe")
        QSOManagerActivityStore(root=self.snapshots.root.parent).append(
            "DECISION", f"{restored} QSO(s) voltaram para a Conciliação", {"batch": batch},
        )
        return {"batch": batch, "restored": restored}

    def qso_detail(self, logical_id: str) -> Dict[str, Any]:
        """One QSO with its confirmations, what needs review and its Master status."""
        workspace = self._workspace()
        detail = workspace.get(logical_id)
        row = workspace._raw(logical_id)
        entry = self._review_entry(workspace, row, self._configured_logs(workspace))
        kept = bool(entry and self._review_decisions().is_kept(row, entry["signature"]))
        return {
            **detail,
            "confirmations": self._confirmations(row),
            "review": {**entry["item"], "kept": kept} if entry else None,
            "master": self._master_status(workspace, row),
        }

    @staticmethod
    def _confirmations(row: Dict[str, Any]) -> List[Dict[str, Any]]:
        qrz = ((row.get("source_records") or {}).get("QRZ") or {}).get("record")
        if qrz is None:
            return []

        def yes(field: str) -> bool:
            return str(qrz.get(field) or "").strip().upper() in ("Y", "V")

        return [
            {"service": "LoTW", "confirmed": yes("LOTW_QSL_RCVD"), "date": qrz.get("LOTW_QSLRDATE")},
            {"service": "eQSL", "confirmed": yes("EQSL_QSL_RCVD"), "date": qrz.get("EQSL_QSLRDATE")},
            {"service": "QRZ", "confirmed": str(qrz.get("APP_QRZLOG_STATUS") or "").strip().upper() == "C",
             "date": qrz.get("APP_QRZLOG_QSLDATE")},
            {"service": "Cartão", "confirmed": yes("QSL_RCVD"), "date": qrz.get("QSLRDATE")},
        ]

    def _master_status(self, workspace: Any, row: Dict[str, Any]) -> Dict[str, Any]:
        # Every QRZ QSO goes into the Master; a build is only needed to know
        # which values it changes, so it is used when it already exists.
        if "QRZ" not in row["refs"]:
            return {"included": False, "adjustments": None}
        audit = AwardMasterSession(self.snapshots).cached_audit()
        if audit is None:
            return {"included": True, "adjustments": None}

        def same(other: Dict[str, Any]) -> bool:
            return (
                str(other.get("call") or "").upper() == row["call"]
                and str(other.get("date") or "").replace("-", "") == str(row["date"] or "").replace("-", "")
                and str(other.get("band") or "").upper() == row["band"]
            )

        # The audit has no time: with two QSOs of the same call, day and band
        # it cannot say which one was adjusted.
        if sum(1 for other in workspace._cached()[0] if same(other)) > 1:
            return {"included": True, "adjustments": None}
        return {
            "included": True,
            "adjustments": [
                {k: item.get(k) for k in ("field", "qrz", "lotw", "resolution", "reason")}
                for item in audit["conflicts"] if same(item)
            ],
        }

    def dashboard(self) -> Dict[str, Any]:
        workspace = self._workspace().options()
        issues = self.issues(limit=20)
        qsl = self.qsl_analysis()
        return {
            "version": __version__,
            "summary": workspace.get("summary") or {},
            "issues": issues,
            "qsl_summary": qsl.get("summary") or {},
            "sources": self.status()["providers"],
        }

    def log(self, **filters: Any) -> Dict[str, Any]:
        return self._workspace().query(**filters)
