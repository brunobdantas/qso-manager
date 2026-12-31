"""Bring WRL into line with QRZ, each QSO with its own QRZ value.

QRZ is the reference, but not every QRZ value is right: some grids are the
centre of a country that QRZ fills in by itself. LoTW is the referee: when it
confirms a value that is not the QRZ one, the QSO is only shown for review.

Every write is preceded by a live read and by a line in a journal with the old
values, so a batch can be undone, also after a crash.

Values that WRL lacks, or holds in a shorter form, come in a group of their own:
filling them replaces nothing.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
import uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set

from ..adapters.cloud_logs import CloudRateLimitError
from .integrity_service import _hash
from .iota_groups import iota_outside_entities
from .online_service import OnlineService
from .qso_manager_activity import QSOManagerActivityStore
from .qso_manager_workspace import QSOManagerWorkspace
from .review_queue import _GRID, changes_of

logger = logging.getLogger(__name__)

TARGET = "WRL"
FIELDS = ("GRIDSQUARE", "STATE", "RST_SENT", "RST_RCVD")
IDENTITY = ("CALL", "QSO_DATE", "TIME_ON", "BAND")
# Grids that QRZ was seen filling in for a whole country (28/12/2026).
DEFAULT_GRIDS = {
    "GH49EQ", "GH45AS", "IN80DJ", "FF75QQ", "JN62KS", "KO85SS", "KO86MA", "EM17IQ", "OO62MG", "KN59RB",
    # Seen on 29/12/2026, each for stations far from it.
    "FF74DL", "FF46RQ", "GH28XL", "IL27GW", "IO91VL", "JN18EU", "JO20LW", "JO55TN", "KO02MG", "PM85IO", "PM86TF",
    "FF75", "GH49", "IN80", "JN62",
}
# Only here is STATE a code that awards use; elsewhere QRZ holds free text ("D", "Att").
STATE_COUNTRIES = ("UNITED STATES", "USA", "ALASKA", "HAWAII", "CANADA", "BRAZIL")
_IOTA = re.compile(r"(?:AF|AN|AS|EU|NA|OC|SA)-\d{3}")
# QRZ fills these back in by itself after they were cleared there (29/12/2026).
CLEARED_IOTAS = {("EB5AG", "EU-093")}
ALREADY = "já estava igual ao QRZ"
RUNNING = {"queued", "running"}


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _stamp(record: Dict[str, Any]) -> Optional[datetime]:
    date = _text(record.get("QSO_DATE")).replace("-", "")
    clock = _text(record.get("TIME_ON")).replace(":", "")[:4]
    try:
        return datetime.strptime(date + clock, "%Y%m%d%H%M")
    except ValueError:
        return None


def _same(field: str, a: Any, b: Any) -> bool:
    return QSOManagerWorkspace._comparison_value(field, a) == QSOManagerWorkspace._comparison_value(field, b)


class LotwReferee:
    """What LoTW confirmed for a QSO, and for the same station in general."""

    def __init__(self, records: Iterable[Dict[str, Any]]) -> None:
        self.by_call: Dict[str, List[tuple]] = defaultdict(list)
        for record in records:
            when = _stamp(record)
            if when and _text(record.get("QSL_RCVD")).upper() == "Y":
                self.by_call[_text(record.get("CALL")).upper()].append((when, record))

    def of_qso(self, row: Dict[str, Any], field: str) -> str:
        """The value LoTW confirms for this very QSO."""
        when = _stamp({"QSO_DATE": row.get("date"), "TIME_ON": row.get("time")})
        band = _text(row.get("band")).upper()
        for stamp, record in self.by_call.get(_text(row.get("call")).upper()) or []:
            if when and abs((stamp - when).total_seconds()) <= 600 and _text(record.get("BAND")).upper() == band:
                value = _text(record.get(field)).upper()
                if value:
                    return value
        return ""

    def value(self, row: Dict[str, Any], field: str) -> str:
        """The value LoTW confirms for this QSO, or for every other QSO of the call."""
        exact = self.of_qso(row, field)
        if exact:
            return exact
        found = self.by_call.get(_text(row.get("call")).upper()) or []
        # A portable call or an expedition moves: only the plain call may be generalised.
        if "/" in _text(row.get("call")):
            return ""
        size = 4 if field == "GRIDSQUARE" else None
        values = {_text(r.get(field)).upper()[:size] for _, r in found if _text(r.get(field))}
        return values.pop() if len(values) == 1 else ""


class AlignmentService:
    # WRL accepts 60 writes a minute; stay under it, whatever the number of workers.
    WRITE_INTERVAL = 1.1
    WORKERS = 3
    # A longer wait means that the limit of the day is spent.
    MAX_RATE_WAIT = 120.0
    MAX_CONSECUTIVE_FAILURES = 3

    _lock = threading.RLock()
    _job: Optional[Dict[str, Any]] = None

    def __init__(self, online: Optional[OnlineService] = None, sleep: Callable[[float], None] = time.sleep) -> None:
        self.online = online or OnlineService()
        self.snapshots = self.online.snapshots
        self.sleep = sleep
        self.journals: Path = self.snapshots.root / "alignment"
        self._journal_lock = threading.Lock()
        self._pace_lock = threading.Lock()
        self._next_write = 0.0

    # ----- plan -----------------------------------------------------------

    @staticmethod
    def _suspicious_grids(rows: Sequence[Dict[str, Any]], referee: LotwReferee) -> Set[str]:
        """6-character QRZ grids that LoTW denies for more stations than it backs."""
        votes: Dict[str, tuple] = defaultdict(lambda: (set(), set()))
        for row in rows:
            record = ((row.get("source_records") or {}).get("QRZ") or {}).get("record") or {}
            grid = _text(record.get("GRIDSQUARE")).upper()[:6]
            confirmed = referee.value(row, "GRIDSQUARE") if len(grid) == 6 else ""
            if confirmed:
                votes[grid][0 if confirmed[:4] == grid[:4] else 1].add(row["call"])
        return {grid for grid, (yes, no) in votes.items() if len(no) >= 2 and len(no) > len(yes)}

    def _judge(self, row: Dict[str, Any], change: Dict[str, Any], referee: LotwReferee, defaults: Set[str]) -> str:
        """confirmed, unproven, or the reason why the QRZ value must not be copied."""
        field, value = change["field"], _text(change["to"]).upper()
        if field in ("RST_SENT", "RST_RCVD"):
            # LoTW carries no report; the QRZ one is the user's own log.
            return "confirmed" if re.fullmatch(r"[+-]?\d{1,3}", value) else "invalid"
        if field == "GRIDSQUARE" and (not _GRID.fullmatch(value) or value.startswith("AA00")):
            return "invalid"
        if field == "STATE" and not (
            re.fullmatch(r"[A-Z]{2}", value) and _text(row.get("country")).upper().startswith(STATE_COUNTRIES)
        ):
            return "state_text"
        confirmed = referee.value(row, field)
        if confirmed:
            change["lotw"] = confirmed
            size = 4 if field == "GRIDSQUARE" else None
            # Same square on both sides: do not replace the subsquare LoTW backs.
            if size and len(confirmed) >= 6 and _text(change["from"]).upper()[:6] == confirmed[:6] != value[:6]:
                return "lotw_disagrees"
            return "confirmed" if confirmed[:size] == value[:size] else "lotw_disagrees"
        if field == "GRIDSQUARE" and value[:6] in defaults:
            return "default_grid"
        return "unproven"

    def _fill(
        self, row: Dict[str, Any], qrz: Dict[str, Any], wrl: Dict[str, Any], referee: LotwReferee, defaults: Set[str],
        with_iota: bool,
    ) -> List[Dict[str, Any]]:
        """What QRZ has and WRL lacks. Doubtful values are left out: WRL is right to be silent."""
        changes: List[Dict[str, Any]] = []

        def add(field: str, old: Any, new: str) -> None:
            changes.append({"field": field, "from": _text(old), "to": new})

        grid, held = _text(qrz.get("GRIDSQUARE")), _text(wrl.get("GRIDSQUARE"))
        longer = len(grid) > len(held) and grid.upper().startswith(held.upper())
        if longer and _GRID.fullmatch(grid.upper()) and len(grid) <= 8 and not grid.upper().startswith("AA00"):
            if grid.upper()[:6] not in defaults:
                confirmed = "" if held else referee.value(row, "GRIDSQUARE")
                if not confirmed or confirmed[:4] == grid.upper()[:4]:
                    add("GRIDSQUARE", held, grid)
        state = _text(qrz.get("STATE")).upper()
        country = _text(row.get("country")).upper()
        if state and not _text(wrl.get("STATE")):
            if country.startswith(STATE_COUNTRIES):
                fits = re.fullmatch(r"[A-Z]{2}", state) and referee.value(row, "STATE") in ("", state)
            else:
                # Many stations put their own country here ("IT", "CZ").
                fits = re.fullmatch(r"[A-Z0-9]{2,3}", state) and not country.startswith(state) and (country, state) != (
                    "GERMANY", "DE")
            if fits:
                add("STATE", "", state)
        iota = _text(qrz.get("IOTA")).upper()
        if with_iota and _IOTA.fullmatch(iota) and not _text(wrl.get("IOTA")):
            foreign = iota_outside_entities(iota, [_text(qrz.get("DXCC"))])
            if not foreign and (_text(row.get("call")).upper(), iota) not in CLEARED_IOTAS:
                add("IOTA", "", iota)
        return changes

    def _items(self) -> List[Dict[str, Any]]:
        workspace = self.online._workspace()
        rows, _ = workspace._cached()
        referee = LotwReferee(self.snapshots.load("LOTW").get("records") or [])
        defaults = DEFAULT_GRIDS | self._suspicious_grids(rows, referee)
        # A copy made by an older version says nothing about the IOTA on WRL.
        with_iota = any("APP_WRL_DXCC" in r for r in self.snapshots.load(TARGET).get("records") or [])
        items = []

        def append(row: Dict[str, Any], group: str, reason: Optional[str], changes: List[Dict[str, Any]]) -> None:
            source = row["source_records"][TARGET]
            items.append({
                "item_id": _hash(
                    TARGET, source["external_id"], [[c["field"], _text(c["from"]), _text(c["to"])] for c in changes]),
                "logical_id": row["logical_id"],
                "external_id": source["external_id"],
                "call": row["call"], "date": row["date"], "time": row["time"],
                "band": row["band"], "mode": row["mode"],
                "group": group, "reason": reason, "changes": changes,
                "identity": {k: source["record"].get(k) for k in IDENTITY},
            })

        for row in rows:
            refs = row.get("refs") or {}
            if "QRZ" not in refs or TARGET not in refs or row.get("duplicate"):
                continue
            changes = [
                {"field": c["field"], "from": c["others"][TARGET], "to": c["qrz"]}
                for c in changes_of(workspace, row)
                if c["field"] in FIELDS and TARGET in c["others"] and _text(c["qrz"])
            ]
            if not (row["source_records"][TARGET] or {}).get("external_id"):
                continue
            missing = self._fill(
                row, row["source_records"]["QRZ"]["record"], row["source_records"][TARGET]["record"],
                referee, defaults, with_iota)
            if missing:
                append(row, "fill", None, missing)
            judged = [(self._judge(row, change, referee, defaults), change) for change in changes]
            # Free text in STATE is not a disagreement worth showing.
            judged = [(verdict, change) for verdict, change in judged if verdict != "state_text"]
            if not judged:
                continue
            verdicts, changes = [v for v, _ in judged], [c for _, c in judged]
            blocked = next((v for v in verdicts if v not in ("confirmed", "unproven")), None)
            group = "review" if blocked else ("unproven" if "unproven" in verdicts else "confirmed")
            append(row, group, blocked, changes)
        items.sort(key=lambda i: (i["date"], i["time"]), reverse=True)
        return items

    def plan(self) -> Dict[str, Any]:
        items = self._items()
        groups = {name: [i for i in items if i["group"] == name] for name in ("confirmed", "fill", "unproven", "review")}
        return {
            "target": TARGET,
            "groups": groups,
            "summary": {name: len(found) for name, found in groups.items()},
            "configured": self.online._configured(TARGET),
            "seconds_per_qso": self.WRITE_INTERVAL,
        }

    # ----- jobs -----------------------------------------------------------

    @classmethod
    def current(cls) -> Optional[Dict[str, Any]]:
        with cls._lock:
            return {k: v for k, v in cls._job.items() if k != "stop"} if cls._job else None

    @classmethod
    def stop(cls) -> Optional[Dict[str, Any]]:
        with cls._lock:
            if cls._job and cls._job["status"] in RUNNING:
                cls._job["stop"] = True
        return cls.current()

    def start(self, item_ids: Sequence[str], confirm: bool = False, background: bool = True) -> Dict[str, Any]:
        wanted = list(dict.fromkeys(item_ids))
        found = {i["item_id"]: i for i in self._items() if i["group"] != "review"}
        missing = [i for i in wanted if i not in found]
        if missing:
            raise ValueError(f"A lista mudou: {len(missing)} QSO(s) não estão mais nela. Confira de novo antes de gravar.")
        # One write per contact, also when it is in two groups.
        entries: Dict[str, Dict[str, Any]] = {}
        for item in (found[i] for i in wanted):
            entry = entries.setdefault(item["external_id"], {
                **{k: item[k] for k in ("external_id", "call", "date", "time", "band", "mode", "identity")},
                "before": {}, "after": {},
            })
            entry["before"].update({c["field"]: c["from"] for c in item["changes"]})
            entry["after"].update({c["field"]: c["to"] for c in item["changes"]})
        # A day has a limited number of writes: a more precise grid is what can wait.
        ordered = sorted(entries.values(), key=lambda e: set(e["after"]) == {"GRIDSQUARE"} and bool(e["before"]["GRIDSQUARE"])
                         and e["after"]["GRIDSQUARE"].upper().startswith(e["before"]["GRIDSQUARE"].upper()))
        return self._launch("align", uuid.uuid4().hex[:16], ordered, confirm, background)

    def start_undo(self, batch: str, confirm: bool = False, background: bool = True) -> Dict[str, Any]:
        journal = self._read(batch)
        if not journal["applied"]:
            raise LookupError("Esse lote não existe ou já foi desfeito")
        entries = [{**e, "before": e["after"], "after": e["before"]} for e in journal["applied"].values()]
        return self._launch("undo", batch, entries, confirm, background)

    def _launch(self, kind: str, batch: str, entries: List[Dict[str, Any]], confirm: bool, background: bool) -> Dict[str, Any]:
        if not entries:
            raise ValueError("Escolha ao menos um QSO")
        if not confirm:
            return {"dry_run": True, "total": len(entries), "seconds": round(len(entries) * self.WRITE_INTERVAL)}
        cls = AlignmentService
        with cls._lock:
            if cls._job and cls._job["status"] in RUNNING:
                raise ValueError("Já há uma gravação em andamento no WRL")
            cls._job = {
                "kind": kind, "batch": batch, "target": TARGET, "status": "queued", "total": len(entries),
                "processed": 0, "updated": 0, "skipped": [], "errors": [], "stopped": None,
                "started_at": datetime.now(UTC).isoformat(), "completed_at": None, "stop": False,
            }
        if background:
            threading.Thread(target=self._run, args=(kind, batch, entries), daemon=True, name="wrl-align").start()
        else:
            self._run(kind, batch, entries)
        return cls.current() or {}

    @classmethod
    def _set(cls, **changes: Any) -> None:
        with cls._lock:
            if cls._job:
                cls._job.update(changes)

    def _run(self, kind: str, batch: str, entries: List[Dict[str, Any]]) -> None:
        cls = AlignmentService
        done: List[Dict[str, Any]] = []
        skipped: List[Dict[str, Any]] = []
        errors: List[Dict[str, Any]] = []
        state: Dict[str, Any] = {"stopped": None, "failures": 0, "processed": 0, "same": []}
        lock = threading.Lock()
        self._set(status="running")

        def one(adapter: Any, entry: Dict[str, Any]) -> None:
            with cls._lock:
                if cls._job and cls._job["stop"]:
                    state["stopped"] = state["stopped"] or "Parado por você."
            if state["stopped"]:
                return
            label = {k: entry.get(k) for k in ("call", "date", "time", "band")}
            reason = error = None
            limited = False
            try:
                reason = self._write(adapter, kind, batch, entry)
            except CloudRateLimitError as exc:
                error, limited = exc, True
            except Exception as exc:
                error = exc
            with lock:
                state["processed"] += 1
                if limited:
                    state["stopped"] = (
                        "O WRL não aceita mais gravações por enquanto (o limite é de 5.000 por dia). "
                        "O que falta continua na lista para depois."
                    )
                    state["processed"] -= 1
                elif error:
                    state["failures"] += 1
                    errors.append({**label, "error": str(error)[:300]})
                    # Nothing has worked yet, or it keeps failing: do not insist.
                    if not done or state["failures"] >= self.MAX_CONSECUTIVE_FAILURES:
                        state["stopped"] = "O WRL recusou a gravação. Nada mais foi enviado."
                else:
                    state["failures"] = 0
                    if reason:
                        skipped.append({**label, "reason": reason})
                        if reason == ALREADY:
                            state["same"].append(entry)
                    else:
                        done.append(entry)
                self._set(
                    processed=state["processed"], updated=len(done), skipped=skipped[-200:], errors=errors[-200:],
                )

        stopped: Optional[str] = None
        try:
            with self.online._sync_lock(TARGET):
                with self.online._adapter(TARGET) as adapter:
                    # The first one goes alone: it shows whether WRL accepts these writes.
                    one(adapter, entries[0])
                    with ThreadPoolExecutor(max_workers=self.WORKERS, thread_name_prefix="wrl-align") as pool:
                        list(pool.map(lambda entry: one(adapter, entry), entries[1:]))
                if done or state["same"]:
                    self._patch_snapshot(done + state["same"])
            stopped = state["stopped"]
        except Exception as exc:
            logger.warning("WRL alignment failed", exc_info=True)
            stopped = str(exc)[:300]
        status = "succeeded" if not errors and not stopped else "completed_with_errors"
        self._set(status=status, stopped=stopped, completed_at=datetime.now(UTC).isoformat())
        verb = "alinhados com o QRZ" if kind == "align" else "devolvidos ao valor anterior"
        QSOManagerActivityStore(root=self.snapshots.root.parent).append(
            "ALIGN" if kind == "align" else "ALIGN_UNDO",
            f"{len(done)} QSO(s) {verb} no {TARGET}",
            {"batch": batch, "updated": len(done), "skipped": len(skipped), "errors": errors[:20], "stopped": stopped},
            status="OK" if status == "succeeded" else "PARTIAL",
        )

    def _write(self, adapter: Any, kind: str, batch: str, entry: Dict[str, Any]) -> Optional[str]:
        """Write one QSO; returns why it was left alone, or None when it was written."""
        live = adapter.fetch_contact(entry["external_id"])
        if any(not _same(k, live.get(k), entry["identity"].get(k)) for k in IDENTITY):
            return "o QSO mudou no WRL"
        already = all(_same(f, live.get(f), v) for f, v in entry["after"].items())
        if not already and any(not _same(f, live.get(f), v) for f, v in entry["before"].items()):
            return "o valor mudou no WRL depois da última atualização"
        self._log(batch, {"event": "intent", "kind": kind, **entry})
        if not already:
            self._send(adapter, entry, live)
            after = adapter.fetch_contact(entry["external_id"])
            wrong = [f for f, v in entry["after"].items() if not _same(f, after.get(f), v)]
            if wrong:
                raise RuntimeError("O WRL aceitou, mas não guardou: " + ", ".join(wrong))
        elif kind == "align":
            return ALREADY
        self._log(batch, {"event": "done", "kind": kind, "external_id": entry["external_id"]})
        return None

    def _wait_turn(self) -> None:
        with self._pace_lock:
            now = time.monotonic()
            turn = max(now, self._next_write)
            self._next_write = turn + self.WRITE_INTERVAL
        if turn > now:
            self.sleep(turn - now)

    def _send(self, adapter: Any, entry: Dict[str, Any], live: Dict[str, Any]) -> None:
        self._wait_turn()
        try:
            adapter.update_qso(entry["external_id"], entry["after"], record=live)
        except CloudRateLimitError as exc:
            if not exc.retry_after or exc.retry_after > self.MAX_RATE_WAIT:
                raise
            # Refused before anything was written, so it is safe to send it once more.
            with self._pace_lock:
                self._next_write = max(self._next_write, time.monotonic() + exc.retry_after + 0.5)
            self._wait_turn()
            adapter.update_qso(entry["external_id"], entry["after"], record=live)

    def _patch_snapshot(self, done: Sequence[Dict[str, Any]]) -> None:
        """Show the verified values without another two-minute download."""
        payload = self.snapshots.load(TARGET)
        values = {e["external_id"]: e["after"] for e in done}
        for record in payload.get("records") or []:
            changes = values.get(_text(record.get("APP_WRL_ID")))
            if changes:
                record.update(changes)
        self.snapshots.save(
            TARGET, payload.get("records") or [], payload.get("metadata") or {},
            downloaded_at=payload.get("downloaded_at"),
        )
        QSOManagerWorkspace.invalidate_cache()

    # ----- journal --------------------------------------------------------

    def _path(self, batch: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{16}", batch):
            raise LookupError("Lote inválido")
        return self.journals / f"wrl-{batch}.jsonl"

    def _log(self, batch: str, event: Dict[str, Any]) -> None:
        self.journals.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": datetime.now(UTC).isoformat(), **event}, ensure_ascii=False, default=str)
        with self._journal_lock, self._path(batch).open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def _read(self, batch: str) -> Dict[str, Any]:
        """Entries still in effect. One without "done" may have been written: keep it."""
        path = self._path(batch)
        entries: Dict[str, Dict[str, Any]] = {}
        undone: Set[str] = set()
        started = None
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            started = started or event.get("at")
            if event.get("kind") == "align" and event.get("event") == "intent":
                entries[event["external_id"]] = {
                    k: event.get(k)
                    for k in ("external_id", "call", "date", "time", "band", "mode", "identity", "before", "after")
                }
            elif event.get("kind") == "undo" and event.get("event") == "done":
                undone.add(event["external_id"])
        return {
            "batch": batch, "created_at": started, "total": len(entries), "undone": len(undone),
            "applied": {k: v for k, v in entries.items() if k not in undone},
        }

    def history(self) -> List[Dict[str, Any]]:
        found = []
        for path in self.journals.glob("wrl-*.jsonl") if self.journals.exists() else ():
            journal = self._read(path.stem[4:])
            applied = journal.pop("applied")
            found.append({**journal, "calls": list(dict.fromkeys(e["call"] for e in applied.values()))[:6]})
        return sorted(found, key=lambda b: b["created_at"] or "", reverse=True)[:50]
