"""Correct one QSO once, in every logbook that takes corrections.

The preview says, logbook by logbook, what would change, what cannot, and what
the write may cost: QRZ takes a correction only by replacing the whole QSO, and
that can drop its star, which no API brings back.

Every write is preceded by a live read and by a line in a journal with the old
record, so it can be undone, also after a crash.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
import unicodedata
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

from ..adapters.cloud_logs import CloudProviderError, CloudRateLimitError
from ..adapters.qrz_cloud import QRZCloudAdapter, QRZDuplicateError
from .alignment_service import RUNNING, STATE_COUNTRIES, LotwReferee, _stamp, _text
from .integrity_service import _hash
from .iota_groups import iota_outside_entities
from .online_service import OnlineService
from .qso_manager_activity import QSOManagerActivityStore
from .qso_manager_workspace import QSOManagerWorkspace
from .review_queue import _GRID

logger = logging.getLogger(__name__)

FIELDS = (
    "GRIDSQUARE", "STATE", "CNTY", "IOTA", "CQZ", "ITUZ", "NAME", "QTH", "RST_SENT", "RST_RCVD", "COMMENT",
)
TEXT_FIELDS = {"NAME", "QTH", "COMMENT"}
RST_FIELDS = {"RST_SENT", "RST_RCVD"}
WRITABLE = {
    "QRZ": set(FIELDS),
    "WRL": {"GRIDSQUARE", "STATE", "IOTA", "NAME", "QTH", "RST_SENT", "RST_RCVD", "COMMENT"},
    "HRDLOG": {"GRIDSQUARE", "STATE", "CNTY", "NAME", "QTH", "RST_SENT", "RST_RCVD", "COMMENT"},
}
IDENTITY = ("CALL", "QSO_DATE", "TIME_ON", "BAND")
LABELS = {
    "GRIDSQUARE": "grid", "STATE": "estado", "CNTY": "condado", "IOTA": "IOTA", "CQZ": "zona CQ", "ITUZ": "zona ITU",
    "NAME": "nome", "QTH": "QTH", "RST_SENT": "RST enviado", "RST_RCVD": "RST recebido", "COMMENT": "comentário",
}
NOT_EDITABLE = {
    "CLUBLOG": "A API do Club Log não corrige estes campos. Ele recebe o valor novo quando o QSO é enviado de novo.",
    "EQSL": "O eQSL não tem API para corrigir um QSO já enviado.",
    "LOTW": "O LoTW não corrige um QSO já enviado. Lá vale o que foi assinado.",
    "HRD": "É uma cópia do arquivo ADIF do Ham Radio Deluxe. Corrija no próprio programa.",
}
# Seen on QRZ: a REPLACE may land on another QSO of the same station this close.
TWIN_WINDOW = timedelta(minutes=30)


def _same(field: str, a: Any, b: Any, strict: bool = True) -> bool:
    """Unlike the comparison of the review queue, an accent or a comma counts here."""
    a, b = _text(a), _text(b)
    if field in RST_FIELDS and all(re.fullmatch(r"[+-]?\d{1,2}", x) for x in (a, b)):
        return int(a) == int(b)
    if field in ("CQZ", "ITUZ") and a.isdigit() and b.isdigit():
        return int(a) == int(b)
    return a == b if strict and field in TEXT_FIELDS else a.upper() == b.upper()


def _same_identity(record: Dict[str, Any], identity: Dict[str, Any]) -> bool:
    return (
        _stamp(record) is not None and _stamp(record) == _stamp(identity)
        and all(_text(record.get(k)).upper() == _text(identity.get(k)).upper() for k in ("CALL", "BAND"))
    )


def _plain(value: str) -> str:
    """ADIF text is ASCII: "São" is sent as "Sao" instead of arriving broken."""
    text = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def _clean(field: str, value: Any, country: str) -> str:
    text = _text(value)
    if any(unicodedata.category(ch) == "Cc" for ch in text) or len(text) > 250:
        raise ValueError(f"{LABELS[field]}: use uma linha só, com até 250 letras.")
    if not text or field in TEXT_FIELDS:
        return text
    text = text.upper()
    if field == "GRIDSQUARE":
        if not _GRID.fullmatch(text) or text.startswith("AA00"):
            raise ValueError("Grid inválido. Use 4, 6 ou 8 caracteres, como GG66 ou GG66pk.")
        return text[:4] + text[4:6].lower() + text[6:]
    if field == "STATE" and country.startswith(STATE_COUNTRIES) and not re.fullmatch(r"[A-Z]{2}", text):
        raise ValueError("Estado inválido. Neste país, use a sigla de duas letras.")
    if field == "CNTY":
        text = _text(value)
        if country.startswith("UNITED STATES") and not re.fullmatch(r"[A-Za-z]{2},\s*\S.*", text):
            raise ValueError("Condado inválido. Nos EUA, use estado e condado, como CT,Hartford.")
        return text
    if field == "IOTA" and not re.fullmatch(r"(?:AF|AN|AS|EU|NA|OC|SA)-\d{3}", text):
        raise ValueError("IOTA inválida. Use o formato SA-024.")
    if field in ("CQZ", "ITUZ"):
        last = 40 if field == "CQZ" else 90
        if not text.isdigit() or not 1 <= int(text) <= last:
            raise ValueError(f"{LABELS[field]}: use um número de 1 a {last}.")
        return str(int(text))
    if field in RST_FIELDS and not re.fullmatch(r"[0-9A-Z+-]{1,6}", text):
        raise ValueError(f"{LABELS[field]} inválido. Use algo como 59, 599 ou -07.")
    return text


def _star(record: Dict[str, Any]) -> Optional[str]:
    """What a REPLACE may take away from this QSO on QRZ."""
    status = _text(record.get("APP_QRZLOG_STATUS")).upper()
    if status == "C":
        if _text(record.get("LOTW_QSL_RCVD")).upper() == "Y":
            return (
                "Este QSO tem a estrela do QRZ e ela pode cair: quando veio do LoTW, a gravação pela API quase sempre "
                "a apaga, e desfazer não a traz de volta. A confirmação do LoTW continua no QSO. Editar no site do QRZ "
                "mantém a estrela."
            )
        return (
            "Só o próprio QRZ confirma este QSO. A gravação pela API pode apagar essa confirmação, e desfazer não a "
            "traz de volta. Editar no site do QRZ mantém a confirmação."
        )
    if status in ("S", "2", "R"):
        return f"A marca “{status}” deste QSO no QRZ vira N com a gravação pela API. Editar no site do QRZ a mantém."
    return None


class QsoEditService:
    # Right after a REPLACE, QRZ shows a confirmed QSO as unconfirmed for a while.
    SETTLE_POLL_SECONDS = 15
    SETTLE_POLLS = 12
    LOCK_SECONDS = 15

    _lock = threading.RLock()
    _job: Optional[Dict[str, Any]] = None

    def __init__(self, online: Optional[OnlineService] = None, sleep: Callable[[float], None] = time.sleep) -> None:
        self.online = online or OnlineService()
        self.snapshots = self.online.snapshots
        self.sleep = sleep
        self.journals: Path = self.snapshots.root / "edits"

    # ----- preview --------------------------------------------------------

    def _load(self, logical_id: str) -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
        workspace = self.online._workspace()
        row = workspace._raw(logical_id)
        return row, row["source_records"], workspace._cached()[0]

    def form(self, logical_id: str) -> Dict[str, Any]:
        """What each logbook holds now, for the fields that can be corrected."""
        row, sources, _rows = self._load(logical_id)
        referee = LotwReferee(self.snapshots.load("LOTW").get("records") or [])
        reference = "QRZ" if "QRZ" in sources else next(iter(sources))
        fields = []
        for field in FIELDS:
            values = {
                p: _text(s["record"].get(field)) for p, s in sources.items()
                if field in WRITABLE.get(p, ()) or _text(s["record"].get(field))
            }
            value = _text(sources[reference]["record"].get(field))
            fields.append({
                "field": field, "value": value, "values": values, "lotw": referee.of_qso(row, field),
                # Only logbooks this screen can write: the others cannot be levelled.
                "differs": any(not _same(field, v, value) for p, v in values.items() if p in WRITABLE),
            })
        return {
            **{k: row[k] for k in ("logical_id", "call", "date", "time", "band", "mode", "country")},
            "reference": reference, "fields": fields,
        }

    def preview(self, logical_id: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        row, sources, rows = self._load(logical_id)
        unknown = sorted(set(changes) - set(FIELDS))
        if unknown or not changes:
            raise ValueError("Campo que não se corrige por aqui: " + ", ".join(unknown) if unknown else "Mude ao menos um campo.")
        country = _text(row.get("country")).upper()
        wanted = {f: _clean(f, changes[f], country) for f in FIELDS if f in changes}
        targets = [
            self._target(provider, row, sources.get(provider), wanted, rows)
            for provider in self.online._workspace().active_providers()
            if provider in sources or provider in WRITABLE and provider in (row.get("missing_in") or [])
        ]
        lotw = self.snapshots.load("LOTW").get("records") or []
        if lotw:
            targets.append(self._empty("LOTW", "unsupported", NOT_EDITABLE["LOTW"]))
        return {
            "logical_id": logical_id, "call": row["call"], "changes": wanted, "targets": targets,
            "notes": self._notes(row, sources, wanted, LotwReferee(lotw)),
            "token": _hash(logical_id, wanted, [
                [t["provider"], t["external_id"], t["risk"], [[c["field"], c["from"], c["to"]] for c in t["changes"]]]
                for t in targets
            ]),
        }

    @staticmethod
    def _empty(provider: str, status: str, reason: str = "") -> Dict[str, Any]:
        return {
            "provider": provider, "status": status, "reason": reason, "external_id": None, "changes": [],
            "left_out": [], "risk": None, "warnings": [], "selected": False,
        }

    def _target(
        self, provider: str, row: Dict[str, Any], source: Optional[Dict[str, Any]], wanted: Dict[str, str],
        rows: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        if provider not in WRITABLE:
            return self._empty(provider, "unsupported", NOT_EDITABLE.get(provider, "Este logbook não aceita correções."))
        if source is None:
            return self._empty(provider, "absent", "O QSO não está neste logbook. Esta tela corrige, não adiciona.")
        record = source["record"]
        target = {**self._empty(provider, "ready"), "external_id": source.get("external_id")}
        for field, value in wanted.items():
            old = _text(record.get(field))
            new, reason = self._fit(provider, field, value)
            if reason:
                if not _same(field, old, value):
                    target["left_out"].append({"field": field, "reason": reason})
            elif not _same(field, old, new):
                target["changes"].append({"field": field, "from": old, "to": new})
        if not target["changes"]:
            target["status"] = "same"
            return target
        blocked = self._blocked(provider, row, target, rows)
        if blocked:
            target.update(status="blocked", reason=blocked)
            return target
        if provider == "QRZ":
            target["risk"] = _star(record)
            if any(not c["to"] for c in target["changes"]):
                target["warnings"].append("O QRZ às vezes volta a preencher um campo vazio com o perfil da estação.")
            if any(not _text(v).isascii() for k, v in record.items() if not k.startswith("APP_")):
                target["warnings"].append(
                    "Há texto com acento neste QSO. A API regrava o QSO inteiro e pode estragar esse texto."
                )
        if provider == "HRDLOG":
            target["warnings"].append("O HRDLog confirma a gravação, mas não deixa ler o QSO de volta para conferir.")
        target["selected"] = not target["risk"] and not (provider == "QRZ" and target["warnings"])
        return target

    @staticmethod
    def _fit(provider: str, field: str, value: str) -> Tuple[str, Optional[str]]:
        """The value as this logbook takes it, or why it does not."""
        if field not in WRITABLE[provider]:
            return value, "este logbook não guarda este campo pela API"
        if provider == "WRL":
            if field == "STATE" and value and not re.fullmatch(r"[A-Z0-9]{1,3}", value):
                return value, "o WRL só guarda a sigla do estado; o nome por extenso fica vazio"
            return value, None
        if provider == "QRZ" and field == "IOTA" and not value:
            return value, "a API do QRZ não deixa a IOTA vazia; apague no site do QRZ"
        value = _plain(value)
        return value, None if value.isascii() else "tem letras que o ADIF não aceita"

    def _blocked(
        self, provider: str, row: Dict[str, Any], target: Dict[str, Any], rows: Sequence[Dict[str, Any]],
    ) -> str:
        if not self.online._configured(provider):
            return "Este logbook não está conectado em Fontes."
        if provider != "HRDLOG" and not target["external_id"]:
            return "O QSO não tem o número de identificação deste logbook. Atualize-o em Fontes."
        when = _stamp({"QSO_DATE": row["date"], "TIME_ON": row["time"]})
        if provider == "WRL":
            return ""
        for other in rows:
            if other is row or provider not in other["refs"] or (other["call"], other["band"]) != (row["call"], row["band"]):
                continue
            stamp = _stamp({"QSO_DATE": other["date"], "TIME_ON": other["time"]})
            if when is None or stamp is None or abs(stamp - when) <= TWIN_WINDOW:
                return (
                    "Há outro QSO com esta estação, na mesma banda, a menos de 30 minutos deste. A API pode gravar no "
                    "QSO errado. Corrija no site."
                )
        return ""

    @staticmethod
    def _notes(
        row: Dict[str, Any], sources: Dict[str, Dict[str, Any]], wanted: Dict[str, str], referee: LotwReferee,
    ) -> List[str]:
        notes = []
        for field in ("GRIDSQUARE", "STATE", "CNTY", "IOTA", "CQZ", "ITUZ"):
            confirmed = referee.of_qso(row, field) if field in wanted else ""
            size = 4 if field == "GRIDSQUARE" else None
            if confirmed and not _same(field, confirmed[:size], wanted[field][:size]):
                notes.append(f"O LoTW confirma outro valor neste QSO: {LABELS[field]} {confirmed}.")
        reference = (sources.get("QRZ") or next(iter(sources.values())))["record"]
        foreign = iota_outside_entities(wanted.get("IOTA", ""), [_text(reference.get("DXCC"))]) if wanted.get("IOTA") else None
        if foreign:
            notes.append(f"A IOTA {wanted['IOTA']} é de outro país.")
        state = wanted.get("STATE", _text(reference.get("STATE")).upper())
        county = wanted.get("CNTY", _text(reference.get("CNTY")))
        prefix = re.match(r"([A-Za-z]{2}),", county)
        if {"STATE", "CNTY"} & set(wanted) and prefix and state and prefix.group(1).upper() != state:
            notes.append(f"O condado {county} é de outro estado, não de {state}.")
        return notes

    # ----- write ----------------------------------------------------------

    @classmethod
    def current(cls) -> Optional[Dict[str, Any]]:
        with cls._lock:
            return json.loads(json.dumps(cls._job)) if cls._job else None

    def apply(
        self, logical_id: str, changes: Dict[str, Any], targets: Sequence[str], token: str,
        confirm: bool = False, background: bool = True,
    ) -> Dict[str, Any]:
        plan = self.preview(logical_id, changes)
        if plan["token"] != token:
            raise ValueError("O QSO mudou depois da prévia. Confira de novo antes de gravar.")
        ready = {t["provider"]: t for t in plan["targets"] if t["status"] == "ready"}
        chosen = list(dict.fromkeys(targets))
        if not chosen or any(p not in ready for p in chosen):
            raise ValueError("Escolha ao menos um logbook que aceite a correção.")
        row, sources, _rows = self._load(logical_id)
        entries = [
            {
                "provider": p, "external_id": ready[p]["external_id"],
                **{k: row[k] for k in ("call", "date", "time", "band", "mode")},
                "identity": {k: sources[p]["record"].get(k) for k in IDENTITY},
                "before": {c["field"]: c["from"] for c in ready[p]["changes"]},
                "after": {c["field"]: c["to"] for c in ready[p]["changes"]},
                "risk_accepted": bool(ready[p]["risk"]),
            }
            for p in ready if p in chosen
        ]
        return self._launch("edit", uuid.uuid4().hex[:16], entries, confirm, background)

    def undo(self, batch: str, confirm: bool = False, background: bool = True) -> Dict[str, Any]:
        journal = self._read(batch)
        if not journal["applied"]:
            raise LookupError("Essa correção não existe ou já foi desfeita")
        entries = [
            {**e, "before": e["after"], "after": e["before"], "risk_accepted": True} for e in journal["applied"].values()
        ]
        return self._launch("undo", batch, entries, confirm, background)

    def _launch(
        self, kind: str, batch: str, entries: List[Dict[str, Any]], confirm: bool, background: bool,
    ) -> Dict[str, Any]:
        if not confirm:
            return {"dry_run": True, "targets": [
                {"provider": e["provider"], "before": e["before"], "after": e["after"]} for e in entries
            ]}
        cls = QsoEditService
        with cls._lock:
            if cls._job and cls._job["status"] in RUNNING:
                raise ValueError("Já há uma correção em andamento. Espere ela terminar.")
            cls._job = {
                "kind": kind, "batch": batch, "status": "running", "call": entries[0]["call"],
                "targets": [
                    {"provider": e["provider"], "state": "waiting", "message": "", "warnings": []} for e in entries
                ],
                "started_at": datetime.now(UTC).isoformat(), "completed_at": None,
            }
        if background:
            threading.Thread(target=self._run, args=(kind, batch, entries), daemon=True, name="qso-edit").start()
        else:
            self._run(kind, batch, entries)
        return cls.current() or {}

    @classmethod
    def _set(cls, provider: str, **changes: Any) -> None:
        with cls._lock:
            for target in cls._job["targets"] if cls._job else ():
                if target["provider"] == provider:
                    target.update(changes)

    @contextmanager
    def _only_writer(self, provider: str) -> Iterator[None]:
        lock = self.online._sync_lock(provider)
        if not lock.acquire(timeout=self.LOCK_SECONDS):
            raise CloudProviderError("Há outra gravação ou atualização deste logbook em andamento. Tente depois dela.")
        try:
            yield
        finally:
            lock.release()

    def _run(self, kind: str, batch: str, entries: List[Dict[str, Any]]) -> None:
        cls = QsoEditService
        starred: Optional[Tuple[Dict[str, Any], str, Dict[str, Any]]] = None
        try:
            for entry in entries:
                provider = entry["provider"]
                self._set(provider, state="writing")
                try:
                    with self._only_writer(provider), self.online._adapter(provider) as adapter:
                        result = self._write(adapter, kind, batch, entry)
                        if result.get("record"):
                            self._patch_snapshot(entry, result["record"])
                except CloudRateLimitError:
                    result = {"state": "error", "message": "O limite de gravações deste logbook acabou por enquanto."}
                except Exception as exc:
                    logger.warning("QSO edit failed on %s", provider, exc_info=True)
                    result = {"state": "error", "message": str(exc)[:400]}
                self._set(provider, **{k: result[k] for k in ("state", "message", "warnings") if k in result})
                if result.get("star_pending"):
                    starred = (entry, result["external_id"], result["live"])
                    self._set(provider, state="settling")
            if starred:
                self._settle(*starred)
        finally:
            with cls._lock:
                states = [t["state"] for t in cls._job["targets"]] if cls._job else []
                good = all(s in ("written", "same") for s in states)
                if cls._job:
                    cls._job.update(
                        status="succeeded" if good else "completed_with_errors",
                        completed_at=datetime.now(UTC).isoformat(),
                    )
                    targets = json.loads(json.dumps(cls._job["targets"]))
            written = [t["provider"] for t in targets if t["state"] == "written"]
            QSOManagerActivityStore(root=self.snapshots.root.parent).append(
                "EDIT" if kind == "edit" else "EDIT_UNDO",
                f"{entries[0]['call']}: " + (
                    ("corrigido em " if kind == "edit" else "correção desfeita em ") + ", ".join(written)
                    if written else "nada foi gravado"
                ),
                {"batch": batch, "targets": targets},
                status="OK" if good else "PARTIAL",
            )

    def _live(self, adapter: Any, entry: Dict[str, Any]) -> Dict[str, Any]:
        provider = entry["provider"]
        if provider == "QRZ":
            return adapter.fetch_exact(entry["external_id"])["record"]
        if provider == "WRL":
            return adapter.fetch_contact(entry["external_id"])
        # HRDLog cannot be read: the local copy is all there is.
        found = [
            r for r in self.snapshots.load(provider).get("records") or [] if _same_identity(r, entry["identity"])
        ]
        if len(found) != 1:
            raise CloudProviderError("O QSO mudou na cópia local do HRDLog.")
        return found[0]

    def _write(self, adapter: Any, kind: str, batch: str, entry: Dict[str, Any]) -> Dict[str, Any]:
        provider, after = entry["provider"], entry["after"]
        live = self._live(adapter, entry)
        if not _same_identity(live, entry["identity"]):
            return {"state": "skipped", "message": "O QSO mudou neste logbook. Atualize-o em Fontes."}
        if all(_same(f, live.get(f), v) for f, v in after.items()):
            if kind == "undo":
                self._log(batch, {"event": "done", "kind": kind, "provider": provider})
            return {"state": "same", "message": "Já estava com este valor.", "record": live}
        if any(not _same(f, live.get(f), v, strict=False) for f, v in entry["before"].items()):
            return {
                "state": "skipped",
                "message": "O valor mudou neste logbook depois da última atualização. Atualize-o em Fontes.",
            }
        if provider == "QRZ" and _star(live) and not entry["risk_accepted"]:
            return {
                "state": "skipped",
                "message": "O QSO ganhou a estrela depois da última atualização. Atualize o QRZ em Fontes e confira de novo.",
            }
        self._log(batch, {
            "event": "intent", "kind": kind, "provider": provider,
            "entry": {k: v for k, v in entry.items() if k != "risk_accepted"}, "record": live,
        })
        external_id, failure = entry["external_id"], None
        try:
            if provider == "QRZ":
                written = adapter.replace_exact_fields(
                    external_id, after, protected_fields=adapter.IDENTITY_FIELDS,
                    expected_fields={f: live.get(f) for f in (*IDENTITY, *after)},
                )
                external_id = written["logid_after"]
            else:
                adapter.update_qso(external_id or "", after, record=live)
        except Exception as exc:
            failure = exc
        if provider == "HRDLOG":
            if failure:
                raise failure
            now = {**live, **after}
        else:
            # An error after sending says nothing about what was stored: look.
            now = self._live(adapter, {**entry, "external_id": external_id})
            wrong = [f for f, v in after.items() if not _same(f, now.get(f), v, strict=False)]
            if wrong:
                if all(_same(f, now.get(f), live.get(f)) for f in after):
                    self._log(batch, {"event": "void", "kind": kind, "provider": provider})
                if isinstance(failure, QRZDuplicateError):
                    raise CloudProviderError(
                        f"O QRZ criou uma cópia (LOGID {failure.copy}) e não mudou o QSO original. "
                        "Apague a cópia no site do QRZ."
                    ) from failure
                if failure and not any(_text(now.get(f)) != _text(live.get(f)) for f in after):
                    raise failure
                return {
                    "state": "error", "record": now,
                    "message": "O logbook aceitou, mas não guardou: " + ", ".join(
                        f"{LABELS[f]} ficou {_text(now.get(f)) or 'vazio'}" for f in wrong),
                }
        self._log(batch, {"event": "done", "kind": kind, "provider": provider, "external_id": external_id})
        result: Dict[str, Any] = {
            "state": "written", "message": "Gravado e conferido." if provider != "HRDLOG" else "Gravado.",
            "warnings": [], "record": now, "live": live, "external_id": external_id,
        }
        if provider == "QRZ":
            moved = sorted(
                k for k in {*live, *now} - set(after)
                if not k.startswith("APP_") and k != "QSO_ID" and _text(live.get(k)) != _text(now.get(k))
            )
            if moved:
                result["warnings"].append("O QRZ mudou também: " + ", ".join(moved) + ".")
            result["star_pending"] = QRZCloudAdapter.confirmation_lost(live, now)
            mark = _text(live.get("APP_QRZLOG_STATUS")).upper()
            if mark in ("S", "2", "R") and _text(now.get("APP_QRZLOG_STATUS")).upper() != mark:
                result["warnings"].append(f"A marca “{mark}” do QRZ foi perdida.")
        return result

    def _settle(self, entry: Dict[str, Any], logid: str, live: Dict[str, Any]) -> None:
        """QRZ checks a replaced QSO again by itself; wait to see if the star returns."""
        now = None
        with self.online._adapter("QRZ") as adapter:
            for _ in range(self.SETTLE_POLLS):
                self.sleep(self.SETTLE_POLL_SECONDS)
                try:
                    now = adapter.fetch_exact(logid)["record"]
                except CloudProviderError:
                    continue
                if not QRZCloudAdapter.confirmation_lost(live, now):
                    break
        lost = now is None or QRZCloudAdapter.confirmation_lost(live, now)
        if now:
            try:
                with self._only_writer("QRZ"):
                    self._patch_snapshot({**entry, "external_id": logid}, now)
            except CloudProviderError:
                pass  # A download is running: it brings the new status by itself.
        with QsoEditService._lock:
            target = next(t for t in QsoEditService._job["targets"] if t["provider"] == "QRZ")
            target["state"] = "written"
            target["warnings"] = [*target["warnings"], *(["A estrela do QRZ não voltou em 3 minutos."] if lost else [])]
            if not lost:
                target["message"] = "Gravado e conferido. A estrela continua."

    def _patch_snapshot(self, entry: Dict[str, Any], record: Dict[str, Any]) -> None:
        """Show the verified QSO without downloading the whole log again."""
        provider = entry["provider"]
        payload = self.snapshots.load(provider)
        records = payload.get("records") or []
        ids = {entry["external_id"], self.online.hub._external_id(provider, record)} - {None}
        for index, old in enumerate(records):
            if self.online.hub._external_id(provider, old) in ids if ids else _same_identity(old, entry["identity"]):
                records[index] = {**record}
                break
        else:
            return
        stamp = payload.get("downloaded_at")
        if stamp:
            # Same download, but whatever was built from the old copy (the Master) is out of date.
            stamp = (datetime.fromisoformat(stamp) + timedelta(microseconds=1)).isoformat()
        self.snapshots.save(provider, records, payload.get("metadata") or {}, downloaded_at=stamp)
        QSOManagerWorkspace.invalidate_cache()

    # ----- journal --------------------------------------------------------

    def _path(self, batch: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{16}", batch):
            raise LookupError("Correção inválida")
        return self.journals / f"edit-{batch}.jsonl"

    def _log(self, batch: str, event: Dict[str, Any]) -> None:
        self.journals.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": datetime.now(UTC).isoformat(), **event}, ensure_ascii=False, default=str)
        with self._path(batch).open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def _read(self, batch: str) -> Dict[str, Any]:
        """Writes still in effect. One without "done" may have been stored: keep it."""
        path = self._path(batch)
        entries: Dict[str, Dict[str, Any]] = {}
        applied: Dict[str, Dict[str, Any]] = {}
        started = None
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            started = started or event.get("at")
            provider, step = event.get("provider"), (event.get("kind"), event.get("event"))
            if step == ("edit", "intent"):
                entries[provider] = applied[provider] = dict(event["entry"])
            elif step in (("edit", "void"), ("undo", "done")):
                applied.pop(provider, None)
                if step[0] == "edit":
                    entries.pop(provider, None)
            elif step == ("edit", "done") and provider in applied and event.get("external_id"):
                # QRZ may give the replaced QSO a new number.
                applied[provider]["external_id"] = event["external_id"]
        return {"batch": batch, "created_at": started, "entries": entries, "applied": applied}

    def history(self) -> List[Dict[str, Any]]:
        paths = sorted(
            self.journals.glob("edit-*.jsonl") if self.journals.exists() else (),
            key=lambda p: p.stat().st_mtime, reverse=True,
        )[:50]
        found = []
        for path in paths:
            journal = self._read(path.stem[5:])
            if not journal["entries"]:
                continue
            first = next(iter(journal["entries"].values()))
            found.append({
                "batch": journal["batch"], "created_at": journal["created_at"],
                **{k: first.get(k) for k in ("call", "date", "time", "band", "mode")},
                "undone": not journal["applied"],
                "targets": [
                    {"provider": p, "before": e["before"], "after": e["after"], "undone": p not in journal["applied"]}
                    for p, e in journal["entries"].items()
                ],
                # The undo writes through the same API, with the same cost.
                "touches_qrz": "QRZ" in journal["applied"],
            })
        return sorted(found, key=lambda b: b["created_at"] or "", reverse=True)
