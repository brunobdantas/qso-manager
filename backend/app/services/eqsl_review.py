"""Cards that the automatic eQSL -> QRZ rule leaves out, ready for a decision.

The automatic rule needs a strict 1:1 relationship inside two minutes. Clocks
that are a few minutes off, and QSOs logged twice, never pass it. This module
pairs those cards with the nearest QSO (up to five minutes, also across
midnight) so that the operator can approve or ignore each pair. Nothing here
writes anything, and nothing here is ever written without that approval.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path
import threading
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

UNMATCHED_LABELS = {
    "SWL": "Cartões de radioescuta (SWL)",
    "OTHER_CARD": "O QSO mais próximo já tem outro cartão",
    "MODE": "Mesmo contato com modo diferente",
    "BAND": "Mesmo horário em outra banda",
    "TIME": "Horário distante demais",
    "ABSENT": "QSO não encontrado no QRZ",
}
UNMATCHED_ITEMS = 200
GENERIC_MODES = {
    "MFSK": {"FT4", "FT2", "FST4", "JS8", "MFSK8", "MFSK16", "Q65"},
    "PSK": {"PSK31", "PSK63", "PSK125"},
}
SAME_CONTACT_SECONDS = 12 * 3600


def pair_id(item: Dict[str, Any]) -> str:
    """Stable identity of one card/QSO pair, independent of list positions."""
    keys = ("logid", "call", "eqsl_date", "time_eqsl", "band", "mode_eqsl", "target_date")
    payload = "|".join(str(item.get(key) or "") for key in keys)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


class EqslIgnoredStore:
    """Pairs the operator asked not to see again. Local only, and reversible."""

    _lock = threading.RLock()

    def __init__(self, root: Path) -> None:
        self.path = Path(root) / "review" / "eqsl-qrz-ignored.json"

    def load(self) -> Dict[str, Dict[str, Any]]:
        if not self.path.exists():
            return {}
        return dict(json.loads(self.path.read_text(encoding="utf-8")))

    def _save(self, rows: Dict[str, Dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        temp.replace(self.path)

    def add(self, items: Iterable[Dict[str, Any]]) -> int:
        keys = ("call", "qso_date", "time_qrz", "time_eqsl", "band", "mode_qrz", "mode_eqsl", "delta_seconds")
        with self._lock:
            rows, added = self.load(), 0
            for item in items:
                if item["pair_id"] in rows:
                    continue
                rows[item["pair_id"]] = {
                    **{key: item.get(key) for key in keys},
                    "ignored_at": datetime.now(UTC).isoformat(),
                }
                added += 1
            if added:
                self._save(rows)
            return added

    def remove(self, ids: Iterable[str]) -> int:
        with self._lock:
            rows = self.load()
            removed = [key for key in set(ids) if rows.pop(key, None) is not None]
            if removed:
                self._save(rows)
            return len(removed)


class ReviewBuilder:
    """Pair what is left with the nearest card, using the service's own rules."""

    def __init__(self, service: Any, window_seconds: int) -> None:
        self.service = service
        self.window = window_seconds

    def _instant(self, row: Dict[str, Any]) -> Optional[int]:
        seconds = self.service._time_seconds(row)
        try:
            day = datetime.strptime(self.service._date(row), "%Y%m%d").toordinal()
        except ValueError:
            return None
        return None if seconds is None else day * 86400 + seconds

    def _same_mode(self, a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        if self.service._mode_compatible(a, b):
            return True
        voice = {"SSB", "USB", "LSB"}
        return self.service._effective_mode(a) in voice and self.service._effective_mode(b) in voice

    def _generic_mode(self, a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        """One side names only the family: MFSK for FT4, PSK for PSK63."""
        modes = {self.service._effective_mode(a), self.service._effective_mode(b)}
        for family, members in GENERIC_MODES.items():
            if family in modes and modes <= members | {family}:
                return True
        return False

    def build(
        self,
        qrz_rows: List[Dict[str, Any]],
        cards: List[Dict[str, Any]],
        swl_cards: List[Dict[str, Any]],
        used_qrz: Set[int],
        used_cards: Set[int],
    ) -> Dict[str, Any]:
        service = self.service
        # An identical record that already has the mark means that QRZ stored a
        # copy once. Writing to the other one could only create another copy.
        marked = {
            service._identity_key(row) for row in qrz_rows if service._live_state(row)[0] == "Y"
        }
        by_call: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        for q, row in enumerate(qrz_rows):
            at = self._instant(row)
            if at is not None:
                by_call[service._call(row)].append((at, q))

        edges: List[Tuple[int, int, int]] = []
        of_card: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
        of_qso: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
        for e, card in enumerate(cards):
            at = self._instant(card)
            if at is None:
                continue
            for q_at, q in by_call.get(service._call(card), []):
                delta = abs(q_at - at)
                if delta > self.window or service._band(qrz_rows[q]) != service._band(card):
                    continue
                if not (self._same_mode(qrz_rows[q], card) or self._generic_mode(qrz_rows[q], card)):
                    continue
                of_card[e].append((q, delta))
                of_qso[q].append((e, delta))
                if e not in used_cards and q not in used_qrz:
                    edges.append((delta, q, e))

        taken_q, taken_e = set(used_qrz), set(used_cards)

        def aligned(q: int, e: int) -> bool:
            received, date = service._live_state(qrz_rows[q])
            return received == "Y" and date == cards[e]["_EQSL_TARGET_DATE"]

        # A QSO that already carries this very card keeps it, even when a
        # repeated copy of the QSO is a few seconds closer.
        edges.sort()
        for _delta, q, e in edges:
            if q not in taken_q and e not in taken_e and aligned(q, e):
                taken_q.add(q)
                taken_e.add(e)

        pairs: List[Dict[str, Any]] = []
        for delta, q, e in edges:
            if q in taken_q or e in taken_e:
                continue
            rivals = [
                (delta, q2, e) for q2, d in of_card[e] if q2 != q and d == delta and q2 not in taken_q
            ] + [
                (delta, q, e2) for e2, d in of_qso[q] if e2 != e and d == delta and e2 not in taken_e
            ]
            if rivals:
                # Equally close: the operator picks one of them.
                group = [(delta, q, e), *rivals]
                confidence = "TIE"
            else:
                group = [(delta, q, e)]
                unique = len(of_card[e]) == 1 and len(of_qso[q]) == 1
                if not self._same_mode(qrz_rows[q], cards[e]):
                    confidence = "MODE"
                else:
                    confidence = "UNIQUE" if unique else "NEAREST"
            for d, q2, e2 in group:
                pairs.append(self._item(qrz_rows, cards, q2, e2, d, confidence))
                taken_q.add(q2)
                taken_e.add(e2)

        # A QSO that already has an eQSL date only differs in that date. That
        # is not a missing confirmation, so it does not ask for a decision.
        review = [
            p for p in pairs
            if p["logid"]
            and not (p["current_received"] == "Y" and p["current_date"])
            and not (p["current_received"] != "Y" and service._identity_key(qrz_rows[p["qrz_index"]]) in marked)
        ]
        review.sort(key=lambda x: (x["qso_date"], x["time_qrz"], x["call"]), reverse=True)
        return {
            "review": review,
            "unmatched": self._unmatched(qrz_rows, cards, swl_cards, by_call, of_card, taken_e),
        }

    def _item(self, qrz_rows, cards, q, e, delta, confidence) -> Dict[str, Any]:
        item = self.service._candidate_view(q, qrz_rows[q], e, cards[e], delta)
        item["confidence"] = confidence
        return item

    def _unmatched(self, qrz_rows, cards, swl_cards, by_call, of_card, taken) -> List[Dict[str, Any]]:
        service = self.service
        groups: Dict[str, List[Dict[str, Any]]] = {reason: [] for reason in UNMATCHED_LABELS}

        def view(card: Dict[str, Any], near: Optional[Tuple[int, int]] = None) -> Dict[str, Any]:
            row = {
                "call": service._call(card),
                "qso_date": service._date(card),
                "time": service._time_hhmm(card),
                "band": service._band(card),
                "mode": service._effective_mode(card),
            }
            if near:
                qso = qrz_rows[near[1]]
                row["nearest"] = {
                    "logid": service._logid(qso),
                    "qso_date": service._date(qso),
                    "time": service._time_hhmm(qso),
                    "band": service._band(qso),
                    "mode": service._effective_mode(qso),
                    "delta_seconds": near[0],
                }
            return row

        groups["SWL"] = [view(card) for card in swl_cards]
        for e, card in enumerate(cards):
            if e in taken:
                continue
            at = self._instant(card)
            if of_card.get(e):
                q, delta = min(of_card[e], key=lambda row: row[1])
                groups["OTHER_CARD"].append(view(card, (delta, q)))
                continue
            near = sorted((abs(q_at - at), q) for q_at, q in by_call.get(service._call(card), [])) if at is not None else []
            same_time = [row for row in near if row[0] <= self.window]
            same_band = [row for row in near if service._band(qrz_rows[row[1]]) == service._band(card)]
            reason, best = "ABSENT", None
            for row in same_time:
                reason, best = ("MODE" if row in same_band else "BAND"), row
                if reason == "MODE":
                    break
            if best is None:
                best = next((row for row in same_band
                             if row[0] <= SAME_CONTACT_SECONDS and self._same_mode(qrz_rows[row[1]], card)), None)
                reason = "TIME" if best else "ABSENT"
            groups[reason].append(view(card, best))

        out = []
        for reason, items in groups.items():
            items.sort(key=lambda x: (x["qso_date"], x["time"], x["call"]), reverse=True)
            out.append({
                "reason": reason,
                "label": UNMATCHED_LABELS[reason],
                "count": len(items),
                "items": items[:UNMATCHED_ITEMS],
            })
        return out
