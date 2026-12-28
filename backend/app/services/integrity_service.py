"""QRZ-led logbook integrity, decisions, QSL opportunities and safe monitoring.

The engine reads local snapshots only; it never mutates a remote logbook.
All writes go through the existing, previewed bulk action coordinator.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from collections import defaultdict
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Any, Dict, Optional

from ..core.log_privacy import redact
from ..core.runtime import user_data_root
from .qso_manager_workspace import QSOManagerWorkspace

PROVIDERS = ("WRL", "CLUBLOG", "EQSL", "HRDLOG")
ASSISTED_WRITABLE = {"WRL", "CLUBLOG", "EQSL", "HRDLOG"}
FULL_COVERAGE = {"API_FULL_SYNC", "FULL_EXPORT"}
COMPARE_FIELDS = ("RST_SENT", "RST_RCVD", "GRIDSQUARE", "STATE", "CNTY", "COUNTRY", "NAME", "QTH", "COMMENT")
DECISIONS = {"KEEP_SEPARATE", "CONFIRMED_DUPLICATE", "ACCEPT_EXCEPTION", "NEEDS_REVIEW", "RESOLVED"}
_LOCK = threading.RLock()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash(*items: Any) -> str:
    payload = json.dumps(items, ensure_ascii=False, default=str, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def _fingerprint(row: dict) -> str:
    # Independent of snapshot array indexes; durable across reimports.
    raw = row.get("canonical_record") or {}
    qrz_id = ((row.get("source_records") or {}).get("QRZ") or {}).get("external_id")
    return _hash(row.get("call"), row.get("date"),
                 str(row.get("time") or "").replace(":", "")[:6],
                 row.get("band"), row.get("mode"), raw.get("STATION_CALLSIGN"), qrz_id)


def _normalize(value: Any) -> str:
    return "" if value is None else str(value).strip().upper()


def _failure_type(error: str) -> str:
    lower = str(error).lower()
    if "429" in lower or "rate limit" in lower or "too many" in lower:
        return "RATE_LIMIT"
    if any(x in lower for x in ("401", "403", "unauthorized", "credential", "login", "password", "authentication")):
        return "AUTH"
    if any(x in lower for x in ("unsupported", "not support", "404", "method not allowed")):
        return "UNSUPPORTED"
    if any(x in lower for x in ("409", "duplicate", "already exists", "conflict")):
        return "CONFLICT"
    if any(x in lower for x in ("timeout", "503", "502", "504", "connection", "network")):
        return "TRANSIENT"
    return "OTHER"


class IntegrityStore:
    """Durable local decision log and provider error ledger (SQLite/WAL)."""

    def __init__(self, root: Optional[Path] = None):
        folder = Path(root or user_data_root()) / "integrity"
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "integrity.db"
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS decisions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_key TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_decisions_case ON decisions(case_key,provider,id);
                CREATE TABLE IF NOT EXISTS provider_errors(
                    provider TEXT PRIMARY KEY, classification TEXT NOT NULL,
                    message TEXT NOT NULL, failures INTEGER NOT NULL,
                    active INTEGER NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scans(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    signature TEXT NOT NULL, summary TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS corrections(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL, logical_id TEXT NOT NULL, provider TEXT NOT NULL,
                    action TEXT NOT NULL, status TEXT NOT NULL,
                    detail TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_corrections_job ON corrections(job_id);
                CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS bulk_jobs(
                    job_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
            """)

    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=20)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def save_bulk_job(self, job: Dict[str, Any]) -> None:
        job_id = str(job.get("job_id") or "")
        if not job_id:
            return
        payload = json.dumps(job, ensure_ascii=False, default=str)
        with _LOCK, self._connect() as db:
            db.execute(
                """INSERT INTO bulk_jobs(job_id, status, payload, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(job_id) DO UPDATE SET
                       status=excluded.status,
                       payload=excluded.payload,
                       updated_at=excluded.updated_at""",
                (job_id, str(job.get("status") or ""), payload, _now()),
            )

    def get_bulk_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with _LOCK, self._connect() as db:
            row = db.execute(
                "SELECT payload FROM bulk_jobs WHERE job_id = ?", (str(job_id),)
            ).fetchone()
        if not row:
            return None
        try:
            data = json.loads(row["payload"])
            return data if isinstance(data, dict) else None
        except (TypeError, ValueError):
            return None

    def decisions(self) -> Dict[tuple, dict]:
        with _LOCK, self._connect() as db:
            rows = db.execute(
                "SELECT * FROM decisions ORDER BY id ASC"
            ).fetchall()
        return {(r["case_key"], r["provider"]): dict(r) for r in rows}

    def decide(self, case_key: str, provider: str, decision: str, reason: str, evidence: Optional[dict] = None) -> dict:
        provider, decision = provider.upper(), decision.upper()
        if decision not in DECISIONS:
            raise ValueError("Decisão inválida")
        if len(reason.strip()) < 5:
            raise ValueError("Informe uma justificativa com ao menos 5 caracteres")
        if not 8 <= len(case_key) <= 128 or provider not in (*PROVIDERS, "QRZ", "LOTW", "EQSL_INBOX", "HRD"):
            raise ValueError("Caso ou provedor inválido")
        with _LOCK, self._connect() as db:
            cur = db.execute(
                "INSERT INTO decisions(case_key,provider,decision,reason,evidence,created_at) VALUES(?,?,?,?,?,?)",
                (case_key, provider, decision, reason.strip()[:4000],
                 json.dumps(evidence or {}, ensure_ascii=False, default=str)[:10000], _now()),
            )
            db.commit()
        return {"id": cur.lastrowid, "case_key": case_key, "provider": provider, "decision": decision}

    def history(self, limit: int = 100) -> list[dict]:
        with _LOCK, self._connect() as db:
            # A group decision writes one row per QSO; show it once, with its size.
            rows = db.execute(
                """SELECT *, MAX(id) AS id, COUNT(*) AS qsos FROM decisions
                   GROUP BY CASE WHEN json_valid(evidence) THEN COALESCE(
                       'k' || json_extract(evidence, '$.batch'),
                       'u' || json_extract(evidence, '$.undo'), id) ELSE id END
                   ORDER BY MAX(id) DESC LIMIT ?""",
                (min(max(1, limit), 1000),),
            ).fetchall()
        return [dict(row) for row in rows]

    def errors_revision(self) -> str:
        with self._connect() as db:
            return str(db.execute("SELECT COALESCE(MAX(updated_at),'') FROM provider_errors").fetchone()[0])

    def revision(self) -> int:
        with self._connect() as db:
            return int(db.execute("SELECT COALESCE(MAX(id),0) FROM decisions").fetchone()[0])

    def provider_result(self, provider: str, error: Optional[str]) -> None:
        provider = provider.upper()
        if provider not in (*PROVIDERS, "QRZ", "LOTW", "EQSL_INBOX"):
            return
        with _LOCK, self._connect() as db:
            if error:
                previous = db.execute(
                    "SELECT failures FROM provider_errors WHERE provider=?", (provider,)
                ).fetchone()
                db.execute(
                    "INSERT INTO provider_errors VALUES (?,?,?,?,?,?) "
                    "ON CONFLICT(provider) DO UPDATE SET classification=excluded.classification,"
                    "message=excluded.message,failures=excluded.failures,active=1,updated_at=excluded.updated_at",
                    (provider, _failure_type(error), redact(str(error))[:2000],
                     (int(previous[0]) if previous else 0) + 1, 1, _now()),
                )
            else:
                db.execute("UPDATE provider_errors SET active=0,updated_at=? WHERE provider=?", (_now(), provider))
            db.commit()

    def errors(self) -> Dict[str, dict]:
        with self._connect() as db:
            return {r["provider"]: dict(r) for r in db.execute("SELECT * FROM provider_errors")}

    def scan(self, signature: str, summary: dict) -> None:
        with _LOCK, self._connect() as db:
            previous = db.execute("SELECT signature FROM scans ORDER BY id DESC LIMIT 1").fetchone()
            if previous and previous[0] == signature:
                return
            db.execute("INSERT INTO scans(signature,summary,created_at) VALUES(?,?,?)",
                       (signature, json.dumps(summary, ensure_ascii=False), _now()))
            db.execute("DELETE FROM scans WHERE id NOT IN (SELECT id FROM scans ORDER BY id DESC LIMIT 100)")
            db.commit()

    def scans(self, limit: int = 15) -> list[dict]:
        with self._connect() as db:
            return [
                {"created_at": r["created_at"], "summary": json.loads(r["summary"]), "signature": r["signature"]}
                for r in db.execute("SELECT * FROM scans ORDER BY id DESC LIMIT ?", (min(limit, 100),))
            ]


    def record_corrections(self, events: list[dict]) -> None:
        if not events:
            return
        values = []
        for event in events:
            safe_detail = {str(k): str(v)[:600] for k, v in (event.get("detail") or {}).items()}
            values.append((
                str(event["job_id"]), str(event["logical_id"]),
                str(event["provider"]).upper(), str(event["action"]).upper(),
                str(event["status"]).upper(),
                json.dumps(safe_detail, ensure_ascii=False), _now(),
            ))
        with _LOCK, self._connect() as db:
            db.executemany(
                "INSERT INTO corrections(job_id,logical_id,provider,action,status,detail,created_at) VALUES(?,?,?,?,?,?,?)",
                values,
            )
            db.commit()

    def record_correction(self, job_id: str, logical_id: str, provider: str,
                          action: str, status: str, detail: Optional[dict] = None) -> None:
        self.record_corrections([{
            "job_id": job_id, "logical_id": logical_id, "provider": provider,
            "action": action, "status": status, "detail": detail or {},
        }])

    def corrections(self, limit: int = 100) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM corrections ORDER BY id DESC LIMIT ?",
                              (min(max(1, limit), 1000),)).fetchall()
        return [dict(r) for r in rows]

    def setting(self, key: str, default: Any = None) -> Any:
        with self._connect() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set_setting(self, key: str, value: Any) -> None:
        with _LOCK, self._connect() as db:
            db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                       (key, json.dumps(value)))
            db.commit()


class IntegrityService:
    """Explainable per-provider comparisons. No remote writes."""

    _cache_guard = threading.RLock()
    _analysis_cache: Dict[str, tuple[str, dict]] = {}

    def __init__(self, workspace: Optional[QSOManagerWorkspace] = None, store: Optional[IntegrityStore] = None):
        self.workspace = workspace or QSOManagerWorkspace()
        self.store = store or IntegrityStore()

    def signature(self) -> str:
        # File signatures change after a snapshot update, even for identical counts.
        parts = []
        for provider in ("QRZ", *PROVIDERS, "HRD", "LOTW", "EQSL_INBOX"):
            path = self.workspace.hub.snapshots._path(provider)
            try:
                stat = path.stat()
                parts.append((provider, stat.st_mtime_ns, stat.st_size))
            except FileNotFoundError:
                parts.append((provider, None, None))
        parts.append(("SOURCE_SCOPES", *self.workspace.scopes.signature()))
        return _hash(parts)

    def _case(self, kind: str, provider: str, row: dict, *, reason: str, confidence: str = "REVIEW",
              field: str = "", before: Any = None, after: Any = None, actionable: bool = False,
              severity: str = "REVIEW") -> dict:
        identity = _fingerprint(row)
        key = _hash(kind, provider, identity, field, row.get("source_records", {}).get(provider, {}).get("external_id"))
        return {
            "case_key": key, "kind": kind, "provider": provider,
            "logical_id": row.get("logical_id"), "fingerprint": identity,
            "call": row.get("call"), "date": row.get("date"), "time": row.get("time"),
            "band": row.get("band"), "mode": row.get("mode"), "country": row.get("country"),
            "dxcc": (row.get("canonical_record") or {}).get("DXCC"),
            "reason": reason, "confidence": confidence, "field": field,
            "reference_value": before, "provider_value": after,
            "actionable": bool(actionable),
            "severity": severity,
        }

    def _analyze(self) -> dict:
        rows, workspace_options = self.workspace._cached()
        source_counts = workspace_options.get("source_counts", {})
        summaries = {p: self.workspace.hub.snapshots.summary(p) for p in ("QRZ", *PROVIDERS)}
        active_providers = set(self.workspace.active_providers())
        full = {p for p in PROVIDERS if p in active_providers and
                summaries[p].get("downloaded_at") is not None and
                (summaries[p].get("metadata") or {}).get("coverage") in FULL_COVERAGE}
        caps = {p: self.workspace._capabilities(p) for p in PROVIDERS}
        normalized_by_provider = {}
        near_by_provider = {}
        for p in full:
            records = self.workspace.hub.snapshots.load(p).get("records") or []
            norm = self.workspace.comparator._normalize(records, p)
            matched_indexes = {
                row["refs"][p] for row in rows
                if "QRZ" in row["refs"] and p in row["refs"]
            } if p == "EQSL" else set()
            normalized_by_provider[p] = self.workspace.comparator._regular_logbook_rows(norm, matched_indexes)
            # Keep every raw candidate for the nearby-publication guard even
            # if an isolated SWL row is excluded from normal log metrics.
            by_key = defaultdict(list)
            for q in norm:
                by_key[(q.call, q.date, q.band)].append(q)
            near_by_provider[p] = by_key
        reference_present = summaries["QRZ"].get("downloaded_at") is not None
        fresh_cutoff = datetime.now(UTC) - timedelta(hours=48)
        def is_stale(timestamp):
            if not timestamp:
                return True
            try:
                stamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                return stamp.tzinfo is None or stamp < fresh_cutoff
            except ValueError:
                return True
        errors = self.store.errors()
        decisions = self.store.decisions()
        counters = {p: {"records": summaries[p].get("records") or 0,
                        "matched": 0, "missing": 0, "extra": 0,
                        "different": 0, "duplicates": 0, "blocked": 0,
                        "loaded": p in full, "coverage": (summaries[p].get("metadata") or {}).get("coverage"),
                        "scope": "ACTIVE" if p in active_providers else "OUT_OF_SCOPE",
                        "stale": p in active_providers and (is_stale(summaries[p].get("downloaded_at")) or is_stale(summaries["QRZ"].get("downloaded_at"))),
                        "last_update": summaries[p].get("downloaded_at")} for p in PROVIDERS}
        # Preserve the raw records API for compatibility; the comparable
        # count and exclusions come from the same workspace as the Log.
        for p, metrics in counters.items():
            counts = source_counts.get(p)
            metrics["raw_records"] = metrics["records"]
            metrics["comparable_records"] = counts["comparable_records"] if counts else None
            metrics["excluded_swl"] = counts["excluded_swl"] if counts else None
            metrics["unclassified_records"] = counts["unclassified_records"] if counts else None
            metrics["comparison_ready"] = bool(p in full and counts and counts["matched"] is not None)
            metrics["presence_rate"] = counts["presence_rate"] if metrics["comparison_ready"] else None
        cases = []
        for row in rows:
            refs = row["refs"]
            has_qrz = "QRZ" in refs
            if has_qrz:
                qrz = row["source_records"]["QRZ"]["record"]
                for provider in PROVIDERS:
                    if provider not in full:
                        continue
                    if provider not in refs:
                        counters[provider]["missing"] += 1
                        can_add = provider in ASSISTED_WRITABLE and bool(caps[provider].get("add")) and not counters[provider]["stale"]
                        can_add = can_add and not row["duplicate"] and not errors.get(provider, {}).get("active")
                        nearby = False
                        try:
                            stamp = str(row.get("time") or "").replace(":", "").zfill(6)
                            seconds = int(stamp[:2])*3600 + int(stamp[2:4])*60 + int(stamp[4:6])
                            for possible in near_by_provider[provider].get((row["call"], row["date"], row["band"]), []):
                                if (possible.seconds is not None and abs(possible.seconds-seconds) <= 300
                                        and (possible.operating_mode or "") == (row["mode"] or "")):
                                    nearby = True
                                    break
                        except (ValueError, TypeError):
                            nearby = True
                        can_add = can_add and not nearby
                        if row["duplicate"]:
                            reason = "QSO associado a possível duplicidade; revisar os membros antes de incluir"
                        elif nearby:
                            reason = "Contato semelhante em até 5 minutos no provedor; conferir horário antes de incluir"
                        else:
                            reason = "QSO do QRZ ausente neste snapshot completo"
                        case = self._case("MISSING", provider, row, reason=reason,
                                          confidence="HIGH" if can_add else "REVIEW", actionable=can_add,
                                          severity="HIGH" if can_add else "REVIEW")
                        cases.append(case)
                    else:
                        counters[provider]["matched"] += 1
                        target = row["source_records"][provider]["record"]
                        differences = []
                        for field in COMPARE_FIELDS:
                            qv = self.workspace._comparison_value(field, qrz.get(field))
                            pv = self.workspace._comparison_value(field, target.get(field))
                            if qv and pv and qv != pv:
                                if field == "GRIDSQUARE" and (
                                    min(len(qv), len(pv)) >= 4 and
                                    len(qv) % 2 == 0 and len(pv) % 2 == 0 and
                                    (qv.startswith(pv) or pv.startswith(qv))
                                ):
                                    continue  # GF05 and GF05TG are the same base locator.
                                if field.startswith("RST_"):
                                    # Show the reports as each logbook wrote them.
                                    qv = self.workspace._upper(qrz.get(field))
                                    pv = self.workspace._upper(target.get(field))
                                differences.append((field, qv, pv))
                        if differences:
                            counters[provider]["different"] += 1
                            for field, original, current in differences:
                                cases.append(self._case(
                                    "DIFFERENCE", provider, row, reason="Divergência verificada entre QRZ e a fonte",
                                    field=field, before=original, after=current,
                                    severity=self.workspace._difference_severity(row.get("mode") or "", [field])))
            else:
                for provider in refs:
                    if provider in full:
                        counters[provider]["extra"] += 1
                        cases.append(self._case(
                            "EXTRA", provider, row,
                            reason="Registro presente no provedor sem pareamento seguro no QRZ; conferir antes de alterar"))
        # Identify duplicate pairs within each provider. Different bands, modes and
        # distinct nearby QSOs are not merged by the established comparator.
        for provider in full:
            groups = self.workspace.comparator._probable_duplicates(normalized_by_provider[provider])
            for group in groups:
                members = group.get("records") or []
                if len(members) < 2:
                    continue
                counters[provider]["duplicates"] += len(members) - 1
                first = members[0]
                raw = first.raw
                other_ids = [
                    str(self.workspace.hub._external_id(provider, q.raw) or q.index)
                    for q in members
                ]
                sample = {
                    "call": first.call, "date": first.date, "time": first.time,
                    "band": first.band, "mode": first.operating_mode,
                    "country": raw.get("COUNTRY"), "canonical_record": raw,
                    "logical_id": None, "source_records": {provider: {"external_id": "|".join(other_ids)}},
                }
                case = self._case(
                    "DUPLICATE", provider, sample,
                    reason="Possível repetição: mesmo indicativo, banda, modo e instante (até 2 s),"
                           " com frequência/RST/grid compatíveis. Revisão manual obrigatória.")
                case["member_ids"] = other_ids
                case["confidence"] = "REVIEW"
                cases.append(case)

        by_kind = defaultdict(int)
        kept = self._kept_in_queue(rows)
        for case in cases:
            choice = decisions.get((case["case_key"], case["provider"])) or kept.get(case["logical_id"])
            if choice:
                case["decision"] = choice["decision"]
                case["decision_reason"] = choice["reason"]
                if choice["decision"] in ("ACCEPT_EXCEPTION", "KEEP_SEPARATE", "RESOLVED"):
                    case["actionable"] = False
                    counters[case["provider"]]["blocked"] += 1
            by_kind[case["kind"]] += 1

        open_by_provider = defaultdict(int)
        accepted_by_provider = defaultdict(int)
        for case in cases:
            if case.get("decision") in ("KEEP_SEPARATE", "ACCEPT_EXCEPTION", "RESOLVED"):
                accepted_by_provider[case["provider"]] += 1
            else:
                open_by_provider[case["provider"]] += 1
        for provider, metrics in counters.items():
            metrics["open_cases"] = open_by_provider[provider]
            metrics["accepted_cases"] = accepted_by_provider[provider]
            err = errors.get(provider, {})
            metrics["exception"] = err if err.get("active") else None
            if metrics["scope"] == "OUT_OF_SCOPE":
                metrics["state"] = "OUT_OF_SCOPE"
            elif not reference_present:
                metrics["state"] = "REFERENCE_MISSING"
            elif not metrics["loaded"]:
                metrics["state"] = "NO_COMPLETE_SNAPSHOT"
            elif metrics["stale"]:
                metrics["state"] = "STALE_SNAPSHOT"
            elif err.get("active"):
                metrics["state"] = "PROVIDER_ERROR"
            elif all(metrics[x] == 0 for x in ("missing", "extra", "different", "duplicates")):
                metrics["state"] = "ALIGNED_WITH_QRZ"
            elif metrics["open_cases"] == 0 and metrics["accepted_cases"] > 0:
                metrics["state"] = "RECONCILED_WITH_EXCEPTIONS"
            else:
                metrics["state"] = "DIVERGENT"

        severity_counts = defaultdict(int)
        for case in cases:
            severity_counts[case.get("severity") or "REVIEW"] += 1
        summary = {"reference": "QRZ",
                   "reference_records": source_counts.get("QRZ", {}).get("comparable_records", 0),
                   "reference_raw_records": summaries["QRZ"].get("records") or 0,
                   "cases": len(cases), "by_kind": dict(by_kind),
                   "by_severity": dict(severity_counts),
                   "review_cases": severity_counts["HIGH"] + severity_counts["REVIEW"],
                   "informational_cases": severity_counts["INFO"],
                   "providers": counters,
                   "note": "Ausências/excedentes baseados em snapshots completos, não em contagens líquidas. Candidatos ambíguos exigem revisão."}
        return {"signature": self.signature(), "summary": summary, "cases": cases}

    def _kept_in_queue(self, rows: list[dict]) -> Dict[str, dict]:
        """QSOs the user took out of the review queue, so both screens agree."""
        # Imported here because the queue is built on this module.
        from .review_queue import ReviewDecisions, changes_of, signature_of

        decisions = ReviewDecisions(self.store)
        if not decisions.latest():
            return {}
        configured = {
            p for p in self.workspace.active_providers()
            if self.workspace.hub.snapshots.summary(p).get("downloaded_at") is not None
        }
        return {
            row["logical_id"]: {"decision": "ACCEPT_EXCEPTION", "reason": "Retirado da fila da Conciliação"}
            for row in rows
            if decisions.is_kept(row, signature_of(
                row, [p for p in row.get("missing_in", []) if p in configured], changes_of(self.workspace, row),
            ))
        }

    def _cached_analysis(self) -> dict:
        signature = self.signature()
        key = str(self.store.path.resolve())
        with self._cache_guard:
            cached = self._analysis_cache.get(key)
            if cached is not None and cached[0] == (signature, self.store.revision(), self.store.errors_revision()):
                return cached[1]
            analysis = self._analyze()
            self.store.scan(signature, analysis["summary"])
            self._analysis_cache[key] = ((signature, self.store.revision(), self.store.errors_revision()), analysis)
            return analysis

    def report(self, page: int = 1, page_size: int = 50, provider: str = "",
               kind: str = "", q: str = "") -> dict:
        analysis = self._cached_analysis()
        provider, kind, q = provider.upper(), kind.upper(), q.upper().strip()
        cases = [x for x in analysis["cases"]
                 if (not provider or x["provider"] == provider)
                 and (not kind or x["kind"] == kind)
                 and (not q or q in str(x.get("call") or "").upper())]
        offset = (max(1, page) - 1) * max(1, page_size)
        return {"signature": analysis["signature"], "summary": analysis["summary"],
                "total": len(cases), "page": page, "page_size": page_size,
                "items": cases[offset:offset+page_size]}

    def reconcile_plan(self, provider: str, limit: int = 100) -> dict:
        provider = provider.upper()
        if provider not in PROVIDERS:
            raise ValueError("Provedor inválido")
        report = self._cached_analysis()
        state = report["summary"]["providers"][provider]
        missing_cases = [
            x for x in report["cases"] if x["provider"] == provider and x["kind"] == "MISSING"
        ]
        candidates = [x for x in missing_cases if x["actionable"]]
        blocked_reasons = defaultdict(int)
        for case in missing_cases:
            if case["actionable"]:
                continue
            if case.get("decision") in ("ACCEPT_EXCEPTION", "KEEP_SEPARATE", "RESOLVED"):
                blocked_reasons["DECISION_RECORDED"] += 1
            elif provider not in ASSISTED_WRITABLE or not self.workspace._capabilities(provider).get("add"):
                blocked_reasons["WRITE_NOT_SUPPORTED"] += 1
            elif state.get("stale"):
                blocked_reasons["STALE_SNAPSHOT"] += 1
            elif state.get("exception"):
                blocked_reasons["PROVIDER_ERROR"] += 1
            elif "5 minutos" in str(case.get("reason") or ""):
                blocked_reasons["NEARBY_MATCH"] += 1
            elif "duplicidade" in str(case.get("reason") or "").lower():
                blocked_reasons["DUPLICATE_RISK"] += 1
            else:
                blocked_reasons["NOT_ACTIONABLE"] += 1
        # No silent delete/overwrite. All proposals are QRZ -> provider inserts.
        selected = candidates[:min(max(limit, 1), 1000)]
        ids = list(dict.fromkeys(c["logical_id"] for c in selected))
        return {
            "source": "QRZ", "target": provider, "action": "PUBLISH",
            "signature": report["signature"], "coverage": state["coverage"],
            "missing_total": len(missing_cases),
            "total_candidates": len(candidates), "selected": len(ids),
            "logical_ids": ids, "sample": selected,
            "blocked": len(missing_cases) - len(candidates),
            "blocked_reasons": dict(blocked_reasons),
            "ready": bool(provider in ASSISTED_WRITABLE and state["loaded"] and not state["stale"] and self.workspace._capabilities(provider).get("add")),
            "policy": "Prévia obrigatória; somente inclusões de alta confiança, sem exclusões ou mudanças automáticas",
        }

    def qsl_opportunities(self, limit: int = 100) -> dict:
        snapshots = self.workspace.hub.snapshots
        qr = snapshots.load("QRZ").get("records") or []
        if not qr:
            return {"ready": False, "summary": {}, "items": []}
        comparator = self.workspace.comparator
        normalized = comparator._normalize(qr, "QRZ")
        matched_by = defaultdict(set)
        for provider in ("LOTW", "EQSL_INBOX"):
            evidence = snapshots.load(provider).get("records") or []
            if not evidence:
                continue
            external = comparator._normalize(evidence, provider)
            matches, _, _, _ = comparator._match(normalized, external)
            for ref, candidate, _ in matches:
                record = candidate.raw
                checked = ("LOTW_QSL_RCVD", "QSL_RCVD") if provider == "LOTW" else (
                    "EQSL_QSL_RCVD", "APP_EQSL_CONFIRMED", "QSL_RCVD")
                if any(_normalize(record.get(key)) in ("Y", "V", "YES", "CONFIRMED")
                       for key in checked):
                    matched_by[ref.index].add(provider)
        confirmed_entities = set()
        confirmed_combos = set()
        rows = []
        for q in normalized:
            record = qr[q.index]
            dxcc = str(record.get("DXCC") or "").strip()
            is_confirmed = any(_normalize(record.get(key)) in ("Y", "V", "YES")
                               for key in ("QSL_RCVD", "LOTW_QSL_RCVD", "EQSL_QSL_RCVD"))
            is_confirmed = is_confirmed or bool(matched_by.get(q.index))
            if is_confirmed and dxcc.isdigit() and int(dxcc) > 0:
                confirmed_entities.add(dxcc)
                confirmed_combos.add((dxcc, q.band, q.operating_mode))
            rows.append((q, record, dxcc, is_confirmed))
        candidates = []
        for q, record, dxcc, confirmed in rows:
            if confirmed or not dxcc.isdigit() or int(dxcc) <= 0:
                continue
            new_dxcc = dxcc not in confirmed_entities
            new_combo = (dxcc, q.band, q.operating_mode) not in confirmed_combos
            priority = (100 if new_dxcc else 0) + (30 if new_combo else 0)
            if not priority:
                continue
            candidates.append({
                "call": q.call, "date": q.date, "time": q.time,
                "band": q.band, "mode": q.operating_mode, "dxcc": dxcc,
                "country": record.get("COUNTRY"), "priority": priority,
                "new_dxcc": new_dxcc, "new_band_mode": new_combo,
                "confirmation": "PENDING",
                "reason": "DXCC ainda não confirmado" if new_dxcc else "Combinação DXCC/banda/modo ainda não confirmada",
            })
        candidates.sort(key=lambda x: (-x["priority"], x["dxcc"], x["call"], x["date"]))
        return {"ready": True,
                "summary": {"confirmed_dxcc": len(confirmed_entities),
                            "pending_dxcc": len({x["dxcc"] for x in candidates if x["new_dxcc"]}),
                            "priority_qsos": len(candidates),
                            "note": "Prioridade por cobertura potencial; não garante QSL ou crédito de award."},
                "items": candidates[:min(max(limit, 1), 1000)]}
