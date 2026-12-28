"""Groups the review queue by cause and remembers what the user chose to keep.

A decision here is local: it takes a QSO out of the queue, never touches a
logbook, and can be undone. It holds only while the disagreement is the one the
user saw; if a source changes, the QSO comes back for review.
"""
from __future__ import annotations

import json
import re
import uuid
from collections import Counter, defaultdict
from datetime import UTC, datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence

from .integrity_service import IntegrityStore, _LOCK, _fingerprint, _hash

LOCATION_FIELDS = {"GRIDSQUARE", "STATE", "CNTY", "COUNTRY"}
RST_FIELDS = {"RST_SENT", "RST_RCVD"}
INFO_FIELDS = {"NAME", "QTH", "COMMENT"}
_GRID = re.compile(r"[A-R]{2}\d{2}(?:[A-X]{2}(?:\d{2}(?:[A-X]{2})?)?)?")
# Decisions of the queue live beside the per-provider ones, under this key.
_PROVIDER = "QRZ"
_KEPT = "ACCEPT_EXCEPTION"


def queue_key(row: Dict[str, Any]) -> str:
    return _hash("QUEUE", _fingerprint(row))


def _disagrees(workspace: Any, field: str, reference: Any, value: Any) -> bool:
    a = workspace._comparison_value(field, reference)
    b = workspace._comparison_value(field, value)
    if not a or not b or a == b:
        return False
    if field == "GRIDSQUARE" and min(len(a), len(b)) >= 4 and len(a) % 2 == 0 and len(b) % 2 == 0:
        return not (a.startswith(b) or b.startswith(a))
    return True


def changes_of(workspace: Any, row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The fields that need review, with the QRZ value and who disagrees."""
    records = {p: (s or {}).get("record") or {} for p, s in (row.get("source_records") or {}).items()}
    qrz = records.get("QRZ")
    changes = []
    for field in row.get("difference_fields") or []:
        if field in INFO_FIELDS:
            continue
        values = {p: r.get(field) for p, r in records.items() if p != "QRZ" and r.get(field) not in (None, "")}
        if qrz is not None:
            values = {p: v for p, v in values.items() if _disagrees(workspace, field, qrz.get(field), v)}
        changes.append({"field": field, "qrz": (qrz or {}).get(field) or "", "others": values})
    return changes


def cause_of(item: Dict[str, Any], changes: Sequence[Dict[str, Any]]) -> str:
    if "DUPLICATE" in item["types"]:
        return "duplicate"
    if item["missing_in"]:
        return "mixed" if changes and "QRZ" in item["sources"] else "presence"
    fields = {c["field"] for c in changes}
    if fields and fields <= RST_FIELDS:
        return "rst"
    if fields and fields <= LOCATION_FIELDS:
        grid = next((c["qrz"] for c in changes if c["field"] == "GRIDSQUARE"), None)
        if grid and not _GRID.fullmatch(str(grid).strip().upper()):
            return "grid_invalid"
        providers = {p for c in changes for p in c["others"]}
        return f"location:{providers.pop()}" if len(providers) == 1 else "location"
    return "mixed"


def signature_of(row: Dict[str, Any], missing: Iterable[str], changes: Sequence[Dict[str, Any]]) -> str:
    return _hash(
        sorted(missing), bool(row.get("duplicate")),
        [[c["field"], str(c["qrz"]), sorted((p, str(v)) for p, v in c["others"].items())] for c in changes],
    )


def groups_of(items: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One entry per cause, the rare ones first: they are the likely mistakes."""
    grouped = defaultdict(list)
    for item in items:
        grouped[item["cause"]].append(item)
    result = []
    for cause, members in grouped.items():
        providers = Counter(
            p for item in members
            for p in {*item["missing_in"], *(p for c in item["changes"] for p in c["others"])}
        )
        result.append({
            "cause": cause,
            "total": len(members),
            "providers": [p for p, _ in providers.most_common()],
            "calls": list(dict.fromkeys(item["call"] for item in members))[:6],
        })
    return sorted(result, key=lambda g: (g["total"], g["cause"]))


class ReviewDecisions:
    def __init__(self, store: IntegrityStore) -> None:
        self.store = store
        self._latest: Optional[Dict[str, Dict[str, Any]]] = None

    def latest(self) -> Dict[str, Dict[str, Any]]:
        """Kept QSOs by queue key, with the batch and the state they were kept in."""
        if self._latest is None:
            self._latest = {}
            for (key, provider), row in self.store.decisions().items():
                if provider != _PROVIDER or row["decision"] != _KEPT:
                    continue
                try:
                    evidence = json.loads(row["evidence"])
                except (TypeError, ValueError):
                    continue
                if isinstance(evidence, dict) and evidence.get("batch"):
                    self._latest[key] = {**evidence, "created_at": row["created_at"], "reason": row["reason"]}
        return self._latest

    def is_kept(self, row: Dict[str, Any], signature: str) -> bool:
        latest = self.latest()
        if not latest:
            return False
        kept = latest.get(queue_key(row))
        return bool(kept and kept.get("signature") == signature)

    def keep(self, entries: Sequence[Dict[str, Any]], cause: str, reason: str) -> str:
        batch = uuid.uuid4().hex[:16]
        self._write([
            (entry["key"], _KEPT, reason, {
                "batch": batch, "cause": cause, "signature": entry["signature"],
                "case": {k: entry["item"].get(k) for k in ("call", "date", "time", "band", "mode", "message")},
            })
            for entry in entries
        ])
        return batch

    def undo(self, batch: str) -> int:
        found = [(key, kept) for key, kept in self.latest().items() if kept["batch"] == batch]
        self._write([
            (key, "NEEDS_REVIEW", "Decisão desfeita: o QSO voltou para a fila", {"undo": batch, "case": kept.get("case")})
            for key, kept in found
        ])
        return len(found)

    def batches(self) -> List[Dict[str, Any]]:
        found: Dict[str, Dict[str, Any]] = {}
        for kept in self.latest().values():
            entry = found.setdefault(kept["batch"], {
                "batch": kept["batch"], "cause": kept.get("cause"),
                "created_at": kept["created_at"], "total": 0, "calls": [],
            })
            entry["total"] += 1
            call = (kept.get("case") or {}).get("call")
            if call and call not in entry["calls"] and len(entry["calls"]) < 6:
                entry["calls"].append(call)
        return sorted(found.values(), key=lambda b: b["created_at"], reverse=True)

    def _write(self, rows: Sequence[tuple]) -> None:
        now = datetime.now(UTC).isoformat()
        # One transaction: a group is kept or undone as a whole.
        with _LOCK, self.store._connect() as db:
            db.executemany(
                "INSERT INTO decisions(case_key,provider,decision,reason,evidence,created_at) VALUES(?,?,?,?,?,?)",
                [(key, _PROVIDER, decision, reason, json.dumps(evidence, ensure_ascii=False, default=str), now)
                 for key, decision, reason, evidence in rows],
            )
            db.commit()
        self._latest = None
