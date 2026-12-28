"""Conservative QRZ + LoTW master ADIF builder for award applications.

Club Log, when loaded, only supplies the CQ zone of QSOs that have none from
LoTW. LoTW-only QSOs without a confirmation are left out of the master.

The service is intentionally read-only with respect to remote logbooks. It
builds an in-memory ADIF and refuses a certified export when the merge can
reduce measurable award coverage or when a potential duplicate cannot be
resolved safely.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import csv
import hashlib
import io
import re
import unicodedata
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from ..adapters.cloud_logs import records_to_adif
from ..adif.parser import ADIFParser
from ..core.version import __version__
from .cloud_snapshot_store import CloudSnapshotStore
from .us_grid6_states import state_reaches_grid4, states_of_grid6
from .us_grid_states import STATES_BY_GRID4, cq_zone_of_state


US_STATES = {
    "AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD",
    "ME", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH",
    "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY",
}

IDENTITY_FIELDS = ("CALL", "QSO_DATE", "TIME_ON", "BAND", "MODE", "SUBMODE", "FREQ")
LOTW_AUTHORITY_FIELDS = ("STATE", "CNTY", "DXCC", "COUNTRY", "PFX", "CONT")
ZONE_FIELDS = ("CQZ", "ITUZ")
INVALID_IOTA_VALUES = {"NONE", "BLANK", "- NONE", "-NONE", "N/A", "NA", "UNKNOWN", "NULL", "-"}
# LoTW reports its own confirmation in the paper-QSL fields. They are moved to
# the LOTW_* fields on parse so they never read as a paper card received.
LOTW_TO_LOTW_FIELDS = (
    ("QSL_RCVD", "LOTW_QSL_RCVD"),
    ("QSLRDATE", "LOTW_QSLRDATE"),
    ("QSL_SENT", "LOTW_QSL_SENT"),
    ("QSLSDATE", "LOTW_QSLSDATE"),
)
# ADIF: a QSL date is only valid when its status says the QSL was
# received (Y, I, V) or sent (Y, Q, I).
QSL_DATE_RULES = (
    ("QSLRDATE", "QSL_RCVD", {"Y", "I", "V"}),
    ("LOTW_QSLRDATE", "LOTW_QSL_RCVD", {"Y", "I", "V"}),
    ("EQSL_QSLRDATE", "EQSL_QSL_RCVD", {"Y", "I", "V"}),
    ("QSLSDATE", "QSL_SENT", {"Y", "Q", "I"}),
    ("LOTW_QSLSDATE", "LOTW_QSL_SENT", {"Y", "Q", "I"}),
    ("EQSL_QSLSDATE", "EQSL_QSL_SENT", {"Y", "Q", "I"}),
)
# Provider modes that are not ADIF modes (or are import-only), written as the
# ADIF MODE + SUBMODE pair. Values are (MODE, SUBMODE).
ADIF_MODE_MAP = {
    "USB": ("SSB", "USB"),
    "LSB": ("SSB", "LSB"),
    "FT4": ("MFSK", "FT4"),
    "FST4": ("MFSK", "FST4"),
    "JS8": ("MFSK", "JS8"),
    "MFSK16": ("MFSK", "MFSK16"),
    "MFSK8": ("MFSK", "MFSK8"),
    "DSTAR": ("DIGITALVOICE", "DSTAR"),
    "PSK31": ("PSK", "PSK31"),
    "PSK63": ("PSK", "PSK63"),
    "PSK125": ("PSK", "PSK125"),
}
# Canonical operating mode used for matching: sideband is a detail of SSB.
CANONICAL_MODE_ALIASES = {"USB": "SSB", "LSB": "SSB"}
# ADIF band edges in MHz.
BAND_RANGES = {
    "2190M": (0.1357, 0.1378), "630M": (0.472, 0.479), "560M": (0.501, 0.504),
    "160M": (1.8, 2.0), "80M": (3.5, 4.0), "60M": (5.06, 5.45), "40M": (7.0, 7.3),
    "30M": (10.1, 10.15), "20M": (14.0, 14.35), "17M": (18.068, 18.168),
    "15M": (21.0, 21.45), "12M": (24.89, 24.99), "10M": (28.0, 29.7),
    "8M": (40.0, 45.0), "6M": (50.0, 54.0), "5M": (54.000001, 69.9), "4M": (70.0, 71.0),
    "2M": (144.0, 148.0), "1.25M": (222.0, 225.0), "70CM": (420.0, 450.0),
    "33CM": (902.0, 928.0), "23CM": (1240.0, 1300.0),
}
# Award location fields: a value damaged by a wrong text encoding is dropped
# rather than guessed.
ASCII_ONLY_AWARD_FIELDS = ("STATE", "CNTY")
MOJIBAKE_MARKERS = ("Ã", "Â", "â€", "Å", "Ä")
ASCII_FALLBACKS = {
    "ß": "ss", "Æ": "AE", "æ": "ae", "Ø": "O", "ø": "o", "Œ": "OE", "œ": "oe",
    "Ł": "L", "ł": "l", "Đ": "D", "đ": "d", "Þ": "Th", "þ": "th", "ı": "i",
    "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "´": "'",
}
# QRZ.com fills AA00 when a station never set its location.
PLACEHOLDER_GRIDS = ("AA00", "AA00AA")
DXCC_USA, DXCC_ALASKA, DXCC_HAWAII, DXCC_PUERTO_RICO = "291", "6", "110", "202"
DXCC_CANADA = "1"
PUERTO_RICO_CALL = re.compile(r"^[KNW]P[34]")
# States UltimateAAC never assigns to these 4-character grids, although they reach them.
GRID4_WITHOUT_STATE = {("FM18", "DC"), ("FM29", "DE"), ("EM75", "GA"), ("FN20", "NY"), ("FN41", "RI")}
CONSENSUS_STATIONS = 8
# Calls UltimateAAC cannot place (call, DXCC). It warns about them and gives the
# QSO no credit at all, so they stay out of the file made for it.
ULTIMATEAAC_UNREADABLE_CALLS = {
    ("AM800CT", "281"), ("EH95E", "281"), ("GJ/IW1PRT", "122"), ("HJ0JAP/2", "116"),
    ("K2IDA", "202"), ("KM6RM", "291"), ("KQ4YWT", "6"), ("N7BPT", "202"), ("TO4A", "84"),
}
# ARRL America250 calls such as W1AW/7OR; W1AW/4FL is the one it reads right.
W1AW_STATE_CALL = re.compile(r"^W1AW/[0-9](?!FL$)[A-Z]{2}$")
GRID_PATTERNS = {
    4: re.compile(r"^[A-R]{2}[0-9]{2}$", re.IGNORECASE),
    6: re.compile(r"^[A-R]{2}[0-9]{2}[A-X]{2}$", re.IGNORECASE),
    8: re.compile(r"^[A-R]{2}[0-9]{2}[A-X]{2}[0-9]{2}$", re.IGNORECASE),
}


@dataclass(frozen=True)
class Pair:
    qrz_index: int
    lotw_index: int
    kind: str
    delta_seconds: int


class AwardMasterError(ValueError):
    """Raised when a master ADIF cannot be certified safely."""


class AwardMasterService:
    MATCH_WINDOW_SECONDS = 120
    MAX_AUDIT_ITEMS = 500

    def build(
        self, qrz_content: str, lotw_content: str, clublog_content: Optional[str] = None
    ) -> Dict[str, Any]:
        self._sanitization = defaultdict(int)
        self._source_sanitization_conflicts: List[Dict[str, Any]] = []
        qrz_records, qrz_errors = self._parse(qrz_content, "QRZ")
        lotw_records, lotw_errors = self._parse(lotw_content, "LoTW")
        clublog_records, clublog_errors = (
            self._parse(clublog_content, "Club Log") if clublog_content else ([], [])
        )
        lotw_consensus = self._build_lotw_location_consensus(lotw_records)
        pairs, qrz_unmatched, lotw_unmatched, ambiguous = self._match(qrz_records, lotw_records)

        merged: List[Dict[str, Any]] = []
        conflicts: List[Dict[str, Any]] = list(self._source_sanitization_conflicts)
        field_sources = defaultdict(int)

        for pair in pairs:
            record, pair_conflicts, source_counts = self._merge_pair(
                qrz_records[pair.qrz_index], lotw_records[pair.lotw_index], pair
            )
            merged.append(record)
            conflicts.extend(pair_conflicts)
            for source, count in source_counts.items():
                field_sources[source] += count

        for index in sorted(qrz_unmatched):
            record = dict(qrz_records[index])
            record["APP_QSOMGR_SOURCES"] = "QRZ"
            for field in ZONE_FIELDS:
                if not self._empty(record.get(field)):
                    record[f"APP_QSOMGR_{field}_SOURCE"] = "QRZ"
            merged.append(record)
            field_sources["QRZ"] += len(record)

        lotw_only_records: List[Dict[str, Any]] = []
        for index in sorted(lotw_unmatched):
            record = self._normalize_lotw_confirmation(dict(lotw_records[index]))
            record["APP_QSOMGR_SOURCES"] = "LOTW"
            for field in ZONE_FIELDS:
                if not self._empty(record.get(field)):
                    record[f"APP_QSOMGR_{field}_SOURCE"] = "LOTW"
            lotw_only_records.append(record)

        lotw_only_records, collapsed_lotw_near_duplicates = self._collapse_lotw_only_near_duplicates(
            merged, lotw_only_records, conflicts
        )
        lotw_only_records, excluded = self._exclude_unconfirmed_lotw_only(merged, lotw_only_records)
        for record in lotw_only_records:
            merged.append(record)
            field_sources["LOTW"] += len(record)

        merged, unreadable = self._exclude_unreadable_calls(merged)
        self._apply_lotw_location_consensus(merged, lotw_consensus, conflicts)
        self._apply_clublog_cq_zone(merged, clublog_records, lotw_consensus, conflicts)
        self._drop_location_outside_grid(merged, conflicts)
        self._coarsen_grid_outside_confirmed_state(merged, conflicts)
        self._drop_impossible_zones(merged, conflicts)
        for record in merged:
            self._finalize_record(record, conflicts)
        merged.sort(key=self._sort_key)

        source_metrics = {
            "QRZ": self._metrics(qrz_records),
            "LOTW": self._metrics(lotw_records),
        }
        master_metrics = self._metrics(merged)
        # QSOs left out on purpose are not coverage the master has to keep.
        excluded_keys = {self._exact_key(record) for record in excluded}
        unreadable_calls = {self._text(record.get("CALL")).upper() for record in unreadable}
        # Neither are QRZ states that contradict the grid.
        counters = dict(self._sanitization)
        qrz_located = [
            dict(record) for record in qrz_records
            if self._text(record.get("CALL")).upper() not in unreadable_calls
        ]
        self._drop_location_outside_grid(qrz_located, [])
        self._sanitization = defaultdict(int, counters)
        regressions = self._coverage_regressions({
            "QRZ": self._metrics(qrz_located),
            "LOTW": self._metrics(
                r for r in lotw_records
                if self._exact_key(r) not in excluded_keys
                and self._text(r.get("CALL")).upper() not in unreadable_calls
            ),
        }, master_metrics)
        blocking_regressions = [r for r in regressions if r.get("severity") == "critical"]
        coverage_warnings = [r for r in regressions if r.get("severity") != "critical"]
        identity_conflicts = [c for c in conflicts if c.get("severity") == "critical"]
        safe_to_export = not blocking_regressions and not ambiguous and not identity_conflicts

        report = {
            "safe_to_export": safe_to_export,
            "certification": (
                "SAFE_WITH_WARNINGS" if safe_to_export and coverage_warnings
                else "SAFE" if safe_to_export
                else "REVIEW_REQUIRED"
            ),
            "policy": {
                "remote_writes": False,
                "qrz_role": "metadata_enrichment",
                "lotw_role": "award_identity_and_location_authority",
                "matching": "exact first; reciprocal unique <=120s fallback",
                "ambiguous_pairs_are_never_merged": True,
                "export_blocked_on_critical_coverage_regression": True,
                "conflicting_grid_regression_is_audited_warning": True,
                "ultimateaac_is_validator_not_source": True,
                "lotw_explicit_invalid_flags_are_authoritative": True,
                "unexplained_source_conflicts_are_audited": True,
                "invalid_iota_placeholders_are_omitted": True,
                "source_consensus_is_never_overridden_by_history": True,
                "history_normalization_requires_same_call_dxcc_and_grid": True,
                "cross_callsign_dxcc_grid_consensus_only_for_qrz_derived_zones": True,
                "cross_callsign_grid6_requires_two_unanimous_lotw": True,
                "cross_callsign_grid8_requires_two_unanimous_lotw": True,
                "cross_callsign_grid4_requires_five_unanimous_lotw": True,
                "precise_grid_never_falls_back_to_coarser_consensus": True,
                "malformed_grid_is_reduced_only_to_longest_valid_prefix": True,
                "same_call_grid4_history_may_normalize_precise_grid_zone": True,
                "lotw_only_near_duplicate_requires_unique_reciprocal_match": True,
                "unconfirmed_lotw_only_qsos_are_excluded": True,
                "unconfirmed_us_state_must_fit_grid": True,
                "confirmed_us_state_outranks_precise_grid": True,
                "calls_ultimateaac_cannot_read_are_excluded": True,
                "zone_priority": "lotw, lotw_consensus (or qrz agreeing with it), clublog (CQZ), qrz",
            },
            "sources": {
                "QRZ": {
                    "records": len(qrz_records),
                    "sha256": hashlib.sha256(qrz_content.encode("utf-8", errors="replace")).hexdigest(),
                    "parse_errors": qrz_errors[:20],
                },
                "LOTW": {
                    "records": len(lotw_records),
                    "sha256": hashlib.sha256(lotw_content.encode("utf-8", errors="replace")).hexdigest(),
                    "parse_errors": lotw_errors[:20],
                },
                "CLUBLOG": {
                    "records": len(clublog_records),
                    "parse_errors": clublog_errors[:20],
                },
            },
            "merge": {
                "matched_pairs": len(pairs),
                "exact_pairs": sum(1 for p in pairs if p.kind == "EXACT"),
                "near_time_pairs": sum(1 for p in pairs if p.kind == "NEAR_TIME"),
                "qrz_only": len(qrz_unmatched),
                "lotw_only": len(lotw_only_records),
                "lotw_only_unconfirmed_excluded": len(excluded),
                "unreadable_calls_excluded": len(unreadable),
                "lotw_near_duplicates_collapsed": collapsed_lotw_near_duplicates,
                "ambiguous_groups": len(ambiguous),
                "master_records": len(merged),
                "field_sources": dict(field_sources),
            },
            "coverage": {
                "sources": source_metrics,
                "master": master_metrics,
                "regressions": regressions,
                "blocking_regressions": blocking_regressions,
                "warnings": coverage_warnings,
            },
            "conflicts": {
                "total": len(conflicts),
                "critical": len(identity_conflicts),
                "items": conflicts[: self.MAX_AUDIT_ITEMS],
            },
            "ambiguous": ambiguous[: self.MAX_AUDIT_ITEMS],
            "data_quality": dict(self._sanitization),
        }

        content = self._write_adif(merged)
        report["master_sha256"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return {
            "content": content,
            "report": report,
            "audit": {
                "conflicts": conflicts,
                "ambiguous": ambiguous,
                "regressions": regressions,
                "excluded": [
                    *(self._excluded_item(record) for record in excluded),
                    *(self._excluded_item(
                        record,
                        "O UltimateAAC não reconhece o indicativo e não dá crédito a este QSO; "
                        "não foi incluído no Master.",
                    ) for record in unreadable),
                ],
            },
        }

    def certified_export(
        self, qrz_content: str, lotw_content: str, clublog_content: Optional[str] = None
    ) -> Dict[str, Any]:
        result = self.build(qrz_content, lotw_content, clublog_content)
        if not result["report"]["safe_to_export"]:
            raise AwardMasterError(
                "O Master ADIF exige revisão: há regressão crítica de cobertura, conflito crítico "
                "ou pareamento ambíguo. Nenhum arquivo certificado foi gerado."
            )
        return result


    def build_from_snapshots(
        self,
        snapshots: Optional[CloudSnapshotStore] = None,
    ) -> Dict[str, Any]:
        store = snapshots or CloudSnapshotStore()
        qrz = store.load("QRZ")
        lotw = store.load("LOTW")
        clublog = store.load("CLUBLOG")
        qrz_records = list(qrz.get("records") or [])
        lotw_records = list(lotw.get("records") or [])
        clublog_records = list(clublog.get("records") or [])
        if not qrz_records:
            raise AwardMasterError("O snapshot do QRZ está vazio. Atualize QRZ em Fontes antes de gerar o Master.")
        if not lotw_records:
            raise AwardMasterError("O snapshot do LoTW está vazio. Atualize LoTW em Fontes antes de gerar o Master.")
        lotw_meta = dict(lotw.get("metadata") or {})
        if lotw_meta.get("confirmations_only") is True:
            raise AwardMasterError(
                "O snapshot do LoTW foi criado por uma versão antiga e contém somente QSLs. "
                "Atualize LoTW em Fontes para baixar o log completo antes de gerar o Master."
            )

        qrz_content = records_to_adif(qrz_records, program_id="QSO-MANAGER-QRZ-SNAPSHOT")
        lotw_content = records_to_adif(lotw_records, program_id="QSO-MANAGER-LOTW-SNAPSHOT")
        clublog_content = (
            records_to_adif(clublog_records, program_id="QSO-MANAGER-CLUBLOG-SNAPSHOT")
            if clublog_records else None
        )
        result = self.build(qrz_content, lotw_content, clublog_content)
        result["report"]["source_mode"] = "snapshots"
        result["report"]["snapshot_sources"] = {
            "QRZ": {
                "records": len(qrz_records),
                "downloaded_at": qrz.get("downloaded_at"),
            },
            "LOTW": {
                "records": len(lotw_records),
                "downloaded_at": lotw.get("downloaded_at"),
                "accepted_qsos": lotw_meta.get("accepted_qsos"),
                "confirmed_qsos": lotw_meta.get("confirmed_qsos"),
                "incremental": lotw_meta.get("incremental"),
                "lotw_last_qso_rx": lotw_meta.get("lotw_last_qso_rx"),
                "lotw_last_qsl": lotw_meta.get("lotw_last_qsl"),
            },
            "CLUBLOG": {
                "records": len(clublog_records),
                "downloaded_at": clublog.get("downloaded_at"),
            },
        }
        return result

    def certified_export_from_snapshots(
        self,
        snapshots: Optional[CloudSnapshotStore] = None,
    ) -> Dict[str, Any]:
        result = self.build_from_snapshots(snapshots)
        if not result["report"]["safe_to_export"]:
            raise AwardMasterError(
                "O Master ADIF exige revisão: há regressão crítica de cobertura, conflito crítico "
                "ou pareamento ambíguo. Nenhum arquivo certificado foi gerado."
            )
        return result

    def audit_csv(self, payload: Dict[str, Any]) -> str:
        # The preview intentionally caps conflict rows to keep the UI responsive,
        # while the downloadable CSV receives the complete audit trail.
        if "report" in payload:
            report = payload["report"]
            audit = payload.get("audit") or {}
            conflict_items = audit.get("conflicts", [])
            ambiguous_items = audit.get("ambiguous", [])
            regression_items = audit.get("regressions", [])
            excluded_items = audit.get("excluded", [])
        else:
            report = payload
            conflict_items = report.get("conflicts", {}).get("items", [])
            ambiguous_items = report.get("ambiguous", [])
            regression_items = report.get("coverage", {}).get("regressions", [])
            excluded_items = []

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["section", "call", "date", "band", "mode", "field", "qrz", "lotw", "resolution", "severity", "reason"])
        for item in conflict_items:
            writer.writerow([
                "conflict", item.get("call", ""), item.get("date", ""), item.get("band", ""),
                item.get("mode", ""), item.get("field", ""), item.get("qrz", ""),
                item.get("lotw", ""), item.get("resolution", ""), item.get("severity", ""),
                item.get("reason", ""),
            ])
        for item in ambiguous_items:
            writer.writerow([
                "ambiguous", item.get("call", ""), item.get("date", ""), item.get("band", ""),
                item.get("mode", ""), "", "", "", "", "review", item.get("reason", ""),
            ])
        for item in regression_items:
            writer.writerow([
                "coverage_regression", "", "", "", "", item.get("metric", ""),
                item.get("qrz", ""), item.get("lotw", ""), item.get("master", ""),
                item.get("severity", "critical"), item.get("reason", ""),
            ])
        for item in excluded_items:
            writer.writerow([
                "excluded", item.get("call", ""), item.get("date", ""), item.get("band", ""),
                item.get("mode", ""), "TIME_ON", "", item.get("time", ""), "NOT_EXPORTED",
                "info", item.get("reason", ""),
            ])
        return output.getvalue()

    def _parse(self, content: str, label: str) -> Tuple[List[Dict[str, Any]], List[str]]:
        text = str(content or "")
        if not text.strip():
            raise AwardMasterError(f"O arquivo {label} está vazio")
        records, errors = ADIFParser().parse(text)
        records = [self._clean_record(record, label) for record in records if record and record.get("CALL")]
        if label.upper() == "LOTW":
            records = [self._lotw_qsl_fields(record) for record in records]
        if not records:
            raise AwardMasterError(f"Nenhum QSO válido foi encontrado no arquivo {label}")
        return records, errors

    def _clean_record(self, record: Dict[str, Any], label: str = "") -> Dict[str, Any]:
        cleaned: Dict[str, Any] = {}
        for key, value in record.items():
            if value is None:
                continue
            name = str(key).strip().upper()
            if not name:
                continue
            normalized = value.strip() if isinstance(value, str) else value
            if name == "IOTA" and self._text(normalized).upper() in INVALID_IOTA_VALUES:
                self._sanitization["iota_placeholder_removed"] += 1
                continue
            if name == "GRIDSQUARE":
                original = self._text(normalized).upper()
                repaired = self._sanitize_grid(original)
                if repaired != original:
                    if repaired:
                        self._sanitization["malformed_grid_reduced_to_valid_prefix"] += 1
                        reason = (
                            f"Grid Maidenhead malformado em {label}; preservado somente o maior prefixo válido "
                            f"({original} -> {repaired})."
                        )
                    else:
                        self._sanitization["malformed_grid_removed"] += 1
                        reason = (
                            f"Grid Maidenhead malformado em {label}; nenhum prefixo válido de 4/6/8 caracteres "
                            "foi encontrado e o campo foi omitido."
                        )
                    self._source_sanitization_conflicts.append({
                        "call": self._text(record.get("CALL")),
                        "date": self._text(record.get("QSO_DATE")),
                        "band": self._text(record.get("BAND")),
                        "mode": self._canonical_mode(record),
                        "field": "GRIDSQUARE",
                        "qrz": original if label.upper() == "QRZ" else "",
                        "lotw": original if label.upper() == "LOTW" else "",
                        "resolution": repaired,
                        "winner": "sanitizer",
                        "severity": "warning",
                        "reason": reason,
                    })
                if not repaired:
                    continue
                normalized = repaired
            cleaned[name] = normalized
        return cleaned

    @classmethod
    def _lotw_qsl_fields(cls, record: Dict[str, Any]) -> Dict[str, Any]:
        for paper_field, lotw_field in LOTW_TO_LOTW_FIELDS:
            if paper_field not in record:
                continue
            value = record.pop(paper_field)
            if cls._empty(record.get(lotw_field)) and not cls._empty(value):
                record[lotw_field] = value
        return record

    @staticmethod
    def _sanitize_grid(value: Any) -> str:
        grid = str(value or "").strip().upper()
        if not grid or grid in PLACEHOLDER_GRIDS:
            return ""
        pattern = GRID_PATTERNS.get(len(grid))
        if pattern and pattern.fullmatch(grid):
            return grid
        # Safe repair: never invent characters. Keep only the longest complete,
        # syntactically valid Maidenhead prefix already present in the source.
        for length in (8, 6, 4):
            if len(grid) > length and GRID_PATTERNS[length].fullmatch(grid[:length]):
                return grid[:length]
        return ""

    def _match(
        self, qrz_records: Sequence[Dict[str, Any]], lotw_records: Sequence[Dict[str, Any]]
    ) -> Tuple[List[Pair], set[int], set[int], List[Dict[str, Any]]]:
        qrz_unmatched = set(range(len(qrz_records)))
        lotw_unmatched = set(range(len(lotw_records)))
        pairs: List[Pair] = []
        ambiguous: List[Dict[str, Any]] = []

        qrz_exact = defaultdict(list)
        lotw_exact = defaultdict(list)
        for i, record in enumerate(qrz_records):
            qrz_exact[self._exact_key(record)].append(i)
        for i, record in enumerate(lotw_records):
            lotw_exact[self._exact_key(record)].append(i)

        for key in sorted(set(qrz_exact).intersection(lotw_exact), key=str):
            left, right = qrz_exact[key], lotw_exact[key]
            if len(left) == 1 and len(right) == 1:
                qi, li = left[0], right[0]
                pairs.append(Pair(qi, li, "EXACT", 0))
                qrz_unmatched.discard(qi)
                lotw_unmatched.discard(li)

        qrz_groups = defaultdict(list)
        lotw_groups = defaultdict(list)
        for i in qrz_unmatched:
            qrz_groups[self._group_key(qrz_records[i])].append(i)
        for i in lotw_unmatched:
            lotw_groups[self._group_key(lotw_records[i])].append(i)

        for key in sorted(set(qrz_groups).intersection(lotw_groups), key=str):
            left = qrz_groups[key]
            right = lotw_groups[key]
            edges: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
            reverse: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
            for qi in left:
                for li in right:
                    delta = self._time_delta(qrz_records[qi], lotw_records[li])
                    if delta is None or delta > self.MATCH_WINDOW_SECONDS:
                        continue
                    if not self._frequency_compatible(qrz_records[qi], lotw_records[li]):
                        continue
                    edges[qi].append((li, delta))
                    reverse[li].append((qi, delta))

            for qi in left:
                options = edges.get(qi, [])
                if len(options) != 1:
                    continue
                li, delta = options[0]
                if len(reverse.get(li, [])) != 1:
                    continue
                pairs.append(Pair(qi, li, "NEAR_TIME", delta))
                qrz_unmatched.discard(qi)
                lotw_unmatched.discard(li)

            risky_left = [qi for qi in left if qi in qrz_unmatched and edges.get(qi)]
            risky_right = [li for li in right if li in lotw_unmatched and reverse.get(li)]
            if risky_left or risky_right:
                sample = qrz_records[risky_left[0]] if risky_left else lotw_records[risky_right[0]]
                ambiguous.append({
                    "call": self._text(sample.get("CALL")),
                    "date": self._text(sample.get("QSO_DATE")),
                    "band": self._text(sample.get("BAND")),
                    "mode": self._canonical_mode(sample),
                    "qrz_candidates": len(risky_left),
                    "lotw_candidates": len(risky_right),
                    "reason": "Mais de um pareamento possível dentro da janela segura; registros foram preservados separadamente.",
                })

        pairs.sort(key=lambda p: (p.qrz_index, p.lotw_index))
        return pairs, qrz_unmatched, lotw_unmatched, ambiguous

    def _merge_pair(
        self, qrz: Dict[str, Any], lotw: Dict[str, Any], pair: Pair
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, int]]:
        result = dict(qrz)
        conflicts: List[Dict[str, Any]] = []
        source_counts = defaultdict(int)
        source_counts["QRZ"] += len(result)

        for field, value in lotw.items():
            if field not in result or self._empty(result.get(field)):
                result[field] = value
                source_counts["LOTW"] += 1

        for field in LOTW_AUTHORITY_FIELDS:
            qv, lv = qrz.get(field), lotw.get(field)
            if self._empty(lv):
                continue
            if not self._empty(qv) and not self._equivalent(field, qv, lv):
                conflicts.append(self._conflict(
                    qrz, lotw, field, qv, lv, lv, "lotw",
                    "LoTW confirmado prevalece para este metadado geográfico de award."
                ))
            result[field] = lv
            source_counts["LOTW"] += 1

        for field in ZONE_FIELDS:
            chosen_zone, zone_winner, zone_reason = self._choose_zone(field, qrz, lotw)
            qv, lv = qrz.get(field), lotw.get(field)
            if chosen_zone:
                result[field] = chosen_zone
                source_counts["LOTW" if zone_winner.startswith("lotw") else "QRZ"] += 1
                result[f"APP_QSOMGR_{field}_SOURCE"] = zone_winner.upper()
            else:
                result.pop(field, None)
                result[f"APP_QSOMGR_{field}_SOURCE"] = zone_winner.upper()
            if (not self._empty(qv) or not self._empty(lv)) and (
                not chosen_zone or
                (not self._empty(qv) and not self._equivalent(field, qv, chosen_zone)) or
                (not self._empty(lv) and not self._equivalent(field, lv, chosen_zone))
            ):
                conflicts.append(self._conflict(
                    qrz, lotw, field, qv, lv, chosen_zone, zone_winner,
                    zone_reason, severity="warning"
                ))

        q_grid, l_grid = self._text(qrz.get("GRIDSQUARE")).upper(), self._text(lotw.get("GRIDSQUARE")).upper()
        chosen_grid, grid_winner, grid_reason = self._choose_grid(q_grid, l_grid, lotw)
        if chosen_grid:
            result["GRIDSQUARE"] = chosen_grid
            source_counts["LOTW" if grid_winner == "lotw" else "QRZ"] += 1
        else:
            result.pop("GRIDSQUARE", None)
        if (q_grid or l_grid) and (chosen_grid != q_grid or (l_grid and chosen_grid != l_grid)):
            conflicts.append(self._conflict(
                qrz, lotw, "GRIDSQUARE", q_grid, l_grid, chosen_grid, grid_winner,
                grid_reason, severity="warning"
            ))

        q_iota = self._text(qrz.get("IOTA")).upper()
        l_iota = self._text(lotw.get("IOTA")).upper()
        if l_iota and self._lotw_confirmed(lotw):
            result["IOTA"] = lotw["IOTA"]
            if q_iota and q_iota != l_iota:
                conflicts.append(self._conflict(
                    qrz, lotw, "IOTA", qrz.get("IOTA"), lotw.get("IOTA"), lotw.get("IOTA"),
                    "lotw", "IOTA confirmado pelo LoTW prevalece sobre metadado conflitante do QRZ.",
                    severity="warning",
                ))
        elif q_iota:
            result["IOTA"] = qrz["IOTA"]
        elif l_iota:
            result["IOTA"] = lotw["IOTA"]
        else:
            result.pop("IOTA", None)

        # MODE may legitimately be encoded differently by providers
        # (e.g. QRZ MODE=FT4 versus LoTW MODE=MFSK/SUBMODE=FT4).
        # Compare canonical operating identity, never raw provider encoding.
        for field in ("CALL", "QSO_DATE", "BAND"):
            qv, lv = qrz.get(field), lotw.get(field)
            if self._empty(qv) or self._empty(lv):
                continue
            if not self._equivalent(field, qv, lv):
                conflicts.append(self._conflict(
                    qrz, lotw, field, qv, lv, qv, "qrz",
                    "Campos de identidade nunca são sobrescritos silenciosamente.",
                    severity="critical",
                ))

        if pair.kind == "EXACT" and self._time_key(qrz) != self._time_key(lotw):
            conflicts.append(self._conflict(
                qrz, lotw, "TIME_ON", qrz.get("TIME_ON"), lotw.get("TIME_ON"),
                qrz.get("TIME_ON"), "qrz",
                "Horário divergente em um pareamento que deveria ser exato.",
                severity="critical",
            ))

        q_mode, l_mode = self._canonical_mode(qrz), self._canonical_mode(lotw)
        if q_mode and l_mode and q_mode != l_mode:
            conflicts.append(self._conflict(
                qrz, lotw, "MODE", q_mode, l_mode, q_mode, "qrz",
                "Modos canônicos divergentes; pareamento exige revisão.",
                severity="critical",
            ))

        q_freq, l_freq = qrz.get("FREQ"), lotw.get("FREQ")
        if (
            not self._empty(q_freq)
            and not self._empty(l_freq)
            and not self._frequency_compatible(qrz, lotw)
        ):
            conflicts.append(self._conflict(
                qrz, lotw, "FREQ", q_freq, l_freq, q_freq, "qrz",
                "Frequências diferem mais de 20 kHz; QSO preservado e conflito auditado.",
                severity="warning",
            ))

        result = self._normalize_lotw_confirmation(result, lotw)
        result["APP_QSOMGR_SOURCES"] = "QRZ,LOTW"
        result["APP_QSOMGR_MATCH"] = pair.kind
        return result, conflicts, dict(source_counts)

    def _normalize_lotw_confirmation(
        self, record: Dict[str, Any], lotw_record: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        source = lotw_record or record
        if self._text(source.get("LOTW_QSL_RCVD")).upper() == "Y":
            record["LOTW_QSL_RCVD"] = "Y"
            if not self._empty(source.get("LOTW_QSLRDATE")):
                record["LOTW_QSLRDATE"] = source["LOTW_QSLRDATE"]
        if self._text(source.get("LOTW_QSL_SENT")).upper() == "Y":
            record["LOTW_QSL_SENT"] = "Y"
            if not self._empty(source.get("LOTW_QSLSDATE")):
                record["LOTW_QSLSDATE"] = source["LOTW_QSLSDATE"]
        return record

    def _choose_grid(
        self, qrz: str, lotw: str, lotw_record: Dict[str, Any]
    ) -> Tuple[str, str, str]:
        invalid = self._text(lotw_record.get("APP_LOTW_GRIDSQUARE_INVALID")).upper()
        if invalid and qrz and self._same_grid_value(qrz, invalid):
            self._sanitization["lotw_explicit_invalid_grid_removed"] += 1
            if lotw and not self._same_grid_value(lotw, invalid):
                return lotw, "lotw", "LoTW marcou explicitamente o grid do QRZ como inválido e forneceu substituto."
            return "", "lotw_invalid", "LoTW marcou explicitamente o grid do QRZ como inválido; nenhum substituto válido foi fornecido."
        if not qrz:
            return lotw, "lotw" if lotw else "none", "QRZ sem grid; usado LoTW quando disponível."
        if not lotw:
            return qrz, "qrz", "LoTW sem grid válido; preservado QRZ."
        if qrz[:4] == lotw[:4]:
            chosen = qrz if len(qrz) >= len(lotw) else lotw
            return chosen, "qrz" if chosen == qrz else "lotw", "Mesmo grid-base; preservada a maior precisão."
        if self._lotw_confirmed(lotw_record):
            return lotw, "lotw", "Grids válidos divergem; localização confirmada pelo LoTW prevalece e o conflito permanece auditado."
        return qrz, "qrz", "Grids divergem sem confirmação LoTW; preservado QRZ e o conflito permanece auditado."

    def _choose_zone(
        self, field: str, qrz: Dict[str, Any], lotw: Dict[str, Any]
    ) -> Tuple[str, str, str]:
        qv = self._zone_value(qrz.get(field))
        lv = self._zone_value(lotw.get(field))
        invalid_field = f"APP_LOTW_{field}_INVALID"
        inferred_field = f"APP_LOTW_{field}_INFERRED"
        invalid = self._zone_value(lotw.get(invalid_field))
        inferred = self._text(lotw.get(inferred_field)).upper() == "Y"

        if invalid and qv and qv == invalid:
            self._sanitization[f"lotw_explicit_invalid_{field.lower()}"] += 1
            if lv and lv != invalid:
                return lv, "lotw_corrected", f"LoTW marcou {field}={invalid} como inválido e forneceu {lv}."
            return "", "lotw_invalid", f"LoTW marcou {field}={invalid} como inválido e não forneceu substituto."

        if inferred and lv:
            if qv and qv != lv:
                self._sanitization[f"lotw_inferred_{field.lower()}_used"] += 1
            return lv, "lotw_inferred", f"LoTW forneceu {field} inferido explicitamente."

        if not qv:
            return lv, "lotw" if lv else "none", f"QRZ sem {field}; usado LoTW quando disponível."
        if not lv:
            return qv, "qrz", f"LoTW sem {field}; preservado QRZ."
        if qv == lv:
            return qv, "consensus", f"QRZ e LoTW concordam em {field}."

        if self._lotw_confirmed(lotw):
            return lv, "lotw", f"Fontes divergem em {field}; LoTW confirmado prevalece e o conflito permanece auditado."
        return qv, "qrz", f"Fontes divergem em {field} sem confirmação LoTW; preservado QRZ."

    def _build_lotw_location_consensus(
        self, records: Sequence[Dict[str, Any]]
    ) -> Dict[str, Dict[Tuple[str, ...], Dict[str, str]]]:
        # Two evidence layers are built from confirmed LoTW metadata:
        # 1) same callsign + DXCC + grid (strongest historical evidence);
        # 2) same DXCC + grid across different callsigns (geographic evidence).
        #
        # The second layer is NEVER allowed to override QRZ+LoTW consensus.
        # It is only used when the selected zone still comes exclusively from QRZ.
        buckets: Dict[str, Dict[Tuple[str, ...], Dict[str, List[str]]]] = {
            "call_grid4": defaultdict(lambda: defaultdict(list)),
            "call_grid6": defaultdict(lambda: defaultdict(list)),
            "call_grid8": defaultdict(lambda: defaultdict(list)),
            "dxcc_grid4": defaultdict(lambda: defaultdict(list)),
            "dxcc_grid6": defaultdict(lambda: defaultdict(list)),
            "dxcc_grid8": defaultdict(lambda: defaultdict(list)),
        }
        for record in records:
            if not self._lotw_confirmed(record):
                continue
            grid = self._text(record.get("GRIDSQUARE")).upper()
            dxcc = self._text(record.get("DXCC"))
            call = self._text(record.get("CALL")).upper()
            if len(grid) < 4 or not dxcc:
                continue

            keys = [("dxcc_grid4", (dxcc, grid[:4]))]
            if call:
                keys.append(("call_grid4", (call, dxcc, grid[:4])))
            if len(grid) >= 6:
                keys.append(("dxcc_grid6", (dxcc, grid[:6])))
                if call:
                    keys.append(("call_grid6", (call, dxcc, grid[:6])))
            if len(grid) >= 8:
                keys.append(("dxcc_grid8", (dxcc, grid[:8])))
                if call:
                    keys.append(("call_grid8", (call, dxcc, grid[:8])))

            for field in ZONE_FIELDS:
                value = self._zone_value(record.get(field))
                invalid = self._zone_value(record.get(f"APP_LOTW_{field}_INVALID"))
                if not value or value == invalid:
                    continue
                for kind, key in keys:
                    buckets[kind][key][field].append(value)

        result: Dict[str, Dict[Tuple[str, ...], Dict[str, str]]] = {
            "call_grid4": {},
            "call_grid6": {},
            "call_grid8": {},
            "dxcc_grid4": {},
            "dxcc_grid6": {},
            "dxcc_grid8": {},
        }
        for kind, groups in buckets.items():
            minimum = 5 if kind == "dxcc_grid4" else 2
            for key, fields in groups.items():
                accepted: Dict[str, str] = {}
                for field, values in fields.items():
                    counts = defaultdict(int)
                    for value in values:
                        counts[value] += 1
                    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
                    value, count = ranked[0]
                    total = len(values)
                    if total >= minimum and count == total:
                        accepted[field] = value
                if accepted:
                    result[kind][key] = accepted
        return result

    def _apply_lotw_location_consensus(
        self,
        records: Sequence[Dict[str, Any]],
        consensus: Dict[str, Dict[Tuple[str, ...], Dict[str, str]]],
        conflicts: List[Dict[str, Any]],
    ) -> None:
        for record in records:
            grid = self._text(record.get("GRIDSQUARE")).upper()
            dxcc = self._text(record.get("DXCC"))
            call = self._text(record.get("CALL")).upper()
            if len(grid) < 4 or not dxcc:
                continue

            call_values: Dict[str, str] = {}
            call_scope = ""
            geo_values: Dict[str, str] = {}
            geo_scope = ""

            # Never fall back from a precise locator to a coarser geographic
            # consensus. A grid8 record may use only grid8 evidence; grid6 may
            # use only grid6; grid4 may use only grid4.
            if len(grid) >= 8:
                if call:
                    call_values = consensus.get("call_grid8", {}).get((call, dxcc, grid[:8]), {})
                    if call_values:
                        call_scope = "same-call/DXCC/grid8"
                    else:
                        # Same station + same DXCC may safely use its own
                        # confirmed grid4 history when the precise suffix
                        # changed over time. Cross-callsign evidence never
                        # receives this fallback.
                        call_values = consensus.get("call_grid4", {}).get((call, dxcc, grid[:4]), {})
                        if call_values:
                            call_scope = "same-call/DXCC/grid4-for-precise-grid"
                geo_values = consensus.get("dxcc_grid8", {}).get((dxcc, grid[:8]), {})
                if geo_values:
                    geo_scope = "DXCC/grid8"
            elif len(grid) >= 6:
                if call:
                    call_values = consensus.get("call_grid6", {}).get((call, dxcc, grid[:6]), {})
                    if call_values:
                        call_scope = "same-call/DXCC/grid6"
                    else:
                        call_values = consensus.get("call_grid4", {}).get((call, dxcc, grid[:4]), {})
                        if call_values:
                            call_scope = "same-call/DXCC/grid4-for-precise-grid"
                geo_values = consensus.get("dxcc_grid6", {}).get((dxcc, grid[:6]), {})
                if geo_values:
                    geo_scope = "DXCC/grid6"
            else:
                if call:
                    call_values = consensus.get("call_grid4", {}).get((call, dxcc, grid[:4]), {})
                    if call_values:
                        call_scope = "same-call/DXCC/grid4"
                geo_values = consensus.get("dxcc_grid4", {}).get((dxcc, grid[:4]), {})
                if geo_values:
                    geo_scope = "DXCC/grid4"

            for field in ZONE_FIELDS:
                current = self._zone_value(record.get(field))
                source = self._text(record.get(f"APP_QSOMGR_{field}_SOURCE")).upper()
                record_sources = self._text(record.get("APP_QSOMGR_SOURCES")).upper()

                # Values supplied by LoTW, agreed by QRZ+LoTW, explicitly
                # corrected/inferred by LoTW, or taken from LoTW on conflict are final.
                # Only a QRZ-derived zone may be normalized by historical/
                # geographic LoTW evidence.
                if source not in {"QRZ", ""}:
                    continue
                if source == "" and record_sources != "QRZ":
                    continue

                candidate = call_values.get(field)
                winner = "lotw_history"
                target_source = "LOTW_HISTORY"
                if candidate:
                    scope = call_scope
                    reason = (
                        f"{field} normalizado por {scope} com pelo menos duas confirmações LoTW unânimes."
                    )
                    metric = f"{field.lower()}_normalized_by_same_call_lotw_history"
                else:
                    candidate = geo_values.get(field)
                    if not candidate:
                        continue
                    scope = geo_scope
                    winner = "lotw_geo_consensus"
                    target_source = "LOTW_GEO_CONSENSUS"
                    threshold = "duas" if scope.endswith(("grid6", "grid8")) else "cinco"
                    reason = (
                        f"{field} normalizado por {scope} no mesmo DXCC com pelo menos {threshold} "
                        "confirmações LoTW unânimes; somente valor derivado do QRZ pode ser alterado."
                    )
                    metric = f"{field.lower()}_normalized_by_lotw_geo_consensus"

                if candidate == current:
                    continue

                conflicts.append(self._conflict(
                    record, {}, field, current, candidate, candidate, winner,
                    reason, severity="warning",
                ))
                record[field] = candidate
                record[f"APP_QSOMGR_{field}_SOURCE"] = target_source
                self._sanitization[metric] += 1

    def _collapse_lotw_only_near_duplicates(
        self,
        merged: List[Dict[str, Any]],
        lotw_only_records: List[Dict[str, Any]],
        conflicts: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], int]:
        if not lotw_only_records:
            return lotw_only_records, 0

        candidate_indexes: Dict[Tuple[str, str, str, str], List[int]] = defaultdict(list)
        for i, record in enumerate(merged):
            if self._text(record.get("APP_QSOMGR_SOURCES")).upper() == "QRZ,LOTW":
                candidate_indexes[self._group_key(record)].append(i)
        edges: Dict[int, List[Tuple[int, int]]] = defaultdict(list)

        for li, lotw in enumerate(lotw_only_records):
            for mi in candidate_indexes.get(self._group_key(lotw), []):
                target = merged[mi]
                delta = self._time_delta(lotw, target)
                if delta is None or delta > self.MATCH_WINDOW_SECONDS:
                    continue
                if not self._frequency_compatible(lotw, target):
                    continue
                edges[li].append((mi, delta))

        collapsed: set[int] = set()
        for li, options in edges.items():
            # A LoTW-only row inside the window of a reconciled QSO of the same
            # call/date/band/mode is a repeated upload of it. With several
            # candidates it joins the nearest one, and only when that one is
            # strictly nearer than the next; a tie stays separate for review.
            ranked = sorted(options, key=lambda item: (item[1], item[0]))
            if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
                continue
            mi, delta = ranked[0]

            lotw = lotw_only_records[li]
            target = merged[mi]

            # Preserve the already reconciled QSO as the canonical identity.
            # The duplicate LoTW row may enrich only fields that are empty.
            for field, value in lotw.items():
                if field in IDENTITY_FIELDS or field.startswith("APP_QSOMGR_"):
                    continue
                if self._empty(target.get(field)) and not self._empty(value):
                    target[field] = value

            self._normalize_lotw_confirmation(target, lotw)
            target["APP_QSOMGR_LOTW_DUP_COLLAPSED"] = "Y"
            target["APP_QSOMGR_LOTW_DUP_DELTA_SEC"] = str(delta)

            conflicts.append({
                "call": self._text(target.get("CALL")),
                "date": self._text(target.get("QSO_DATE")),
                "band": self._text(target.get("BAND")),
                "mode": self._canonical_mode(target),
                "field": "QSO_DUPLICATE",
                "qrz": self._text(target.get("TIME_ON")),
                "lotw": self._text(lotw.get("TIME_ON")),
                "resolution": "COLLAPSED_INTO_RECONCILED_QSO",
                "winner": "existing_qrz_lotw",
                "severity": "warning",
                "reason": (
                    "Registro somente-LoTW colapsado no QSO QRZ+LoTW já reconciliado: "
                    "mesmo indicativo/data/banda/modo, frequência compatível e até 120 "
                    "segundos de diferença (no QSO mais próximo)."
                ),
            })
            collapsed.add(li)
            self._sanitization["lotw_only_near_duplicate_collapsed"] += 1

        retained = [
            record for i, record in enumerate(lotw_only_records)
            if i not in collapsed
        ]
        retained, collapsed_among_lotw = self._collapse_lotw_only_among_themselves(
            retained, merged, conflicts
        )
        return retained, len(collapsed) + collapsed_among_lotw

    def _collapse_lotw_only_among_themselves(
        self,
        records: List[Dict[str, Any]],
        merged: Sequence[Dict[str, Any]],
        conflicts: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Joins LoTW-only rows that are the same QSO uploaded more than once.

        Rows near an unmatched QRZ QSO are left alone: that is an ambiguous
        pairing, which blocks the certified export and needs review."""
        near_qrz_only = self._near_qrz_only_check(merged)
        groups: Dict[Tuple[str, str, str, str], List[int]] = defaultdict(list)
        for i, record in enumerate(records):
            groups[self._group_key(record)].append(i)
        dropped: set[int] = set()
        for indexes in groups.values():
            if len(indexes) < 2:
                continue
            indexes = sorted(indexes, key=lambda i: (self._seconds(records[i].get("TIME_ON")) or 0, i))
            cluster: List[int] = []
            clusters: List[List[int]] = []
            for i in indexes:
                if cluster:
                    delta = self._time_delta(records[cluster[0]], records[i])
                    if (
                        delta is not None
                        and delta <= self.MATCH_WINDOW_SECONDS
                        and self._frequency_compatible(records[cluster[0]], records[i])
                    ):
                        cluster.append(i)
                        continue
                    clusters.append(cluster)
                cluster = [i]
            if cluster:
                clusters.append(cluster)
            for cluster in clusters:
                if len(cluster) < 2 or any(near_qrz_only(records[i]) for i in cluster):
                    continue
                keeper = next((i for i in cluster if self._lotw_confirmed(records[i])), cluster[0])
                target = records[keeper]
                for i in cluster:
                    if i == keeper:
                        continue
                    duplicate = records[i]
                    for field, value in duplicate.items():
                        if field in IDENTITY_FIELDS or field.startswith("APP_QSOMGR_"):
                            continue
                        if self._empty(target.get(field)) and not self._empty(value):
                            target[field] = value
                    self._normalize_lotw_confirmation(target, duplicate)
                    delta = self._time_delta(target, duplicate)
                    target["APP_QSOMGR_LOTW_DUP_COLLAPSED"] = "Y"
                    target["APP_QSOMGR_LOTW_DUP_DELTA_SEC"] = str(delta)
                    conflicts.append({
                        "call": self._text(target.get("CALL")),
                        "date": self._text(target.get("QSO_DATE")),
                        "band": self._text(target.get("BAND")),
                        "mode": self._canonical_mode(target),
                        "field": "QSO_DUPLICATE",
                        "qrz": "",
                        "lotw": f"{self._text(target.get('TIME_ON'))} / {self._text(duplicate.get('TIME_ON'))}",
                        "resolution": "COLLAPSED_INTO_LOTW_QSO",
                        "winner": "lotw",
                        "severity": "warning",
                        "reason": (
                            "O mesmo QSO foi enviado ao LoTW mais de uma vez: mesmo indicativo/data/"
                            "banda/modo, frequência compatível e até 120 segundos de diferença."
                        ),
                    })
                    dropped.add(i)
                    self._sanitization["lotw_only_repeated_upload_collapsed"] += 1
        return [record for i, record in enumerate(records) if i not in dropped], len(dropped)

    def _near_qrz_only_check(self, merged: Sequence[Dict[str, Any]]) -> Callable[[Dict[str, Any]], bool]:
        """Returns a check for rows inside the match window of an unmatched QRZ QSO."""
        qrz_only = defaultdict(list)
        for record in merged:
            if self._text(record.get("APP_QSOMGR_SOURCES")).upper() == "QRZ":
                qrz_only[self._group_key(record)].append(record)

        def near_qrz_only(record: Dict[str, Any]) -> bool:
            for other in qrz_only.get(self._group_key(record), []):
                delta = self._time_delta(record, other)
                if delta is not None and delta <= self.MATCH_WINDOW_SECONDS:
                    return True
            return False

        return near_qrz_only

    def _exclude_unconfirmed_lotw_only(
        self, merged: Sequence[Dict[str, Any]], records: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Leaves out QSOs that exist only in LoTW and were never confirmed.

        LoTW never deletes a QSO, so one removed from QRZ would come back here
        and count as worked in award programs. Rows that may pair with an
        unmatched QRZ QSO stay: they are ambiguous and need review."""
        near_qrz_only = self._near_qrz_only_check(merged)
        kept: List[Dict[str, Any]] = []
        excluded: List[Dict[str, Any]] = []
        for record in records:
            if self._lotw_confirmed(record) or near_qrz_only(record):
                kept.append(record)
            else:
                excluded.append(record)
        return kept, excluded

    def _exclude_unreadable_calls(
        self, records: Sequence[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        kept: List[Dict[str, Any]] = []
        unreadable: List[Dict[str, Any]] = []
        for record in records:
            call = self._text(record.get("CALL")).upper()
            known = (call, self._zone_value(record.get("DXCC"))) in ULTIMATEAAC_UNREADABLE_CALLS
            (unreadable if known or W1AW_STATE_CALL.match(call) else kept).append(record)
        return kept, unreadable

    def _excluded_item(
        self,
        record: Dict[str, Any],
        reason: str = "QSO sem confirmação que só existe no LoTW; não foi incluído no Master.",
    ) -> Dict[str, Any]:
        return {
            "call": self._text(record.get("CALL")),
            "date": self._text(record.get("QSO_DATE")),
            "time": self._text(record.get("TIME_ON")),
            "band": self._text(record.get("BAND")),
            "mode": self._canonical_mode(record),
            "reason": reason,
        }

    def _apply_clublog_cq_zone(
        self,
        records: Sequence[Dict[str, Any]],
        clublog_records: Sequence[Dict[str, Any]],
        consensus: Dict[str, Dict[Tuple[str, ...], Dict[str, str]]],
        conflicts: List[Dict[str, Any]],
    ) -> None:
        """Uses the Club Log CQ zone where LoTW gave none (Club Log has no ITU zone).

        Club Log guesses the zone from the callsign, so it loses to the zone
        LoTW confirms for the grid: a QRZ zone that agrees with that stays, and
        an empty one is filled with it."""
        by_qso: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = defaultdict(list)
        for row in clublog_records:
            zone = self._zone_value(row.get("CQZ"))
            if zone.isdigit() and 1 <= int(zone) <= 40:
                by_qso[self._group_key(row)[:3]].append(row)

        for record in records:
            source = self._text(record.get("APP_QSOMGR_CQZ_SOURCE")).upper()
            if source not in {"", "NONE", "QRZ", "LOTW_INVALID"}:
                continue
            # Mode is ignored: Club Log may store another name for the same mode.
            options = []
            for row in by_qso.get(self._group_key(record)[:3], []):
                delta = self._time_delta(record, row)
                if delta is not None and delta <= self.MATCH_WINDOW_SECONDS:
                    options.append((delta, row))
            if not options:
                continue
            match = min(options, key=lambda item: item[0])[1]
            dxcc, club_dxcc = self._text(record.get("DXCC")), self._text(match.get("DXCC"))
            if dxcc and club_dxcc and self._zone_value(dxcc) != self._zone_value(club_dxcc):
                continue
            zone = self._zone_value(match.get("CQZ"))
            current = self._zone_value(record.get("CQZ"))
            if zone == current or zone == self._zone_value(record.get("APP_LOTW_CQZ_INVALID")):
                continue
            expected = self._lotw_cq_zone_for_location(record, consensus)
            if expected and expected != zone:
                if current == expected:
                    self._sanitization["cqz_clublog_rejected_by_lotw_consensus"] += 1
                    continue
                if not current:
                    record["CQZ"] = expected
                    record["APP_QSOMGR_CQZ_SOURCE"] = "LOTW_GEO_CONSENSUS"
                    self._sanitization["cqz_filled_by_lotw_geo_consensus"] += 1
                    continue
            if current:
                conflicts.append(self._record_conflict(
                    record, "CQZ", current, zone,
                    "LoTW sem CQZ para este QSO; usada a zona do Club Log no lugar da do QRZ.",
                    winner="clublog",
                ))
                self._sanitization["cqz_corrected_by_clublog"] += 1
            else:
                self._sanitization["cqz_filled_by_clublog"] += 1
            record["CQZ"] = zone
            record["APP_QSOMGR_CQZ_SOURCE"] = "CLUBLOG"

    def _drop_location_outside_grid(
        self, records: Sequence[Dict[str, Any]], conflicts: List[Dict[str, Any]]
    ) -> None:
        """Omits a home-address state (and fixes its CQ zone) when the grid is elsewhere.

        QRZ fills the state from the station's address, while the grid is what
        the station sent on the air. LoTW-confirmed QSOs are never touched."""
        for record in records:
            if self._lotw_confirmed(record):
                continue
            dxcc = self._zone_value(record.get("DXCC"))
            grid = self._text(record.get("GRIDSQUARE")).upper()
            if dxcc == DXCC_USA:
                states = states_of_grid6(grid) or STATES_BY_GRID4.get(grid[:4])
            elif dxcc in {DXCC_ALASKA, DXCC_HAWAII}:
                states = frozenset({"AK" if dxcc == DXCC_ALASKA else "HI"})
            elif dxcc == DXCC_PUERTO_RICO and not PUERTO_RICO_CALL.match(self._text(record.get("CALL")).upper()):
                states = frozenset()
            else:
                states = None
            if states is None:
                continue

            for field in ("STATE", "CNTY"):
                value = self._text(record.get(field))
                state = value.split(",")[0].strip().upper()
                if not state or state in states or (field == "CNTY" and dxcc == DXCC_PUERTO_RICO):
                    continue
                conflicts.append(self._record_conflict(
                    record, field, value, "",
                    f"Localização do endereço da estação não combina com o grid {grid or '(vazio)'} "
                    "ou com o país do QSO; campo omitido.",
                ))
                del record[field]
                self._sanitization[f"{field.lower()}_outside_grid_removed"] += 1

            if dxcc != DXCC_USA:
                continue
            source = self._text(record.get("APP_QSOMGR_CQZ_SOURCE")).upper()
            zone = self._zone_value(record.get("CQZ"))
            if not zone or source not in {"QRZ", "CLUBLOG"}:
                continue
            state = self._text(record.get("STATE")).upper()
            zones = {cq_zone_of_state(name) for name in ([state] if state else states)}
            if zone in zones:
                continue
            expected = zones.pop() if len(zones) == 1 else ""
            conflicts.append(self._record_conflict(
                record, "CQZ", zone, expected,
                f"Zona CQ não existe no grid {grid}; usada a do grid, ou omitida se ele cobre mais de uma.",
            ))
            self._sanitization["cqz_outside_grid_corrected"] += 1
            if expected:
                record["CQZ"] = expected
                record["APP_QSOMGR_CQZ_SOURCE"] = "GRID"
            else:
                del record["CQZ"]
                record["APP_QSOMGR_CQZ_SOURCE"] = "NONE"

    def _coarsen_grid_outside_confirmed_state(
        self, records: Sequence[Dict[str, Any]], conflicts: List[Dict[str, Any]]
    ) -> None:
        """Keeps the state LoTW confirms when the station's 6-character grid is in another one.

        Award programs take the state from a precise grid, so the confirmed
        state would be credited to a neighbour. The 4-character grid agrees with
        both. Where not even that holds, the grid is left out, unless it is the
        only QSO with that grid on the band."""
        on_band: Dict[Tuple[str, str], int] = defaultdict(int)
        for record in records:
            on_band[self._grid_band_key(record)] += 1
        for record in records:
            state = self._text(record.get("STATE")).upper()
            grid = self._text(record.get("GRIDSQUARE")).upper()
            if (
                not self._lotw_confirmed(record)
                or self._zone_value(record.get("DXCC")) != DXCC_USA
                or state not in US_STATES
            ):
                continue
            states = states_of_grid6(grid)
            if states is None or state in states:
                continue
            grid4, key = grid[:4], self._grid_band_key(record)
            fits = state_reaches_grid4(state, grid4) and (grid4, state) not in GRID4_WITHOUT_STATE
            if fits or on_band[key] < 2:
                record["GRIDSQUARE"] = grid4
                self._sanitization["grid_outside_confirmed_state_coarsened"] += 1
            else:
                del record["GRIDSQUARE"]
                on_band[key] -= 1
                self._sanitization["grid_outside_confirmed_state_removed"] += 1
            conflicts.append(self._record_conflict(
                record, "GRIDSQUARE", grid, self._text(record.get("GRIDSQUARE")),
                f"O LoTW confirma o estado {state}, mas o grid {grid} fica em {', '.join(sorted(states))}; "
                "grid reduzido a 4 caracteres, ou omitido, para manter o estado confirmado.",
            ))

    def _grid_band_key(self, record: Dict[str, Any]) -> Tuple[str, str]:
        return (
            self._text(record.get("GRIDSQUARE")).upper()[:4],
            self._text(record.get("BAND")).upper(),
        )

    def _drop_impossible_zones(
        self, records: Sequence[Dict[str, Any]], conflicts: List[Dict[str, Any]]
    ) -> None:
        """Omits zones the station declared in LoTW but that its grid rules out."""
        votes: Dict[Tuple[str, ...], Dict[str, set]] = defaultdict(lambda: defaultdict(set))
        for record in records:
            if not self._lotw_confirmed(record):
                continue
            for field in ZONE_FIELDS:
                zone, key = self._zone_value(record.get(field)), self._zone_place(field, record)
                if zone and key:
                    votes[key][zone].add(self._text(record.get("CALL")).upper())

        for record in records:
            grid = self._text(record.get("GRIDSQUARE")).upper()
            if len(grid) < 4:
                continue
            call = self._text(record.get("CALL")).upper()
            for field in ZONE_FIELDS:
                zone = self._zone_value(record.get(field))
                if not zone:
                    continue
                reason = ""
                if call.endswith("/MM"):
                    reason = "Estação embarcada: a zona é a do porto de origem, não a do grid"
                elif (
                    field == "CQZ" and zone == "2" and grid[1] <= "N"
                    and self._zone_value(record.get("DXCC")) == DXCC_CANADA
                ):
                    reason = "A zona CQ 2 só existe acima de 50 graus norte"
                else:
                    place = votes.get(self._zone_place(field, record), {})
                    others = {name: len(calls) for name, calls in place.items() if name != zone}
                    most = max(others.values(), default=0)
                    if most >= CONSENSUS_STATIONS and most >= CONSENSUS_STATIONS * len(place.get(zone, ())):
                        reason = f"As demais estações do grid {grid[:4]} confirmam outra zona no LoTW"
                if not reason:
                    continue
                conflicts.append(self._record_conflict(
                    record, field, zone, "", f"{reason}; campo omitido.",
                ))
                del record[field]
                record[f"APP_QSOMGR_{field}_SOURCE"] = "NONE"
                self._sanitization[f"impossible_{field.lower()}_removed"] += 1

    def _zone_place(self, field: str, record: Dict[str, Any]) -> Tuple[str, ...]:
        grid = self._text(record.get("GRIDSQUARE")).upper()
        dxcc = self._zone_value(record.get("DXCC"))
        if len(grid) < 4 or not dxcc:
            return ()
        # Zones follow state lines in the US and Canada.
        state = self._text(record.get("STATE")).upper() if dxcc in {DXCC_USA, DXCC_CANADA} else ""
        return () if dxcc in {DXCC_USA, DXCC_CANADA} and not state else (field, dxcc, grid[:4], state)

    def _lotw_cq_zone_for_location(
        self,
        record: Dict[str, Any],
        consensus: Dict[str, Dict[Tuple[str, ...], Dict[str, str]]],
    ) -> str:
        """CQ zone LoTW confirms for the station's grid, from precise to coarse evidence."""
        grid = self._text(record.get("GRIDSQUARE")).upper()
        dxcc = self._text(record.get("DXCC"))
        call = self._text(record.get("CALL")).upper()
        if len(grid) < 4 or not dxcc:
            return ""
        sizes = [size for size in (8, 6, 4) if len(grid) >= size]
        keys = [(f"call_grid{size}", (call, dxcc, grid[:size])) for size in sizes]
        keys += [(f"dxcc_grid{size}", (dxcc, grid[:size])) for size in sizes]
        for kind, key in keys:
            zone = consensus.get(kind, {}).get(key, {}).get("CQZ")
            if zone:
                return zone
        return ""

    @staticmethod
    def _lotw_confirmed(record: Dict[str, Any]) -> bool:
        return (
            str(record.get("QSL_RCVD") or "").strip().upper() == "Y"
            or str(record.get("APP_LOTW_2XQSL") or "").strip().upper() == "Y"
            or str(record.get("LOTW_QSL_RCVD") or "").strip().upper() == "Y"
        )

    @staticmethod
    def _same_grid_value(a: str, b: str) -> bool:
        left, right = str(a or "").strip().upper(), str(b or "").strip().upper()
        if not left or not right:
            return False
        return left == right or (len(left) >= 4 and len(right) >= 4 and left[:4] == right[:4])

    def _coverage_regressions(
        self, source_metrics: Dict[str, Dict[str, int]], master: Dict[str, int]
    ) -> List[Dict[str, Any]]:
        watched = [
            "callsigns", "dxcc", "grids4", "iota", "us_states_all",
            "ft8_10m_states", "ft8_12m_states", "ft8_15m_states",
            "ft4_10m_states", "ft4_12m_states", "ft4_15m_states",
        ]
        regressions = []
        for metric in watched:
            qrz = int(source_metrics["QRZ"].get(metric, 0))
            lotw = int(source_metrics["LOTW"].get(metric, 0))
            actual = int(master.get(metric, 0))
            expected = max(qrz, lotw)
            if actual < expected:
                severity = "warning" if metric == "grids4" else "critical"
                regressions.append({
                    "metric": metric,
                    "qrz": qrz,
                    "lotw": lotw,
                    "master": actual,
                    "expected_minimum": expected,
                    "severity": severity,
                    "reason": (
                        "Há grids conflitantes entre as fontes. O Master adotou a localização conservadora "
                        "sem duplicar o QSO; a diferença fica auditada, mas não bloqueia o arquivo."
                        if metric == "grids4"
                        else
                        "O Master ficou abaixo da melhor fonte nesta dimensão protegida; "
                        "a exportação certificada foi bloqueada."
                    ),
                })
        return regressions

    def _metrics(self, records: Iterable[Dict[str, Any]]) -> Dict[str, int]:
        calls, dxcc, grids4, iotas, states = set(), set(), set(), set(), set()
        per_band_mode = defaultdict(set)
        count = 0
        for record in records:
            count += 1
            call = self._text(record.get("CALL")).upper()
            if call:
                calls.add(call)
            entity = self._text(record.get("DXCC"))
            if entity:
                dxcc.add(entity)
            grid = self._text(record.get("GRIDSQUARE")).upper()
            if len(grid) >= 4:
                grids4.add(grid[:4])
            iota = self._text(record.get("IOTA")).upper()
            if iota:
                iotas.add(iota)
            state = self._text(record.get("STATE")).upper()
            if state in US_STATES:
                states.add(state)
                per_band_mode[(self._canonical_mode(record), self._text(record.get("BAND")).upper())].add(state)
        return {
            "records": count,
            "callsigns": len(calls),
            "dxcc": len(dxcc),
            "grids4": len(grids4),
            "iota": len(iotas),
            "us_states_all": len(states),
            "ft8_10m_states": len(per_band_mode[("FT8", "10M")]),
            "ft8_12m_states": len(per_band_mode[("FT8", "12M")]),
            "ft8_15m_states": len(per_band_mode[("FT8", "15M")]),
            "ft4_10m_states": len(per_band_mode[("FT4", "10M")]),
            "ft4_12m_states": len(per_band_mode[("FT4", "12M")]),
            "ft4_15m_states": len(per_band_mode[("FT4", "15M")]),
        }

    def _finalize_record(self, record: Dict[str, Any], conflicts: List[Dict[str, Any]]) -> None:
        """Makes one master record valid ADIF for importers such as UltimateAAC."""
        # Text: undo UTF-8 read as Latin-1, then write ASCII as ADI requires.
        for field in list(record):
            value = record[field]
            if not isinstance(value, str) or value.isascii():
                continue
            repaired = self._repair_mojibake(value)
            if field in ASCII_ONLY_AWARD_FIELDS:
                conflicts.append(self._record_conflict(
                    record, field, value, "",
                    "Valor com caracteres corrompidos ou fora do padrão ADIF; campo omitido "
                    "para não creditar uma localização errada. Corrija na origem.",
                ))
                del record[field]
                self._sanitization[f"corrupt_{field.lower()}_removed"] += 1
                continue
            if repaired != value:
                self._sanitization["text_encoding_repaired"] += 1
            record[field] = self._ascii(repaired)
            self._sanitization["text_transliterated_to_ascii"] += 1

        # MODE: ADIF MODE + SUBMODE pairs.
        mode = self._text(record.get("MODE")).upper()
        if mode in ADIF_MODE_MAP:
            adif_mode, submode = ADIF_MODE_MAP[mode]
            record["MODE"] = adif_mode
            if self._empty(record.get("SUBMODE")):
                record["SUBMODE"] = submode
            self._sanitization["mode_normalized_to_adif"] += 1
        elif mode == "DATA":
            self._sanitization["mode_data_without_adif_equivalent"] += 1

        # BAND is part of the QSO identity (and what LoTW confirmed); a
        # frequency outside it is the inconsistent value and is dropped.
        for band_field, freq_field in (("BAND", "FREQ"), ("BAND_RX", "FREQ_RX")):
            band = self._text(record.get(band_field)).upper()
            freq = record.get(freq_field)
            if band not in BAND_RANGES or self._empty(freq):
                continue
            try:
                mhz = float(freq)
            except (TypeError, ValueError):
                continue
            low, high = BAND_RANGES[band]
            if low <= mhz <= high:
                continue
            conflicts.append(self._record_conflict(
                record, freq_field, freq, "",
                f"Frequência {freq} MHz fora da banda {band}; a banda foi mantida e a "
                "frequência omitida. Corrija na origem.",
            ))
            del record[freq_field]
            self._sanitization["frequency_outside_band_removed"] += 1

        # QSL dates only with a matching status.
        for date_field, status_field, valid in QSL_DATE_RULES:
            if self._empty(record.get(date_field)):
                continue
            if self._text(record.get(status_field)).upper() not in valid:
                del record[date_field]
                self._sanitization[f"{date_field.lower()}_without_status_removed"] += 1

    def _record_conflict(
        self, record: Dict[str, Any], field: str, value: Any, resolution: Any, reason: str,
        winner: str = "sanitizer",
    ) -> Dict[str, Any]:
        return {
            "call": self._text(record.get("CALL")),
            "date": self._text(record.get("QSO_DATE")),
            "band": self._text(record.get("BAND")),
            "mode": self._canonical_mode(record),
            "field": field,
            "qrz": self._text(value) if "QRZ" in self._text(record.get("APP_QSOMGR_SOURCES")) else "",
            "lotw": "" if "QRZ" in self._text(record.get("APP_QSOMGR_SOURCES")) else self._text(value),
            "resolution": self._text(resolution),
            "winner": winner,
            "severity": "warning",
            "reason": reason,
        }

    @staticmethod
    def _repair_mojibake(value: str) -> str:
        """Reverses UTF-8 text that was decoded as Latin-1/CP1252, when it is
        exactly reversible. A multibyte character cut at the end is dropped."""
        text = value
        for _ in range(3):
            if not any(marker in text for marker in MOJIBAKE_MARKERS):
                break
            raw = None
            for codec in ("latin-1", "cp1252"):
                try:
                    raw = text.encode(codec)
                    break
                except UnicodeEncodeError:
                    continue
            if raw is None:
                break
            try:
                decoded = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                if exc.reason != "unexpected end of data" or exc.end != len(raw):
                    break
                try:
                    decoded = raw[: exc.start].decode("utf-8")
                except UnicodeDecodeError:
                    break
            if decoded == text:
                break
            text = decoded
        return text

    @staticmethod
    def _ascii(value: str) -> str:
        text = "".join(ASCII_FALLBACKS.get(ch, ch) for ch in value)
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return text.encode("ascii", "ignore").decode("ascii").strip()

    def _write_adif(self, records: Sequence[Dict[str, Any]]) -> str:
        header = (
            "<ADIF_VER:5>3.1.4\n"
            "<PROGRAMID:11>QSO-MANAGER\n"
            f"<PROGRAMVERSION:{len(__version__)}>{__version__}\n"
            "<COMMENT:65>Award-safe QRZ+LoTW master; read-only merge with audit guardrails\n"
            "<EOH>\n"
        )
        preferred = [
            "CALL", "QSO_DATE", "TIME_ON", "BAND", "FREQ", "MODE", "SUBMODE",
            "STATE", "CNTY", "COUNTRY", "DXCC", "GRIDSQUARE", "IOTA", "CQZ", "ITUZ",
            "PFX", "CONT", "QSL_RCVD", "QSLRDATE", "LOTW_QSL_RCVD", "LOTW_QSLRDATE",
            "EQSL_QSL_RCVD", "EQSL_QSLRDATE", "APP_QSOMGR_SOURCES", "APP_QSOMGR_MATCH",
        ]
        rows = [header]
        for record in records:
            keys = []
            seen = set()
            for key in preferred:
                if key in record and not self._empty(record[key]):
                    keys.append(key)
                    seen.add(key)
            for key in sorted(record):
                if key not in seen and not self._empty(record[key]):
                    keys.append(key)
            fields = []
            for key in keys:
                value = self._output_value(key, record[key])
                if value == "":
                    continue
                fields.append(f"<{key}:{len(value)}>{value}")
            rows.append("\n".join(fields) + "\n<EOR>\n")
        return "".join(rows)

    @staticmethod
    def _output_value(field: str, value: Any) -> str:
        text = str(value)
        if field == "QSO_DATE":
            return text.replace("-", "")
        if field in {"TIME_ON", "TIME_OFF"}:
            return text.replace(":", "")
        return text

    def _conflict(
        self, qrz: Dict[str, Any], lotw: Dict[str, Any], field: str, qv: Any, lv: Any,
        resolution: Any, winner: str, reason: str, severity: str = "warning"
    ) -> Dict[str, Any]:
        return {
            "call": self._text(qrz.get("CALL") or lotw.get("CALL")),
            "date": self._text(qrz.get("QSO_DATE") or lotw.get("QSO_DATE")),
            "band": self._text(qrz.get("BAND") or lotw.get("BAND")),
            "mode": self._canonical_mode(qrz or lotw),
            "field": field,
            "qrz": self._text(qv),
            "lotw": self._text(lv),
            "resolution": self._text(resolution),
            "winner": winner,
            "severity": severity,
            "reason": reason,
        }

    def _exact_key(self, record: Dict[str, Any]) -> Tuple[str, str, str, str, str]:
        return (*self._group_key(record), self._time_key(record))

    def _group_key(self, record: Dict[str, Any]) -> Tuple[str, str, str, str]:
        return (
            self._text(record.get("CALL")).upper(),
            self._text(record.get("QSO_DATE")),
            self._text(record.get("BAND")).upper(),
            self._canonical_mode(record),
        )

    def _time_key(self, record: Dict[str, Any]) -> str:
        return self._text(record.get("TIME_ON"))[:8]

    def _time_delta(self, a: Dict[str, Any], b: Dict[str, Any]) -> Optional[int]:
        ta, tb = self._seconds(a.get("TIME_ON")), self._seconds(b.get("TIME_ON"))
        if ta is None or tb is None:
            return None
        return abs(ta - tb)

    @staticmethod
    def _seconds(value: Any) -> Optional[int]:
        text = str(value or "").replace(":", "")
        if len(text) < 4 or not text[:4].isdigit():
            return None
        text = (text + "00")[:6]
        try:
            return int(text[:2]) * 3600 + int(text[2:4]) * 60 + int(text[4:6])
        except ValueError:
            return None

    @staticmethod
    def _frequency_compatible(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        av, bv = a.get("FREQ"), b.get("FREQ")
        if av in (None, "") or bv in (None, ""):
            return True
        try:
            return abs(float(av) - float(bv)) <= 0.020
        except (TypeError, ValueError):
            return True

    @staticmethod
    def _canonical_mode(record: Dict[str, Any]) -> str:
        sub = str(record.get("SUBMODE") or "").upper().strip()
        mode = str(record.get("MODE") or "").upper().strip()
        value = sub or mode
        return CANONICAL_MODE_ALIASES.get(value, value)

    @classmethod
    def _equivalent(cls, field: str, a: Any, b: Any) -> bool:
        if field == "FREQ":
            try:
                return abs(float(a) - float(b)) <= 0.0005
            except (TypeError, ValueError):
                pass
        if field in ZONE_FIELDS:
            return cls._zone_value(a) == cls._zone_value(b)
        return str(a).strip().upper() == str(b).strip().upper()

    @staticmethod
    def _zone_value(value: Any) -> str:
        text = "" if value is None else str(value).strip().upper()
        if text.isdigit():
            return str(int(text))
        return text

    @staticmethod
    def _empty(value: Any) -> bool:
        return value is None or str(value).strip() == ""

    @staticmethod
    def _text(value: Any) -> str:
        return "" if value is None else str(value).strip()

    def _sort_key(self, record: Dict[str, Any]) -> Tuple[str, str, str, str, str]:
        return (
            self._text(record.get("QSO_DATE")), self._time_key(record),
            self._text(record.get("CALL")).upper(), self._text(record.get("BAND")).upper(),
            self._canonical_mode(record),
        )
