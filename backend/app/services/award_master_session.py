"""Award Master built from the loaded snapshots, reused between requests.

Validating, downloading the ADIF, downloading the audit and listing what was
left out all describe the same build, which takes seconds on a large log. The
last build is kept while the snapshots it came from are unchanged.
"""
from __future__ import annotations

import json
import threading
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any, Dict, List, Optional, Tuple

from ..core.version import __version__
from .award_master_service import AwardMasterError, AwardMasterService
from .cloud_snapshot_store import CloudSnapshotStore


class AwardMasterSession:
    SOURCES = ("QRZ", "LOTW", "CLUBLOG")
    # A LoTW-only QSO this close to one in QRZ is most likely the same contact
    # logged twice. It only explains the exclusion; it never changes the build.
    REPEAT_WINDOW_SECONDS = 30 * 60

    _lock = threading.RLock()
    _cache: Optional[Tuple[List[Any], Dict[str, Any]]] = None

    def __init__(self, snapshots: Optional[CloudSnapshotStore] = None) -> None:
        self.snapshots = snapshots or CloudSnapshotStore()
        self.service = AwardMasterService()
        self._last_path = self.snapshots.root.parent / "award_master_last.json"

    def signature(self) -> List[Any]:
        rows: List[Any] = [__version__]
        for provider in self.SOURCES:
            summary = self.snapshots.summary(provider)
            rows.append([provider, summary.get("downloaded_at"), summary.get("records", 0)])
        return rows

    def result(self) -> Dict[str, Any]:
        with self._lock:
            key = [str(self.snapshots.root.resolve()), self.signature()]
            cached = AwardMasterSession._cache
            if cached is None or cached[0] != key:
                # Released first so two builds are never held in memory.
                AwardMasterSession._cache = None
                result = self.service.build_from_snapshots(self.snapshots)
                self._explain_excluded(result["audit"]["excluded"])
                cached = (key, result)
                AwardMasterSession._cache = cached
            return cached[1]

    def cached_audit(self) -> Optional[Dict[str, Any]]:
        """The audit of the current build, or None instead of building now."""
        cached = AwardMasterSession._cache
        key = [str(self.snapshots.root.resolve()), self.signature()]
        return cached[1]["audit"] if cached is not None and cached[0] == key else None

    def preview(self) -> Dict[str, Any]:
        return {**self.result()["report"], "last_export": self.last_export()}

    def certified_export(self) -> Dict[str, Any]:
        with self._lock:
            signature = self.signature()
            result = self.result()
        self.service.require_safe(result)
        self._remember(signature, result["report"])
        return result

    def audit_csv(self) -> str:
        return self.service.audit_csv(self.result())

    def items(
        self, kind: str, q: str = "", band: str = "", mode: str = "", reason: str = "",
        limit: int = 100, offset: int = 0,
    ) -> Dict[str, Any]:
        """One page of what was left out ("excluded") or adjusted ("conflicts")."""
        if kind not in ("excluded", "conflicts"):
            raise AwardMasterError(f"Lista desconhecida: {kind}")
        rows = self.result()["audit"][kind]
        q, band, mode = q.strip().upper(), band.strip().upper(), mode.strip().upper()
        found = [
            row for row in rows
            if (not q or q in str(row.get("call") or "").upper())
            and (not band or str(row.get("band") or "").upper() == band)
            and (not mode or str(row.get("mode") or "").upper() == mode)
            and (not reason or row.get("reason_code") == reason)
        ]
        found.sort(key=lambda r: (str(r.get("date") or ""), str(r.get("time") or "")), reverse=True)
        offset, limit = max(0, int(offset)), max(1, min(int(limit), 500))
        return {
            "kind": kind,
            "total": len(rows),
            "filtered_total": len(found),
            "offset": offset,
            "bands": sorted({str(r.get("band") or "").upper() for r in rows} - {""}),
            "modes": sorted({str(r.get("mode") or "").upper() for r in rows} - {""}),
            "items": found[offset:offset + limit],
        }

    def last_export(self) -> Optional[Dict[str, Any]]:
        try:
            data = json.loads(self._last_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def state(self) -> Dict[str, Any]:
        """Cheap status for the daily routine; never builds the Master."""
        last = self.last_export()
        lotw = self.snapshots.summary("LOTW")
        ready = (
            self.snapshots.summary("QRZ").get("records", 0) > 0
            and lotw.get("records", 0) > 0
            and (lotw.get("metadata") or {}).get("confirmations_only") is not True
        )
        return {
            "ready": ready,
            "up_to_date": bool(ready and last and last.get("signature") == self.signature()),
            "last_export": {k: v for k, v in last.items() if k != "signature"} if last else None,
        }

    def _remember(self, signature: List[Any], report: Dict[str, Any]) -> None:
        payload = {
            "generated_at": datetime.now(UTC).isoformat(),
            "records": report["merge"]["master_records"],
            "excluded": report["merge"]["lotw_only_unconfirmed_excluded"],
            "sha256": report["master_sha256"],
            "signature": signature,
        }
        try:
            temp = self._last_path.with_suffix(".tmp")
            temp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            temp.replace(self._last_path)
        except OSError:
            pass  # The download matters more than remembering it.

    def _explain_excluded(self, excluded: List[Dict[str, Any]]) -> None:
        wanted = {str(item.get("call") or "").upper() for item in excluded}
        by_call = defaultdict(list)
        if wanted:
            for record in self.snapshots.load("QRZ").get("records") or []:
                call = str(record.get("CALL") or "").strip().upper()
                moment = self._moment(record.get("QSO_DATE"), record.get("TIME_ON"))
                if call in wanted and moment:
                    by_call[call].append((moment, record))
        for item in excluded:
            item["reason_code"] = "lotw_only"
            moment = self._moment(item.get("date"), item.get("time"))
            if not moment:
                continue
            near = [
                (abs((other - moment).total_seconds()), record)
                for other, record in by_call.get(str(item.get("call") or "").upper(), [])
                if str(record.get("BAND") or "").upper() == str(item.get("band") or "").upper()
            ]
            near = [entry for entry in near if entry[0] <= self.REPEAT_WINDOW_SECONDS]
            if near:
                record = min(near, key=lambda entry: entry[0])[1]
                clock = str(record.get("TIME_ON") or "").replace(":", "")
                item["reason_code"] = "repeated"
                item["repeats_time"] = f"{clock[:2]}:{clock[2:4]}"

    @staticmethod
    def _moment(date: Any, time: Any) -> Optional[datetime]:
        day = str(date or "").replace("-", "")
        clock = (str(time or "").replace(":", "") + "000000")[:6]
        try:
            return datetime.strptime(day + clock, "%Y%m%d%H%M%S")
        except ValueError:
            return None
