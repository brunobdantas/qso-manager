"""Safe eQSL Inbox -> QRZ confirmation synchronization.

This workflow is intentionally narrower than a generic QRZ edit feature.  It
only writes EQSL_QSL_RCVD and EQSL_QSLRDATE, targets an exact QRZ LOGID, uses
live preconditions, backs up the live ADIF, and verifies protected QRZ fields
after every REPLACE.  A QSO that QRZ refuses is reported and skipped; the run
only stops when continuing would be unsafe or pointless (see _RunGuard).

Matching policy mirrors the conservative workflow validated against PU2BRU's
real logs:
- same CALL (trimmed/case-insensitive), QSO_DATE and BAND;
- compatible effective mode;
- <= 120 seconds;
- strict 1:1 relationship inside that candidate graph;
- explicit eQSL receive date is mandatory;
- ambiguous/card-collision cases are never auto-written: they go to a review
  list (see eqsl_review) and are written only when the operator approves them.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, UTC
from pathlib import Path
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from ..adapters.cloud_logs import CloudProviderError
from ..adapters.qrz_cloud import (
    QRZAuthError,
    QRZCloudAdapter,
    QRZDuplicateError,
    QRZTransportError,
    QRZVerificationError,
)
from ..adif.parser import ADIFParser, is_swl_record
from .cloud_snapshot_store import CloudSnapshotStore
from .credential_store import CredentialStore
from .eqsl_review import EqslIgnoredStore, ReviewBuilder, pair_id
from .qso_manager_workspace import QSOManagerWorkspace
import logging

logger = logging.getLogger(__name__)


class _RunGuard:
    """Decide when a run must stop instead of moving on to the next QSO."""

    MAX_CONSECUTIVE_UNSAFE = 3   # no answer, or a write that did not verify
    MAX_CONSECUTIVE_FAILURES = 10
    MAX_DUPLICATES = 2           # rare, but each one has to be cleaned by hand

    def __init__(self) -> None:
        self.unsafe = 0
        self.failures = 0
        self.writes_verified = 0
        self.duplicates = 0

    def success(self, wrote: bool = False) -> None:
        self.unsafe = self.failures = 0
        self.writes_verified += int(wrote)

    def failure(self, exc: Exception) -> Optional[str]:
        """Register a failure and return the reason to stop, if any."""
        self.failures += 1
        if isinstance(exc, QRZAuthError):
            return "O QRZ recusou a chave de acesso."
        if isinstance(exc, QRZDuplicateError):
            self.duplicates += 1
            if self.duplicates >= self.MAX_DUPLICATES:
                return "O QRZ criou cópias em vez de atualizar os QSOs."
        if isinstance(exc, QRZVerificationError) and not self.writes_verified:
            return "A primeira gravação não conferiu com o esperado; nada mais foi gravado."
        self.unsafe = self.unsafe + 1 if isinstance(exc, (QRZTransportError, QRZVerificationError)) else 0
        if self.unsafe >= self.MAX_CONSECUTIVE_UNSAFE:
            return "Três falhas seguidas de resposta ou de conferência no QRZ."
        if self.failures >= self.MAX_CONSECUTIVE_FAILURES:
            return "Dez QSOs seguidos foram recusados pelo QRZ."
        return None


class EqslQrzSyncService:
    MAX_DELTA_SECONDS = 120
    REVIEW_DELTA_SECONDS = 300
    MAX_APPLY = 500
    INTER_QSO_DELAY_SECONDS = 0.70
    # A QSO confirmed by LoTW keeps that mark whatever its QRZ status, so it is
    # always written, and a lost QRZ status is only reported. For QSOs that
    # only QRZ confirms, that status is all there is: after this many losses
    # in one run, the remaining ones are left untouched.
    MAX_CONFIRMATIONS_LOST = 3
    # Right after a REPLACE, QRZ shows a confirmed QSO as unconfirmed for up to
    # a minute or so. Only a status that stays lost for this long counts.
    SETTLE_SECONDS = 180
    SETTLE_POLL_SECONDS = 15
    # Confirmed QSOs that may be waiting for their status at the same time,
    # once QRZ has shown in this run that it does bring the status back.
    MAX_UNSETTLED = 20
    READ_BLOCK = 50
    # Writes sent before they are read back: the canary alone, then a short
    # block, then full blocks. Any doubtful write goes back to one at a time.
    WRITE_BLOCKS = (1, 3, 20)

    # Two runs at the same time would write from the same stale plan.
    _run_lock = threading.Lock()

    PROTECTED_FIELDS = (
        "CALL",
        "QSO_DATE",
        "TIME_ON",
        "BAND",
        "FREQ",
        "MODE",
        "SUBMODE",
        "CONTEST_ID",
        "LOTW_QSL_RCVD",
        "LOTW_QSLRDATE",
        "QSL_RCVD",
        "QSLRDATE",
    )

    def __init__(
        self,
        credentials: Optional[CredentialStore] = None,
        snapshots: Optional[CloudSnapshotStore] = None,
        adapter_factory: Optional[Callable[[Dict[str, Any]], QRZCloudAdapter]] = None,
    ) -> None:
        self.credentials = credentials or CredentialStore()
        self.snapshots = snapshots or CloudSnapshotStore()
        self._adapter_factory = adapter_factory or (lambda creds: QRZCloudAdapter(creds))
        self._adif = ADIFParser()
        self.ignored = EqslIgnoredStore(self.snapshots.root)

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @classmethod
    def _call(cls, record: Dict[str, Any]) -> str:
        return cls._text(record.get("CALL")).upper()

    @classmethod
    def _date(cls, record: Dict[str, Any]) -> str:
        value = cls._text(record.get("QSO_DATE")).replace("-", "")
        return value if len(value) == 8 and value.isdigit() else value

    @classmethod
    def _band(cls, record: Dict[str, Any]) -> str:
        return cls._text(record.get("BAND")).upper()

    @classmethod
    def _time_seconds(cls, record: Dict[str, Any]) -> Optional[int]:
        raw = "".join(ch for ch in cls._text(record.get("TIME_ON")) if ch.isdigit())
        if len(raw) < 4:
            return None
        try:
            hh, mm = int(raw[:2]), int(raw[2:4])
            ss = int(raw[4:6]) if len(raw) >= 6 else 0
        except ValueError:
            return None
        if hh > 23 or mm > 59 or ss > 59:
            return None
        return hh * 3600 + mm * 60 + ss

    @classmethod
    def _time_hhmm(cls, record: Dict[str, Any]) -> str:
        seconds = cls._time_seconds(record)
        if seconds is None:
            return ""
        return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}"

    def _effective_mode(self, record: Dict[str, Any]) -> str:
        mode = self._text(record.get("MODE")).upper()
        submode = self._text(record.get("SUBMODE")).upper()
        operating, _family = self._adif.classify_mode(mode, submode or None)
        return self._text(operating or submode or mode).upper()

    def _mode_compatible(self, a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        left, right = self._effective_mode(a), self._effective_mode(b)
        if not left or not right:
            return False
        if left == right:
            return True
        return {left, right} <= {"PSK", "PSK31"}

    @classmethod
    def _qsl_date(cls, record: Dict[str, Any]) -> Optional[str]:
        for field in ("EQSL_QSLRDATE", "QSLRDATE"):
            value = cls._text(record.get(field)).replace("-", "")
            if len(value) == 8 and value.isdigit():
                return value
        return None

    @classmethod
    def _yes(cls, value: Any) -> bool:
        return cls._text(value).upper() == "Y"

    @classmethod
    def _logid(cls, record: Dict[str, Any]) -> str:
        return cls._text(record.get("APP_QRZLOG_LOGID") or record.get("QSO_ID"))

    def _identity_key(self, record: Dict[str, Any]) -> Tuple[str, str, str, str, str]:
        return (
            self._call(record),
            self._date(record),
            self._time_hhmm(record),
            self._band(record),
            self._effective_mode(record),
        )

    def _base_key(self, record: Dict[str, Any]) -> Tuple[str, str, str]:
        return (self._call(record), self._date(record), self._band(record))

    def _normalize_eqsl(self, rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
        groups: Dict[Tuple[str, str, str, str, str], List[Dict[str, Any]]] = defaultdict(list)
        for row in rows:
            groups[self._identity_key(row)].append(row)

        usable: List[Dict[str, Any]] = []
        conflicts: List[Dict[str, Any]] = []
        missing_date: List[Dict[str, Any]] = []

        for key, members in groups.items():
            dates = sorted({d for d in (self._qsl_date(row) for row in members) if d})
            if not dates:
                missing_date.append({
                    "identity": key,
                    "records": len(members),
                    "reason": "eQSL não forneceu data explícita de recebimento.",
                })
                continue
            if len(dates) > 1:
                conflicts.append({
                    "identity": key,
                    "dates": dates,
                    "records": len(members),
                    "reason": "O mesmo cartão/identidade aparece com mais de uma data de recebimento.",
                })
                continue
            representative = dict(members[-1])
            representative["_EQSL_TARGET_DATE"] = dates[0]
            representative["_EQSL_DUPLICATE_COUNT"] = len(members)
            usable.append(representative)

        return {
            "usable": usable,
            "date_conflicts": conflicts,
            "missing_explicit_date": missing_date,
        }

    def _candidate_edges(
        self,
        qrz_rows: List[Dict[str, Any]],
        eqsl_rows: List[Dict[str, Any]],
        delta_limit: int,
    ) -> Tuple[Dict[int, List[Tuple[int, int]]], Dict[int, List[Tuple[int, int]]]]:
        q_by_key: Dict[Tuple[str, str, str], List[Tuple[int, Dict[str, Any]]]] = defaultdict(list)
        for q_index, qso in enumerate(qrz_rows):
            q_by_key[self._base_key(qso)].append((q_index, qso))

        left: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
        right: Dict[int, List[Tuple[int, int]]] = defaultdict(list)

        for e_index, evidence in enumerate(eqsl_rows):
            e_seconds = self._time_seconds(evidence)
            if e_seconds is None:
                continue
            for q_index, qso in q_by_key.get(self._base_key(evidence), []):
                q_seconds = self._time_seconds(qso)
                if q_seconds is None or not self._mode_compatible(qso, evidence):
                    continue
                delta = abs(q_seconds - e_seconds)
                if delta > delta_limit:
                    continue
                left[q_index].append((e_index, delta))
                right[e_index].append((q_index, delta))

        return left, right

    def _candidate_view(
        self,
        qrz_index: int,
        qso: Dict[str, Any],
        evidence_index: int,
        evidence: Dict[str, Any],
        delta: int,
    ) -> Dict[str, Any]:
        target = str(evidence["_EQSL_TARGET_DATE"])
        current_received = "Y" if self._yes(qso.get("EQSL_QSL_RCVD")) else self._text(qso.get("EQSL_QSL_RCVD")).upper()
        current_date = self._text(qso.get("EQSL_QSLRDATE")).replace("-", "")
        if current_received != "Y":
            kind = "NEW_CONFIRMATION"
        elif current_date != target:
            kind = "ALIGN_DATE"
        else:
            kind = "ALREADY_ALIGNED"

        item = {
            "kind": kind,
            "qrz_index": qrz_index,
            "eqsl_index": evidence_index,
            "logid": self._logid(qso),
            "call": self._call(qso),
            "qso_date": self._date(qso),
            "time_qrz": self._time_hhmm(qso),
            "eqsl_date": self._date(evidence),
            "time_eqsl": self._time_hhmm(evidence),
            "delta_seconds": delta,
            "band": self._band(qso),
            "mode_qrz": self._effective_mode(qso),
            "mode_eqsl": self._effective_mode(evidence),
            "current_received": current_received,
            "current_date": current_date,
            "target_date": target,
            "contest_id": self._text(qso.get("CONTEST_ID")),
            "lotw_received": self._text(qso.get("LOTW_QSL_RCVD")).upper(),
            "lotw_date": self._text(qso.get("LOTW_QSLRDATE")),
            "qrz_status": self._text(qso.get("APP_QRZLOG_STATUS")).upper(),
            "evidence_duplicates_collapsed": int(evidence.get("_EQSL_DUPLICATE_COUNT") or 1),
        }
        item["pair_id"] = pair_id(item)
        return item

    def plan(self) -> Dict[str, Any]:
        qrz_payload = self.snapshots.load("QRZ")
        eqsl_payload = self.snapshots.load("EQSL_INBOX")
        qrz_rows = list(qrz_payload.get("records") or [])
        eqsl_raw = list(eqsl_payload.get("records") or [])

        if not qrz_rows:
            raise CloudProviderError("Sincronize o QRZ antes de analisar eQSL → QRZ.")
        if not eqsl_raw:
            raise CloudProviderError("Sincronize o eQSL Inbox antes de analisar eQSL → QRZ.")

        # A listener's report is not a contact, so it can never confirm one.
        swl_cards = [row for row in eqsl_raw if is_swl_record(row)]
        normalized = self._normalize_eqsl(row for row in eqsl_raw if not is_swl_record(row))
        eqsl_rows = normalized["usable"]
        q_edges, e_edges = self._candidate_edges(qrz_rows, eqsl_rows, self.MAX_DELTA_SECONDS)

        safe: List[Dict[str, Any]] = []
        already: List[Dict[str, Any]] = []
        collisions = set()
        matched_eqsl = set()

        for q_index, candidates in q_edges.items():
            if len(candidates) != 1:
                collisions.add(("QRZ", q_index))
                continue
            e_index, delta = candidates[0]
            if len(e_edges.get(e_index, [])) != 1:
                collisions.add(("EQSL", e_index))
                continue
            item = self._candidate_view(q_index, qrz_rows[q_index], e_index, eqsl_rows[e_index], delta)
            matched_eqsl.add(e_index)
            if not item["logid"]:
                collisions.add(("NO_LOGID", q_index))
                continue
            if item["kind"] == "ALREADY_ALIGNED":
                already.append(item)
            else:
                safe.append(item)

        # Anything with strict candidate relationships that are not 1:1 is a collision.
        collision_items: List[Dict[str, Any]] = []
        for side, index in sorted(collisions, key=lambda row: (row[0], row[1])):
            if side in {"QRZ", "NO_LOGID"}:
                qso = qrz_rows[index]
                collision_items.append({
                    "side": side,
                    "call": self._call(qso),
                    "qso_date": self._date(qso),
                    "time": self._time_hhmm(qso),
                    "band": self._band(qso),
                    "reason": "Mais de um cartão/QSO compete pelo pareamento seguro." if side == "QRZ" else "QSO QRZ sem LOGID estável.",
                })
            else:
                evidence = eqsl_rows[index]
                collision_items.append({
                    "side": side,
                    "call": self._call(evidence),
                    "qso_date": self._date(evidence),
                    "time": self._time_hhmm(evidence),
                    "band": self._band(evidence),
                    "reason": "Cartão eQSL possui mais de um QSO QRZ candidato dentro da janela segura.",
                })

        # Build review hints with a wider 5-minute window, but never auto-write them.
        wide_q, wide_e = self._candidate_edges(qrz_rows, eqsl_rows, self.REVIEW_DELTA_SECONDS)
        manual: List[Dict[str, Any]] = []
        safe_pairs = {(row["qrz_index"], row["eqsl_index"]) for row in safe + already}
        seen_manual = set()
        for q_index, candidates in wide_q.items():
            for e_index, delta in candidates:
                if (q_index, e_index) in safe_pairs or delta <= self.MAX_DELTA_SECONDS:
                    continue
                key = (q_index, e_index)
                if key in seen_manual:
                    continue
                seen_manual.add(key)
                qso, evidence = qrz_rows[q_index], eqsl_rows[e_index]
                item = self._candidate_view(q_index, qso, e_index, evidence, delta)
                # Historical near-matches that are already confirmed with the
                # same eQSL receive date do not require a human decision.
                if item["kind"] == "ALREADY_ALIGNED":
                    continue
                manual.append({
                    "call": item["call"],
                    "qso_date": item["qso_date"],
                    "time_qrz": item["time_qrz"],
                    "time_eqsl": item["time_eqsl"],
                    "delta_seconds": delta,
                    "band": item["band"],
                    "mode_qrz": item["mode_qrz"],
                    "mode_eqsl": item["mode_eqsl"],
                    "current_received": item["current_received"],
                    "current_date": item["current_date"],
                    "target_date": item["target_date"],
                    "reason": "Pareamento próximo, mas fora da janela automática de 2 minutos.",
                })

        matched_or_candidate_eqsl = set(e_edges)
        unmatched_evidence = [
            {
                "call": self._call(row),
                "qso_date": self._date(row),
                "time": self._time_hhmm(row),
                "band": self._band(row),
                "mode": self._effective_mode(row),
                "target_date": row.get("_EQSL_TARGET_DATE"),
            }
            for i, row in enumerate(eqsl_rows)
            if i not in matched_or_candidate_eqsl
        ]

        safe.sort(key=lambda x: (0 if x["kind"] == "NEW_CONFIRMATION" else 1, x["qso_date"], x["time_qrz"], x["call"]))
        already.sort(key=lambda x: (x["qso_date"], x["time_qrz"], x["call"]))
        manual.sort(key=lambda x: (x["qso_date"], x["time_qrz"], x["call"]))

        built = ReviewBuilder(self, self.REVIEW_DELTA_SECONDS).build(
            qrz_rows,
            eqsl_rows,
            swl_cards,
            {row["qrz_index"] for row in safe + already},
            {row["eqsl_index"] for row in safe + already},
        )
        ignored = self.ignored.load()
        review = [row for row in built["review"] if row["pair_id"] not in ignored]

        new_count = sum(1 for row in safe if row["kind"] == "NEW_CONFIRMATION")
        align_count = sum(1 for row in safe if row["kind"] == "ALIGN_DATE")
        return {
            "ready": True,
            "policy": {
                "max_delta_seconds": self.MAX_DELTA_SECONDS,
                "review_delta_seconds": self.REVIEW_DELTA_SECONDS,
                "strict_one_to_one": True,
                "same_call_date_band": True,
                "mode_compatible": True,
                "explicit_receive_date_required": True,
                "date_source": "eQSL Inbox only; QSO_DATE is never substituted",
                "write_fields": ["EQSL_QSL_RCVD", "EQSL_QSLRDATE"],
                "remote_delete": False,
            },
            "snapshot_freshness": {
                "QRZ": qrz_payload.get("downloaded_at"),
                "EQSL_INBOX": eqsl_payload.get("downloaded_at"),
            },
            "summary": {
                "qrz_records": len(qrz_rows),
                "eqsl_records": len(eqsl_raw),
                "eqsl_usable_identities": len(eqsl_rows),
                "safe_updates": len(safe),
                "new_confirmations": new_count,
                "date_alignments": align_count,
                "already_aligned": len(already),
                "collisions": len(collision_items),
                "manual_review": len(manual),
                "review": len(review),
                "review_unique": sum(1 for row in review if row["confidence"] == "UNIQUE"),
                "ignored": len(ignored),
                "unmatched_evidence": len(unmatched_evidence),
                "date_conflicts": len(normalized["date_conflicts"]),
                "missing_explicit_date": len(normalized["missing_explicit_date"]),
            },
            "candidates": safe,
            "already_aligned": already,
            "collisions": collision_items,
            "manual_review": manual,
            "review": review,
            "ignored": [{"pair_id": key, **row} for key, row in ignored.items()],
            "unmatched_groups": built["unmatched"],
            "unmatched_evidence": unmatched_evidence[:500],
            "date_conflicts": normalized["date_conflicts"][:200],
            "missing_explicit_date": normalized["missing_explicit_date"][:200],
        }

    def _credentials(self) -> Dict[str, Any]:
        values = self.credentials.get("QRZ")
        if not values or not self._text(values.get("api_key")):
            raise CloudProviderError("Configure a QRZ Logbook API Key antes de aplicar eQSL → QRZ.")
        return values

    def _validate_identity(self, candidate: Dict[str, Any], live: Dict[str, Any]) -> None:
        problems = []
        if self._call(live) != candidate["call"]:
            problems.append("CALL")
        if self._date(live) != candidate["qso_date"]:
            problems.append("QSO_DATE")
        if self._time_hhmm(live) != candidate["time_qrz"]:
            problems.append("TIME_ON")
        if self._band(live) != candidate["band"]:
            problems.append("BAND")
        live_mode = self._effective_mode(live)
        expected_mode = self._text(candidate.get("mode_qrz")).upper()
        if not (
            live_mode == expected_mode
            or {live_mode, expected_mode} <= {"PSK", "PSK31"}
        ):
            problems.append("MODE")
        if problems:
            raise CloudProviderError(
                f"{candidate['call']} LOGID {candidate['logid']} mudou de identidade: "
                + ", ".join(problems)
            )

    def _live_state(self, record: Dict[str, Any]) -> Tuple[str, str]:
        received = "Y" if self._yes(record.get("EQSL_QSL_RCVD")) else self._text(record.get("EQSL_QSL_RCVD")).upper()
        date = self._text(record.get("EQSL_QSLRDATE")).replace("-", "")
        return received, date

    def _live_backup(self, records: List[Tuple[Dict[str, Any], Dict[str, Any]]]) -> Path:
        backup_dir = self.snapshots.root / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = backup_dir / f"qrz-eqsl-live-{stamp}.adi"
        header = "<ADIF_VER:5>3.1.4<PROGRAMID:23>PU2BRU_EQSL_QRZ_SYNC<EOH>\n"
        body = "\n".join(fetch["raw_adif"] for _candidate, fetch in records)
        path.write_text(header + body + "\n", encoding="utf-8")
        return path

    @staticmethod
    def _select_canary(candidates: List[Dict[str, Any]]) -> int:
        for i, row in enumerate(candidates):
            if row.get("qrz_status") in {"", "N"} and row.get("lotw_received") != "Y":
                return i
        return 0

    def _expected_live_fields(self, live: Dict[str, Any]) -> Dict[str, Any]:
        fields = {
            "EQSL_QSL_RCVD": live.get("EQSL_QSL_RCVD"),
            "EQSL_QSLRDATE": live.get("EQSL_QSLRDATE"),
        }
        for name in self.PROTECTED_FIELDS:
            fields[name] = live.get(name)
        return fields

    def _merge_verified_snapshot(
        self,
        before_rows: List[Dict[str, Any]],
        verified: List[Dict[str, Any]],
        old_metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        replacements = {
            str(item["logid_before"]): dict(item["after"])
            for item in verified
            if item.get("logid_before") and item.get("after")
        }
        merged: List[Dict[str, Any]] = []
        replaced = set()
        for row in before_rows:
            logid = self._logid(row)
            if logid and logid in replacements:
                merged.append(replacements[logid])
                replaced.add(logid)
            else:
                merged.append(row)

        # Defensive path: an exact live record may be absent from an old local
        # snapshot. Preserve it rather than dropping a successfully verified write.
        for old_logid, row in replacements.items():
            if old_logid not in replaced:
                merged.append(row)

        metadata = {
            **dict(old_metadata or {}),
            "source": "eqsl_qrz_verified_exact_updates",
            "coverage": "API_FULL_SYNC",
            "exact_updates_verified": len(verified),
            "full_resync_required": True,
        }
        return self.snapshots.save("QRZ", merged, metadata)

    def set_ignored(self, pair_ids: Iterable[str], ignored: bool = True) -> Dict[str, Any]:
        """Hide review pairs for good, or bring them back. Nothing remote changes."""
        ids = set(pair_ids)
        if ignored:
            changed = self.ignored.add(row for row in self.plan()["review"] if row["pair_id"] in ids)
        else:
            changed = self.ignored.remove(ids)
        return {"ok": True, "changed": changed, "ignored": len(self.ignored.load())}

    @staticmethod
    def _approved(plan: Dict[str, Any], pair_ids: Iterable[str]) -> List[Dict[str, Any]]:
        """The exact pairs the operator approved, as they are in today's plan."""
        known = {row["pair_id"]: row for row in [*plan["candidates"], *plan["review"]]}
        ids = list(dict.fromkeys(pair_ids))
        missing = [key for key in ids if key not in known]
        if missing:
            raise CloudProviderError(
                f"{len(missing)} item(ns) aprovado(s) não está(ão) mais na lista. "
                "Analise de novo e confira antes de gravar."
            )
        rows = [known[key] for key in ids]
        if len({row["logid"] for row in rows}) != len(rows) or len({row["eqsl_index"] for row in rows}) != len(rows):
            raise CloudProviderError("Escolha só um par para cada QSO e para cada cartão.")
        return rows

    def apply(
        self,
        confirm: bool = False,
        limit: int = 500,
        pair_ids: Optional[Iterable[str]] = None,
    ) -> Dict[str, Any]:
        """Write the automatic updates or, with pair_ids, only the approved pairs."""
        if not confirm:
            return self._apply(False, limit, pair_ids)
        if not self._run_lock.acquire(blocking=False):
            raise CloudProviderError("Já existe uma atualização eQSL → QRZ em andamento.")
        try:
            return self._apply(True, limit, pair_ids)
        finally:
            self._run_lock.release()

    def _apply(self, confirm: bool, limit: int, pair_ids: Optional[Iterable[str]]) -> Dict[str, Any]:
        plan = self.plan()
        candidates = list(plan["candidates"]) if pair_ids is None else self._approved(plan, pair_ids)
        pending = len(candidates)
        limit = max(1, min(int(limit), self.MAX_APPLY))
        candidates = candidates[:limit]

        if not confirm:
            return {
                "dry_run": True,
                "attempted": len(candidates),
                "plan": plan,
            }
        if not candidates:
            return {
                "ok": True,
                "attempted": 0,
                "updated": 0,
                "skipped": 0,
                "errors": [],
                "message": "Nenhuma atualização eQSL segura está pendente.",
                "plan": plan,
            }

        canary_index = self._select_canary(candidates)
        if canary_index:
            candidates.insert(0, candidates.pop(canary_index))

        qrz_payload = self.snapshots.load("QRZ")
        qrz_rows = list(qrz_payload.get("records") or [])
        local_backup = self.snapshots.backup("QRZ")

        adapter = self._adapter_factory(self._credentials())
        preflight: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
        verified_after: List[Dict[str, Any]] = []
        duplicates: List[Dict[str, Any]] = []
        unsettled: Dict[str, Dict[str, Any]] = {}
        unsettled_lotw: Dict[str, Dict[str, Any]] = {}
        settles = False
        results: List[Dict[str, Any]] = []
        errors: List[Dict[str, Any]] = []
        lost: List[Dict[str, Any]] = []
        held: List[Dict[str, Any]] = []
        skipped = 0
        stopped = None
        live_backup = None
        full_resync = False
        resync_error = None
        uncertain_write = False
        guard = _RunGuard()

        def describe(candidate: Dict[str, Any]) -> Dict[str, Any]:
            return {key: candidate.get(key) for key in ("call", "logid", "qso_date", "time_qrz", "band", "mode_qrz")}

        try:
            # Full preflight before the first remote mutation.
            for start in range(0, len(candidates), self.READ_BLOCK):
                block = candidates[start:start + self.READ_BLOCK]
                try:
                    reads = adapter.fetch_many(
                        [row["logid"] for row in block], delay=self.INTER_QSO_DELAY_SECONDS
                    )
                except CloudProviderError as exc:
                    # Nothing was written yet, and reads were already retried:
                    # an unreachable or locked logbook means no write at all.
                    errors.extend({**describe(row), "stage": "preflight", "error": str(exc)} for row in block)
                    stopped = guard.failure(exc) or "O QRZ parou de responder."
                    preflight = []
                    break
                for candidate in block:
                    fetched = reads[candidate["logid"]]
                    try:
                        if isinstance(fetched, CloudProviderError):
                            raise fetched
                        if self._needs_write(candidate, fetched["record"]):
                            preflight.append((candidate, fetched))
                        else:
                            results.append({
                                "call": candidate["call"],
                                "logid": candidate["logid"],
                                "status": "ALREADY_ALIGNED",
                                "target_date": candidate["target_date"],
                            })
                            skipped += 1
                    except CloudProviderError as exc:
                        errors.append({**describe(candidate), "stage": "preflight", "error": str(exc)})
                time.sleep(self.INTER_QSO_DELAY_SECONDS)

            if not preflight:
                if stopped:
                    raise CloudProviderError(
                        f"eQSL → QRZ interrompido antes de gravar: {stopped} {errors[-1]['error']}"
                    )
                return {
                    "ok": not errors,
                    "attempted": len(candidates),
                    "updated": 0,
                    "skipped": skipped,
                    "errors": errors,
                    "items": results,
                    "backup": str(local_backup) if local_backup else None,
                    "message": (
                        "Nenhum QSO pôde ser gravado; veja os motivos."
                        if errors else "Os candidatos já estavam alinhados no QRZ."
                    ),
                }

            live_backup = self._live_backup(preflight)
            guard = _RunGuard()

            # Every block is read again right before its writes and read back
            # right after them, with the same checks for each QSO.
            queue, clean_blocks = list(preflight), 0
            while queue and not stopped:
                step = clean_blocks if guard.writes_verified else 0
                size = self.WRITE_BLOCKS[min(step, len(self.WRITE_BLOCKS) - 1)]
                recovered, gone = self._settle(
                    adapter, unsettled, self.MAX_UNSETTLED if settles else 1,
                )
                settles = settles or recovered
                lost.extend(gone)
                allowed = 0
                if len(lost) < self.MAX_CONFIRMATIONS_LOST:
                    limit_now = self.MAX_UNSETTLED if settles else self.MAX_CONFIRMATIONS_LOST - len(lost)
                    allowed = max(1, limit_now - len(unsettled))
                block, queue, refused = self._next_block(queue, size, allowed)
                held.extend(describe(candidate) for candidate, _fetched in refused)
                if not block:
                    break
                outcomes = adapter.replace_block(
                    [
                        {
                            "logid": candidate["logid"],
                            "changes": {
                                "EQSL_QSL_RCVD": "Y",
                                "EQSL_QSLRDATE": candidate["target_date"],
                            },
                            "expected_fields": self._expected_live_fields(fetched["record"]),
                        }
                        for candidate, fetched in block
                    ],
                    protected_fields=self.PROTECTED_FIELDS,
                    delay=self.INTER_QSO_DELAY_SECONDS,
                )
                clean_blocks += 1
                not_attempted = []
                for (candidate, fetched), result in zip(block, outcomes, strict=True):
                    if result is None:
                        not_attempted.append((candidate, fetched))
                        continue
                    if isinstance(result, CloudProviderError):
                        if isinstance(result, (QRZTransportError, QRZVerificationError)):
                            uncertain_write = True
                            clean_blocks = 0
                        if isinstance(result, QRZDuplicateError):
                            duplicates.append({
                                **describe(candidate),
                                "logid": result.original,
                                "copy_logid": result.copy,
                            })
                        errors.append({**describe(candidate), "stage": "write", "error": str(result)})
                        # The rest of the block was already sent: record it all.
                        stopped = guard.failure(result) or stopped
                        continue

                    live = fetched["record"]
                    canary = guard.writes_verified == 0
                    guard.success(wrote=True)
                    after = dict(result["after"])
                    verified_after.append({
                        "logid_before": result["logid_before"],
                        "logid_after": result["logid_after"],
                        "after": after,
                    })
                    if QRZCloudAdapter.confirmation_lost(live, after):
                        waiting = unsettled if self._only_qrz_confirms(live) else unsettled_lotw
                        waiting[str(result["logid_after"])] = {
                            "item": {
                                **describe(candidate),
                                "logid": result["logid_after"],
                                "lotw": waiting is unsettled_lotw,
                            },
                            "live": live,
                            "since": time.monotonic(),
                        }
                    results.append({
                        "call": candidate["call"],
                        "logid_before": result["logid_before"],
                        "logid_after": result["logid_after"],
                        "status": "UPDATED",
                        "kind": candidate["kind"],
                        "target_date": candidate["target_date"],
                        "canary": canary,
                        "was_confirmed": self._confirmed(live),
                    })
                queue = not_attempted + queue
                time.sleep(self.INTER_QSO_DELAY_SECONDS)

            lost.extend(self._settle(adapter, {**unsettled, **unsettled_lotw}, 1)[1])

            # Prefer a complete remote refresh. If QRZ is temporarily unable to
            # deliver the whole log, preserve the exact verified records locally
            # and mark the snapshot for a later full sync.
            if verified_after or uncertain_write:
                try:
                    refreshed = adapter.fetch_all()
                    records = refreshed.get("records") or []
                    metadata = dict(refreshed.get("metadata") or {})
                    metadata["source"] = "eqsl_qrz_post_write_full_sync"
                    self.snapshots.save("QRZ", records, metadata)
                    full_resync = True
                    lost = self._confirmations_lost(preflight, results, records)
                except Exception as exc:
                    resync_error = str(exc)
                    self._merge_verified_snapshot(
                        qrz_rows,
                        verified_after,
                        qrz_payload.get("metadata") or {},
                    )
        finally:
            try:
                adapter.close()
            except Exception:
                logger.debug("eQSL adapter close failed", exc_info=True)

        QSOManagerWorkspace.invalidate_cache()
        if stopped and not verified_after:
            raise CloudProviderError(f"eQSL → QRZ interrompido: {stopped} {errors[-1]['error']}")
        return {
            "ok": not errors and not stopped,
            "attempted": len(candidates),
            "updated": len(verified_after),
            "skipped": skipped,
            "errors": errors,
            "stopped": stopped,
            "confirmation_lost": lost,
            "duplicates": duplicates,
            "held_confirmed": held,
            "items": results,
            "backup": str(local_backup) if local_backup else None,
            "live_backup": str(live_backup) if live_backup else None,
            "full_resync": full_resync,
            "block_reads": getattr(adapter, "block_reads", None),
            "resync_error": resync_error,
            "remaining_hint": max(0, pending - len(verified_after) - skipped),
        }

    @classmethod
    def _confirmed(cls, record: Dict[str, Any]) -> bool:
        return cls._text(record.get("APP_QRZLOG_STATUS")).upper() == "C"

    @classmethod
    def _only_qrz_confirms(cls, record: Dict[str, Any]) -> bool:
        return cls._confirmed(record) and not cls._yes(record.get("LOTW_QSL_RCVD"))

    def _next_block(self, queue, size: int, confirmed_left: int):
        """Take the next writes, within the limit for QSOs only QRZ confirms.

        Returns the block, what stays in the queue, and the QSOs of that kind
        that are left alone because the limit was already reached.
        """
        block, rest, refused = [], [], []
        for row in queue:
            confirmed = self._only_qrz_confirms(row[1]["record"])
            if confirmed and confirmed_left <= 0:
                (rest if any(self._only_qrz_confirms(b[1]["record"]) for b in block) else refused).append(row)
            elif len(block) < size:
                block.append(row)
                confirmed_left -= int(confirmed)
            else:
                rest.append(row)
        return block, rest, refused

    def _settle(
        self, adapter: Any, unsettled: Dict[str, Dict[str, Any]], room_for: int
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Wait until fewer than room_for QSOs are without their status.

        Returns whether QRZ brought any status back, and the QSOs whose status
        did not return in time. Both leave the waiting list.
        """
        recovered, gone = False, []
        while unsettled:
            try:
                reads = adapter.fetch_many(list(unsettled), delay=self.INTER_QSO_DELAY_SECONDS)
            except QRZAuthError:
                break  # Nothing else can be read in this run.
            except CloudProviderError:
                reads = {}  # Not an answer about the status: ask again later.
            now = time.monotonic()
            for logid, row in list(unsettled.items()):
                read = reads.get(logid)
                if isinstance(read, dict) and not QRZCloudAdapter.confirmation_lost(row["live"], read["record"]):
                    recovered = True
                    del unsettled[logid]
                elif now - row["since"] >= self.SETTLE_SECONDS:
                    gone.append(row["item"])
                    del unsettled[logid]
            if len(unsettled) < room_for:
                break
            time.sleep(self.SETTLE_POLL_SECONDS)
        return recovered, gone

    def _needs_write(self, candidate: Dict[str, Any], live: Dict[str, Any]) -> bool:
        """False when QRZ already has this card; raises when the QSO changed."""
        self._validate_identity(candidate, live)
        received, date = self._live_state(live)
        if received == "Y" and date == candidate["target_date"]:
            return False
        expected = (candidate["current_received"], candidate["current_date"])
        if (received, date) != expected:
            raise CloudProviderError(
                f"{candidate['call']} LOGID {candidate['logid']} mudou desde o snapshot: "
                f"eQSL live={received or '(vazio)'}/{date or '(vazia)'}; "
                f"snapshot={expected[0] or '(vazio)'}/{expected[1] or '(vazia)'}"
            )
        return True

    def _confirmations_lost(
        self,
        preflight: List[Tuple[Dict[str, Any], Dict[str, Any]]],
        results: List[Dict[str, Any]],
        records: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Compare the status before the run with the log downloaded after it."""
        before = {
            str(candidate["logid"]): (candidate, fetched["record"])
            for candidate, fetched in preflight
        }
        now = {self._logid(row): row for row in records}
        lost = []
        for item in results:
            if item.get("status") != "UPDATED":
                continue
            candidate, live = before[str(item["logid_before"])]
            current = now.get(str(item["logid_after"]))
            if current is not None and QRZCloudAdapter.confirmation_lost(live, current):
                lost.append({
                    **{key: candidate.get(key) for key in ("call", "qso_date", "time_qrz", "band", "mode_qrz")},
                    "logid": item["logid_after"],
                    "lotw": not self._only_qrz_confirms(live),
                })
        return lost
