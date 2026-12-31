"""Warns when the place recorded in a new QSO does not fit its callsign.

Logging programs guess the country from the callsign and get calls such as
W1AW/9WI wrong, and QRZ fills empty fields by itself. The error then spreads
to the other logbooks. This check only reads the local copies.

Few false alarms matter more than catching everything: a value that LoTW
confirms is never questioned, and one that the user accepted for a station is
not questioned again for the same station.
"""
from __future__ import annotations

import json
import math
import re
import uuid
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

from .alignment_service import DEFAULT_GRIDS, LotwReferee
from .award_master_service import US_STATES
from .callsign_service import (
    USA, entity_exists, entity_name, entity_of_call, state_of_call, us_state_suffix, zones_of,
)
from .integrity_service import _LOCK, IntegrityStore, _hash
from .iota_groups import iota_outside_entities
from .qso_manager_activity import QSOManagerActivityStore
from .qso_manager_workspace import QSOManagerWorkspace
from .review_queue import _GRID
from .us_grid6_states import states_of_grid6
from .us_grid_states import STATES_BY_GRID4, cq_zone_of_state

CANADA, BRAZIL, ALASKA, HAWAII = "1", "108", "6", "110"
STATES: Dict[str, FrozenSet[str]] = {
    USA: frozenset(US_STATES | {"DC"}),
    CANADA: frozenset("AB BC MB NB NL NS NT NU ON PE QC SK YT".split()),
    BRAZIL: frozenset(
        "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()),
    ALASKA: frozenset({"AK"}),
    HAWAII: frozenset({"HI"}),
}
# Calls of these countries are kept, or were issued, across their own entities.
FAMILIES = (
    frozenset({USA, ALASKA, HAWAII, "202", "285", "103", "166", "9", "174"}),
    frozenset({"223", "279", "294", "265", "106", "114", "122"}),
)
_ITU_BY_STATE = {
    **dict.fromkeys("AZ CA ID NV OR UT WA".split(), "6"),
    **dict.fromkeys("AR CO IA KS LA MN MO ND NE NM OK SD TX WY".split(), "7"),
    **dict.fromkeys(
        "AL CT DC DE FL GA IL IN KY MA MD ME MI MS NC NH NJ NY OH PA RI SC TN VA VT WI WV".split(), "8"),
}
# OP21PM is what QRZ fills in for Asian Russia. IN80 and JN62 are also Madrid and
# central Italy: with four characters they are what a station there really sends.
_DEFAULT_GRIDS = (DEFAULT_GRIDS | {"OP21PM", "OO62"}) - {"IN80", "JN62"}
NO_IOTA = {"", "NONE", "BLANK", "N/A"}
FAR_KM = 500
MIN_KNOWN_GRIDS = 5
PERIODS = (7, 30, 90, 0)
_PROVIDER = "QSO_CHECK"
_ACCEPTED = "ACCEPT_EXCEPTION"


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _number(value: Any) -> str:
    return _text(value).lstrip("0")


def _position(grid4: str) -> Tuple[float, float]:
    return (
        math.radians((ord(grid4[1]) - 65) * 10 + int(grid4[3]) - 89.5),
        math.radians((ord(grid4[0]) - 65) * 20 + int(grid4[2]) * 2 - 179),
    )


def _km(a: str, b: str) -> float:
    (lat_a, lon_a), (lat_b, lon_b) = _position(a), _position(b)
    h = math.sin((lat_b - lat_a) / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    return 12742 * math.asin(min(1.0, math.sqrt(h)))


class Evidence:
    """What LoTW confirmed: per QSO, and the grids each country is known to have."""

    def __init__(self, records: Sequence[Dict[str, Any]]) -> None:
        self.referee = LotwReferee(records)
        self.grids: Dict[str, Dict[str, set]] = defaultdict(lambda: defaultdict(set))
        for record in records:
            grid = _text(record.get("GRIDSQUARE")).upper()
            if _text(record.get("QSL_RCVD")).upper() == "Y" and _GRID.fullmatch(grid):
                self.grids[_number(record.get("DXCC"))][grid[:4]].add(_text(record.get("CALL")).upper())

    def km_from_known(self, dxcc: str, grid4: str, call: str) -> Optional[int]:
        """Distance to the nearest grid that another station of the country confirmed."""
        known = self.grids.get(dxcc) or {}
        others = [grid for grid, calls in known.items() if calls - {call}]
        if len(others) < MIN_KNOWN_GRIDS:
            return None
        return 0 if grid4 in others else round(min(_km(grid4, grid) for grid in others))


def check_record(record: Dict[str, Any], row: Dict[str, Any], evidence: Evidence, from_qrz: bool = True) -> List[Dict[str, str]]:
    """Findings of one QSO: {field, kind, value, suggestion, reason}."""
    call = _text(record.get("CALL")).upper()
    findings: List[Dict[str, str]] = []
    if re.search(r"/(MM|AM)(/|$)", call):
        return findings

    def lotw(field: str) -> str:
        return evidence.referee.value(row, field)

    def add(field: str, value: str, suggestion: str, reason: str) -> None:
        findings.append({
            "field": field, "kind": "wrong" if value else "empty",
            "value": value, "suggestion": suggestion, "reason": reason,
        })

    # Country
    dxcc, expected = _number(record.get("DXCC")), entity_of_call(call)
    place = dxcc or expected
    if not entity_exists(dxcc):
        if from_qrz and expected:
            add("COUNTRY", _text(record.get("COUNTRY")), entity_name(expected),
                f"O QSO está sem país; {call} é de {entity_name(expected)}.")
        place = expected
    elif expected and expected != dxcc and _number(lotw("DXCC")) != dxcc:
        if "/" in call or not any({dxcc, expected} <= family for family in FAMILIES):
            add("COUNTRY", _text(record.get("COUNTRY")) or entity_name(dxcc), entity_name(expected),
                f"O indicativo {call} é de {entity_name(expected)}.")
            place = expected

    # Grid
    grid = _text(record.get("GRIDSQUARE")).upper()
    grid_ok = bool(_GRID.fullmatch(grid)) and not grid.startswith("AA00")
    lotw_grid = lotw("GRIDSQUARE")
    grid_confirmed = grid_ok and lotw_grid[:4] == grid[:4]
    grid_reason = ""
    if grid and not grid_ok:
        grid_reason = "Esse grid não existe."
    elif grid and not grid_confirmed:
        if grid in _DEFAULT_GRIDS or grid[:6] in _DEFAULT_GRIDS:
            grid_reason = "É um grid genérico, que o QRZ costuma preencher sozinho para o país inteiro."
        elif place == USA and not STATES_BY_GRID4.get(grid[:4], frozenset()) - {"AK", "HI"}:
            grid_reason = f"O grid {grid[:4]} fica fora dos Estados Unidos."
        elif place and place != USA:
            distance = evidence.km_from_known(place, grid[:4], call)
            if distance and distance > FAR_KM:
                grid_reason = (
                    f"O grid {grid[:4]} fica a {distance} km do ponto mais próximo que o LoTW já confirmou em {entity_name(place)}.")

    # State
    state = _text(record.get("STATE")).upper()
    states = STATES.get(place)
    if states:
        lotw_state = lotw("STATE")
        if lotw_state not in states:
            lotw_state = ""
        in_suffix = us_state_suffix(call)
        of_grid: FrozenSet[str] = frozenset()
        if place == USA and grid and not grid_reason:
            of_grid = states_of_grid6(grid) or STATES_BY_GRID4.get(grid[:4], frozenset())
        best = lotw_state or state_of_call(call)
        if best not in states:
            best = ""
        if not best and len(states) == 1:
            best = next(iter(states))
        if not best and len(of_grid) == 1:
            best = next(iter(of_grid))
        if not state:
            # In Brazil the PU calls do not say the state, so there is nothing to offer.
            if best or place in (USA, CANADA):
                add("STATE", "", best, _why_state(best, lotw_state, call, grid))
        elif state not in states:
            add("STATE", state, best, f"{state} não é um estado de {entity_name(place)}.")
        elif not lotw_state:
            # Where LoTW confirms another state the difference is known, and may be
            # deliberate: QRZ and LoTW awards each follow their own value.
            if in_suffix and in_suffix != state:
                add("STATE", state, in_suffix, f"O indicativo {call} indica o estado {in_suffix}.")
            elif place in (CANADA, BRAZIL) and best and best != state:
                add("STATE", state, best, f"O prefixo de {call} é de {best}.")
        found = next((f for f in findings if f["field"] == "STATE"), None)
        # The state to trust when judging the grid and the zone.
        right = (found["suggestion"] if found else state)
        if of_grid and right and right not in of_grid and not grid_confirmed and not (lotw_state and found is None):
            if in_suffix:
                grid_reason = f"O grid {grid} não fica em {right}."
            elif not found:
                options = " ou ".join(sorted(of_grid))
                right = options if len(of_grid) == 1 else ""
                add("STATE", state, right, f"O grid {grid} fica em {options}, não em {state}.")
        state = right
    if grid_reason:
        add("GRIDSQUARE", grid, lotw_grid if lotw_grid != grid else "", grid_reason)

    # Zones
    for field, name in (("CQZ", "CQ"), ("ITUZ", "ITU")):
        zone, zones = _number(record.get(field)), zones_of(place, field)
        if place == USA and state in US_STATES | {"DC"}:
            by_state = cq_zone_of_state(state) if field == "CQZ" else _ITU_BY_STATE.get(state, "")
        else:
            by_state = next(iter(zones)) if len(zones) == 1 else ""
        # ITU zones of the states near a border vary with the source: only the CQ ones are strict.
        wrong = zone not in zones or (field == "CQZ" and by_state and zone != by_state)
        if zone and zones and wrong and _number(lotw(field)) != zone:
            where = state if place == USA and by_state and zone in zones else entity_name(place)
            add(field, zone, by_state, f"A zona {name} {zone} não existe em {where}.")

    # IOTA
    iota = _text(record.get("IOTA")).upper()
    if place and iota not in NO_IOTA and iota_outside_entities(iota, [place]) and lotw("IOTA") != iota:
        add("IOTA", iota, "", f"O grupo {iota} não existe em {entity_name(place)}. Ele pode vir do perfil da estação no QRZ.")

    order = ("COUNTRY", "STATE", "GRIDSQUARE", "CQZ", "ITUZ", "IOTA")
    return sorted(findings, key=lambda f: order.index(f["field"]))


def _why_state(best: str, lotw_state: str, call: str, grid: str) -> str:
    if not best:
        return "O estado está vazio."
    if lotw_state:
        return f"O estado está vazio; o LoTW confirma {best}."
    if state_of_call(call) == best:
        return f"O estado está vazio; o indicativo {call} é de {best}."
    return f"O estado está vazio; o grid {grid} fica em {best}." if grid else f"O estado está vazio; só pode ser {best}."


class QsoCheckService:
    _cache: Dict[str, Tuple[Any, Any]] = {}

    def __init__(self, workspace: QSOManagerWorkspace) -> None:
        self.workspace = workspace
        self.snapshots = workspace.hub.snapshots
        self.store = IntegrityStore(root=self.snapshots.root.parent)

    def _cached(self, name: str, signature: Any, build: Any) -> Any:
        key = f"{self.snapshots.root.resolve()}|{name}"
        found = QsoCheckService._cache.get(key)
        if found is None or found[0] != signature:
            found = (signature, build())
            QsoCheckService._cache[key] = found
        return found[1]

    def _lotw_signature(self) -> Tuple[Any, ...]:
        summary = self.snapshots.summary("LOTW")
        return (summary.get("downloaded_at"), summary.get("records"))

    def _evidence(self) -> Evidence:
        return self._cached(
            "evidence", self._lotw_signature(), lambda: Evidence(self.snapshots.load("LOTW").get("records") or []))

    # ----- what the user accepted ------------------------------------------

    @staticmethod
    def _key(call: str, finding: Dict[str, str]) -> str:
        # Per station and value, not per QSO: a remote station keeps the same grid tomorrow.
        # The suggestion is part of it, so new evidence brings the question back.
        return _hash("QSO_CHECK", call, finding["field"], finding["value"].upper(), finding["suggestion"].upper())

    def _accepted(self) -> Dict[str, Dict[str, Any]]:
        def load() -> Dict[str, Dict[str, Any]]:
            found = {}
            for (key, provider), row in self.store.decisions().items():
                if provider == _PROVIDER and row["decision"] == _ACCEPTED:
                    found[key] = {**json.loads(row["evidence"]), "created_at": row["created_at"]}
            return found
        return self._cached("accepted", self.store.revision(), load)

    # ----- reading ----------------------------------------------------------

    def _findings(self, row: Dict[str, Any], evidence: Evidence) -> List[Dict[str, str]]:
        return check_record(row["canonical_record"], row, evidence, from_qrz=row["canonical_provider"] == "QRZ")

    def for_row(self, row: Dict[str, Any]) -> List[Dict[str, Any]]:
        accepted = self._accepted()
        return [
            {**f, "accepted": self._key(row["call"], f) in accepted}
            for f in self._findings(row, self._evidence())
        ]

    def _open(self, days: int, today: Optional[date] = None) -> Tuple[int, List[Dict[str, Any]]]:
        rows, _ = self.workspace._cached()
        since = ((today or datetime.now(UTC).date()) - timedelta(days=days)).isoformat() if days else ""
        accepted = self._accepted()
        signature = (self.workspace._signature(), self._lotw_signature(), self.store.revision(), since)

        def build() -> Tuple[int, List[Dict[str, Any]]]:
            evidence = self._evidence()
            checked, items = 0, []
            for row in rows:
                if (row["date"] or "") < since:
                    continue
                checked += 1
                findings = [
                    f for f in self._findings(row, evidence) if self._key(row["call"], f) not in accepted
                ]
                if findings:
                    items.append({
                        **{k: row[k] for k in ("logical_id", "call", "date", "time", "band", "mode")},
                        "provider": row["canonical_provider"],
                        "kind": "wrong" if any(f["kind"] == "wrong" for f in findings) else "empty",
                        "findings": findings,
                    })
            return checked, items
        return self._cached(f"open-{days}", signature, build)

    def summary(self, days: int = 30) -> Dict[str, Any]:
        checked, items = self._open(days)
        counts = Counter(item["kind"] for item in items)
        return {"days": days, "checked": checked, "wrong": counts["wrong"], "empty": counts["empty"]}

    def report(self, days: int = 30) -> Dict[str, Any]:
        if days not in PERIODS:
            raise ValueError("Período inválido")
        _, items = self._open(days)
        batches: Dict[str, Dict[str, Any]] = {}
        for entry in self._accepted().values():
            batch = batches.setdefault(entry["batch"], {
                "batch": entry["batch"], "created_at": entry["created_at"], "calls": [], "fields": [],
            })
            for name, value in (("calls", entry["call"]), ("fields", entry["field"])):
                if value not in batch[name]:
                    batch[name].append(value)
        return {
            **self.summary(days), "items": items, "lotw": bool(self.snapshots.summary("LOTW").get("records")),
            "accepted": sorted(batches.values(), key=lambda b: b["created_at"], reverse=True),
        }

    # ----- decisions --------------------------------------------------------

    def _write(self, rows: Sequence[Tuple[str, str, str, Dict[str, Any]]]) -> None:
        now = datetime.now(UTC).isoformat()
        with _LOCK, self.store._connect() as db:
            db.executemany(
                "INSERT INTO decisions(case_key,provider,decision,reason,evidence,created_at) VALUES(?,?,?,?,?,?)",
                [(key, _PROVIDER, decision, reason, json.dumps(evidence, ensure_ascii=False), now)
                 for key, decision, reason, evidence in rows],
            )

    def _log(self, message: str, batch: str) -> None:
        QSOManagerActivityStore(root=self.snapshots.root.parent).append("DECISION", message, {"batch": batch})

    def accept(self, logical_ids: Sequence[str]) -> Dict[str, Any]:
        """The values are right as they are: stop asking about them. No logbook is changed."""
        evidence, accepted, batch = self._evidence(), self._accepted(), uuid.uuid4().hex[:16]
        found = {}
        for logical_id in logical_ids:
            row = self.workspace._raw(logical_id)
            for finding in self._findings(row, evidence):
                key = self._key(row["call"], finding)
                if key not in accepted:
                    found[key] = (key, _ACCEPTED, "Conferido: o valor está certo", {
                        "batch": batch, "call": row["call"], "field": finding["field"], "value": finding["value"],
                    })
        if not found:
            raise ValueError("Esses avisos mudaram ou já foram aceitos. Confira a lista de novo")
        self._write(list(found.values()))
        calls = sorted({entry[3]["call"] for entry in found.values()})
        self._log(f"Avisos aceitos como certos: {', '.join(calls[:6])}", batch)
        return {"batch": batch, "accepted": len(found), "calls": calls}

    def undo(self, batch: str) -> Dict[str, Any]:
        found = [(key, entry) for key, entry in self._accepted().items() if entry["batch"] == batch]
        if not found:
            raise ValueError("Essa decisão já foi desfeita ou não existe")
        self._write([(key, "NEEDS_REVIEW", "Aceite desfeito: o aviso voltou", entry) for key, entry in found])
        self._log(f"{len(found)} aviso(s) voltaram para a conferência", batch)
        return {"batch": batch, "restored": len(found)}
