"""Production QRZ Logbook adapter.

Release 5.0.5 deliberately goes back to the simplest forms documented by QRZ.
The primary full-sync request is ACTION=FETCH with OPTION=ALL only; ADIF and
ALL statuses are already the documented defaults. If that transaction cannot
be completed, the adapter falls back to QRZ's exact paging example:
MAX:250,AFTERLOGID:n. No TYPE:LOGIDS manifest or compound selector is required.
"""
from __future__ import annotations

import html
import re
import time
from typing import Any, Dict, Iterable, List, Tuple
from urllib.parse import parse_qs, unquote_plus

import httpx

from .cloud_logs import ADIFParser, CloudLogAdapter, CloudProviderError, record_to_adif
from ..core.version import __version__


class QRZAuthError(CloudProviderError):
    """The key was refused: every further request would fail as well."""


class QRZTransportError(CloudProviderError):
    """No usable answer. After an INSERT the remote result is unknown."""


class QRZVerificationError(CloudProviderError):
    """QRZ accepted the write, but the record read back is not the expected one."""


class QRZDuplicateError(QRZVerificationError):
    """REPLACE stored a second record and left the original one as it was."""

    def __init__(self, original: str, copy: str) -> None:
        super().__init__(
            f"O QRZ criou uma cópia (LOGID {copy}) em vez de atualizar o QSO original (LOGID {original})."
        )
        self.original, self.copy = original, copy


class QRZCloudAdapter(CloudLogAdapter):
    """QRZ Logbook API: STATUS validation, verified full-log download and
    exact fetch/replace/delete. The single QRZ adapter used everywhere."""

    provider = "QRZ"
    endpoint = "https://logbook.qrz.com/api"

    PAGE_SIZE = 250
    READ_ATTEMPTS = 3
    FETCH_BLOCK_SIZE = 50
    # None until the first block read; False when this QRZ does not answer them.
    block_reads: bool | None = None
    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
    GENERIC_UPDATE_FIELDS = {
        "COMMENT", "RST_SENT", "RST_RCVD", "GRIDSQUARE", "NAME", "QTH",
        "STATE", "CNTY", "COUNTRY", "IOTA", "CQZ", "ITUZ",
    }
    SAFE_REPLACE_FIELDS = GENERIC_UPDATE_FIELDS | {"EQSL_QSL_RCVD", "EQSL_QSLRDATE"}
    IDENTITY_FIELDS = (
        "CALL", "QSO_DATE", "TIME_ON", "BAND", "FREQ", "MODE", "SUBMODE",
        "STATION_CALLSIGN",
    )
    CONFIRMATION_FIELDS = (
        "QSL_SENT", "QSL_RCVD", "QSLSDATE", "QSLRDATE", "LOTW_QSL_SENT",
        "LOTW_QSL_RCVD", "LOTW_QSLSDATE", "LOTW_QSLRDATE", "EQSL_QSL_SENT",
        "EQSL_QSL_RCVD", "EQSL_QSLSDATE", "EQSL_QSLRDATE",
    )
    capabilities = {
        "read": True, "add": True, "update": True, "delete": True,
        "update_fields": sorted(GENERIC_UPDATE_FIELDS),
        "requires_external_id": True,
        "requires_snapshot_record": True,
        "write_mode": "official_exact_fetch_replace_delete",
        "max_batch": 500,
        "update_note": "Somente campos descritivos; identidade e confirmações são preservadas.",
    }

    @staticmethod
    def _access_help(action: str, original: str) -> str:
        return (
            f"QRZ recusou a operação {action.upper()} por autenticação/permissão. "
            "A Logbook API Key deve ser a chave do logbook correto. "
            f"Resposta do QRZ: {original}."
        )

    @staticmethod
    def _decode_adif(value: str) -> str:
        text = html.unescape(str(value or ""))
        for _ in range(3):
            if "<" in text:
                break
            if "%" not in text and "&lt;" not in text.lower():
                break
            decoded = html.unescape(unquote_plus(text))
            if decoded == text:
                break
            text = decoded
        return text

    @classmethod
    def _parse_response(cls, raw: str) -> Dict[str, str]:
        parsed = {
            key.upper(): values[-1]
            for key, values in parse_qs(raw, keep_blank_values=True).items()
        }

        # Some QRZ responses contain literal ADIF rather than a normal
        # application/x-www-form-urlencoded value. Prefer the raw ADIF slice
        # whenever it is present: parse_qs would otherwise turn a literal '+'
        # (for example RST +06) into a space and make a supposedly minimal
        # REPLACE rewrite unrelated fields.
        if re.search(r"(?:^|&)ADIF=", raw, flags=re.I):
            match = re.search(
                r"(?:^|&)ADIF=(.*?)(?=&(?:RESULT|REASON|LOGIDS?|COUNT|DATA)=|$)",
                raw,
                flags=re.I | re.S,
            )
            if match:
                parsed["ADIF"] = match.group(1)

        if "ADIF" in parsed:
            parsed["ADIF"] = cls._decode_adif(parsed["ADIF"])
        return parsed

    @staticmethod
    def _safe_option_label(option: str) -> str:
        option = str(option or "")
        if option.startswith("LOGIDS:"):
            return "LOGIDS:<lista>"
        return option[:180]

    def _post(self, action: str, **fields: Any) -> Dict[str, str]:
        raw_key = str(self.credentials.get("api_key") or "")
        key = "".join(raw_key.split())
        if not key:
            raise CloudProviderError("QRZ API Key is required")
        if key != raw_key:
            self.credentials = {**self.credentials, "api_key": key}

        action = action.upper()
        form = {"KEY": key, "ACTION": action}
        form.update({k: str(v) for k, v in fields.items() if v is not None})
        attempts = self.READ_ATTEMPTS if action in {"STATUS", "FETCH"} else 1
        response = None
        for attempt in range(1, attempts + 1):
            try:
                response = self.client.post(
                    self.endpoint,
                    data=form,
                    headers={"User-Agent": f"PU2BRU-QSO-Manager/{__version__} (PU2BRU)"},
                    timeout=180.0 if action == "FETCH" else 60.0,
                )
                if response.status_code not in self.RETRYABLE_STATUS_CODES:
                    response.raise_for_status()
                    break
                if attempt == attempts:
                    response.raise_for_status()
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                if attempt == attempts:
                    option = self._safe_option_label(form.get("OPTION", ""))
                    raise QRZTransportError(
                        f"QRZ {action} excedeu o tempo de resposta ou ficou indisponível"
                        + (f" (OPTION={option})" if option else "")
                    ) from exc
            except httpx.HTTPError as exc:
                raise QRZTransportError(f"Falha HTTP ao acessar QRZ {action}: {exc}") from exc

            # Bounded exponential backoff. Never used for INSERT because a
            # transport failure after submission has an ambiguous write result.
            time.sleep(min(0.25 * (2 ** (attempt - 1)), 1.0))

        if response is None:  # Defensive invariant; the loop always assigns it.
            raise CloudProviderError(f"QRZ {action} não retornou resposta")

        parsed = self._parse_response(response.text)
        result = parsed.get("RESULT", "").upper()
        if result in {"FAIL", "AUTH"}:
            reason = parsed.get("REASON") or f"QRZ returned {result}"
            lowered = reason.lower()
            if result == "AUTH" or any(
                token in lowered
                for token in ("invalid key", "access key", "unauthorized", "subscription", "privilege")
            ):
                raise QRZAuthError(self._access_help(action, reason))
            option = self._safe_option_label(form.get("OPTION", ""))
            raise CloudProviderError(
                f"QRZ {action} falhou"
                + (f" (OPTION={option})" if option else "")
                + f": {reason}"
            )
        return parsed

    @staticmethod
    def _status_count(data: Dict[str, str]) -> int:
        candidates = [data.get("COUNT", ""), data.get("QSOS", ""), data.get("DATA", "")]
        for text in candidates:
            match = re.search(r"(?:TOTAL(?:_QSO)?S?|QSOS?|COUNT)\s*[=:]\s*(\d+)", str(text), flags=re.I)
            if match:
                return int(match.group(1))
            if str(text).strip().isdigit():
                return int(str(text).strip())
        return 0

    @staticmethod
    def _response_count(data: Dict[str, str]) -> int:
        try:
            return int(str(data.get("COUNT") or "0").strip())
        except ValueError:
            return 0

    @staticmethod
    def _logids(data: Dict[str, str], page: Iterable[Dict[str, Any]] = ()) -> List[int]:
        ids: List[int] = []
        for row in page:
            raw = row.get("APP_QRZLOG_LOGID") or row.get("QSO_ID")
            try:
                value = int(str(raw))
            except (TypeError, ValueError):
                continue
            if value not in ids:
                ids.append(value)
        for token in str(data.get("LOGIDS") or "").split(","):
            try:
                value = int(token.strip())
            except ValueError:
                continue
            if value not in ids:
                ids.append(value)
        return ids

    def test_connection(self) -> Dict[str, Any]:
        data = self._post("STATUS")
        return {
            "ok": data.get("RESULT", "").upper() == "OK",
            "records": self._status_count(data),
            "status": "Chave e acesso ao logbook QRZ validados.",
        }

    _RAW_FIELD_RE = re.compile(r"<([^:>\s]+):(\d+)(?::[^>]*)?>", re.I)

    @classmethod
    def _single_record_raw(cls, adif: str) -> str:
        """Return exactly one raw ADIF record while preserving field bytes/order."""
        text = cls._decode_adif(adif)
        header = re.search(r"<EOH\s*>", text, flags=re.I)
        if header:
            text = text[header.end():]
        end = re.search(r"<EOR\s*>", text, flags=re.I)
        if not end:
            raise CloudProviderError("QRZ exact FETCH returned ADIF without <EOR>")
        record = text[:end.end()]
        tail = text[end.end():].strip()
        if re.search(r"<EOR\s*>", tail, flags=re.I):
            raise CloudProviderError("QRZ exact FETCH returned more than one ADIF record")
        return record

    @classmethod
    def _replace_raw_fields(cls, adif: str, changes: Dict[str, Any]) -> str:
        """Preserve the live QRZ ADIF byte-for-byte except selected fields.

        APP_QRZLOG_LOGID is intentionally omitted from the REPLACE payload
        because QRZ owns that identifier.
        """
        record = cls._single_record_raw(adif)
        eor = re.search(r"<EOR\s*>", record, flags=re.I)
        body = record[:eor.start()]
        drop = {"APP_QRZLOG_LOGID", *(str(k).upper() for k in changes)}
        out: List[str] = []
        pos = 0

        while True:
            match = cls._RAW_FIELD_RE.search(body, pos)
            if not match:
                out.append(body[pos:])
                break
            out.append(body[pos:match.start()])
            name = match.group(1).upper()
            size = int(match.group(2))
            value_end = match.end() + size
            if value_end > len(body):
                raise CloudProviderError(f"QRZ ADIF is truncated in field {name}")
            if name not in drop:
                out.append(body[match.start():value_end])
            pos = value_end

        for name, value in changes.items():
            if value is None:
                continue
            text = str(value)
            out.append(f"<{str(name).upper()}:{len(text)}>{text}")
        out.append("<EOR>")
        return "".join(out)

    def fetch_exact(self, logid: str) -> Dict[str, Any]:
        """Fetch one QRZ QSO by LOGID using the request proven against production."""
        target = str(logid or "").strip()
        if not target:
            raise CloudProviderError("QRZ LOGID is required for exact fetch")
        data = self._post("FETCH", OPTION=f"LOGIDS:{target},TYPE:ADIF")
        raw = self._single_record_raw(data.get("ADIF", ""))
        records, errors = ADIFParser().parse(raw)
        if len(records) != 1:
            detail = "; ".join(errors[:3])
            raise CloudProviderError(
                f"QRZ exact FETCH {target} returned {len(records)} records"
                + (f": {detail}" if detail else "")
            )
        record = records[0]
        live_id = str(record.get("APP_QRZLOG_LOGID") or record.get("QSO_ID") or "").strip()
        if live_id and live_id != target:
            raise CloudProviderError(f"QRZ exact FETCH returned LOGID {live_id}, expected {target}")
        return {"logid": live_id or target, "record": record, "raw_adif": raw}

    def _fetch_block(self, logids: List[str]) -> Dict[str, Dict[str, Any]]:
        """One FETCH for several LOGIDs; only records that are certain are returned."""
        data = self._post("FETCH", OPTION=f"LOGIDS:{'+'.join(logids)},TYPE:ADIF")
        text = self._decode_adif(data.get("ADIF", ""))
        header = re.search(r"<EOH\s*>", text, flags=re.I)
        if header:
            text = text[header.end():]
        wanted, found, repeated = set(logids), {}, set()
        for chunk in re.findall(r".*?<EOR\s*>", text, flags=re.I | re.S):
            raw = chunk.lstrip()
            records, _errors = ADIFParser().parse(raw)
            if len(records) != 1:
                continue
            live_id = str(records[0].get("APP_QRZLOG_LOGID") or "").strip()
            if live_id not in wanted:
                continue
            if live_id in found:
                repeated.add(live_id)
            found[live_id] = {"logid": live_id, "record": records[0], "raw_adif": raw}
        return {logid: row for logid, row in found.items() if logid not in repeated}

    def fetch_many(self, logids: Iterable[str], delay: float = 0.0) -> Dict[str, Dict[str, Any] | CloudProviderError]:
        """Fetch several QSOs with as few requests as possible.

        Every requested LOGID is a key of the answer: its record, or the error
        that prevented reading it. Whatever a block read does not return is
        read one by one, and if a whole block comes back useless the adapter
        stops trying blocks. Refused keys and lost connections are raised.
        """
        targets = list(dict.fromkeys(str(x or "").strip() for x in logids))
        out: Dict[str, Dict[str, Any] | CloudProviderError] = {}
        for start in range(0, len(targets), self.FETCH_BLOCK_SIZE):
            block = targets[start:start + self.FETCH_BLOCK_SIZE]
            found: Dict[str, Dict[str, Any]] = {}
            if len(block) > 1 and all(block) and self.block_reads is not False:
                try:
                    found = self._fetch_block(block)
                except (QRZAuthError, QRZTransportError):
                    raise
                except CloudProviderError:
                    found = {}
                self.block_reads = bool(found)
            for logid in block:
                if logid in found:
                    out[logid] = found[logid]
                    continue
                if delay and len(targets) > 1:
                    time.sleep(delay)
                try:
                    out[logid] = self.fetch_exact(logid)
                except (QRZAuthError, QRZTransportError):
                    raise
                except CloudProviderError as exc:
                    out[logid] = exc
        return out

    @staticmethod
    def confirmation_lost(before: Dict[str, Any], after: Dict[str, Any]) -> bool:
        """True when QRZ showed the QSO as confirmed (C) before, and no longer does.

        QRZ documents that REPLACE can overwrite a confirmed QSO with
        unconfirmed data, and the API cannot restore that status.
        """
        def confirmed(record: Dict[str, Any]) -> bool:
            return str(record.get("APP_QRZLOG_STATUS") or "").strip().upper() == "C"
        return confirmed(before) and not confirmed(after)

    def replace_exact_fields(
        self,
        logid: str,
        changes: Dict[str, Any],
        protected_fields: Iterable[str] = (),
        expected_fields: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Apply a minimal QRZ REPLACE and verify the exact live record afterwards.

        This method is deliberately narrower than a generic update API.  It is
        intended for audited maintenance flows such as eQSL confirmation sync.
        """
        normalized = self._safe_changes(changes)
        before = self.fetch_exact(logid)
        self._check_expected(before, expected_fields)
        new_logid = self._insert_replacement(before, normalized)
        try:
            after = self.fetch_exact(new_logid)
        except (QRZAuthError, QRZTransportError):
            raise
        except CloudProviderError as exc:
            raise QRZVerificationError(f"QRZ accepted the write but it could not be read back: {exc}") from exc
        self._check_not_copied([(before["logid"], new_logid)])
        return self._verify_replacement(before, after, normalized, protected_fields)

    def replace_block(
        self,
        items: Iterable[Dict[str, Any]],
        protected_fields: Iterable[str] = (),
        delay: float = 0.0,
    ) -> List[Dict[str, Any] | CloudProviderError | None]:
        """replace_exact_fields for several QSOs, with the reads done in blocks.

        Each item has logid, changes and expected_fields. The answer follows
        the same order: the verified result, the error of that QSO, or None
        when its write was not attempted because QRZ stopped answering.
        """
        rows = list(items)
        protected = tuple(protected_fields)
        if len({str(row["logid"]) for row in rows}) != len(rows):
            raise CloudProviderError("QRZ block replace received a repeated LOGID")
        out: List[Dict[str, Any] | CloudProviderError | None] = [None] * len(rows)
        if not rows:
            return out
        normalized = [self._safe_changes(row["changes"]) for row in rows]
        try:
            before = self.fetch_many((str(row["logid"]) for row in rows), delay=delay)
        except CloudProviderError as exc:
            out[0] = exc
            return out

        written: Dict[int, str] = {}
        for i, row in enumerate(rows):
            live = before[str(row["logid"]).strip()]
            try:
                if isinstance(live, CloudProviderError):
                    raise live
                self._check_expected(live, row.get("expected_fields"))
                written[i] = self._insert_replacement(live, normalized[i])
            except (QRZAuthError, QRZTransportError) as exc:
                out[i] = exc
                break
            except CloudProviderError as exc:
                out[i] = exc
                continue
            if delay:
                time.sleep(delay)

        if not written:
            return out
        try:
            after = self.fetch_many(written.values(), delay=delay)
            moved = {i: before[str(rows[i]["logid"]).strip()]["logid"] for i, new in written.items()
                     if new != before[str(rows[i]["logid"]).strip()]["logid"]}
            originals = self.fetch_many(moved.values(), delay=delay) if moved else {}
        except CloudProviderError as exc:
            # The writes were accepted, but nothing is known about the result.
            for i in written:
                out[i] = QRZVerificationError(f"QRZ accepted the write but it could not be read back: {exc}")
            return out
        for i, new_logid in written.items():
            read = after[new_logid]
            if isinstance(originals.get(moved.get(i)), dict):
                out[i] = QRZDuplicateError(moved[i], new_logid)
                continue
            try:
                if isinstance(read, CloudProviderError):
                    raise QRZVerificationError(f"QRZ accepted the write but it could not be read back: {read}")
                out[i] = self._verify_replacement(
                    before[str(rows[i]["logid"]).strip()], read, normalized[i], protected
                )
            except CloudProviderError as exc:
                out[i] = exc
        return out

    def _check_not_copied(self, pairs: Iterable[Tuple[str, str]]) -> None:
        """A changed LOGID is fine only when the original record is gone."""
        for original, new_logid in pairs:
            if original == new_logid:
                continue
            if isinstance(self.fetch_many([original])[original], dict):
                raise QRZDuplicateError(original, new_logid)

    def _safe_changes(self, changes: Dict[str, Any]) -> Dict[str, Any]:
        normalized = {str(k).upper(): v for k, v in dict(changes or {}).items()}
        if not normalized or not set(normalized).issubset(self.SAFE_REPLACE_FIELDS):
            raise CloudProviderError(
                "QRZ safe replace rejected unsupported fields: "
                + ", ".join(sorted(set(normalized) - self.SAFE_REPLACE_FIELDS))
            )
        return normalized

    @staticmethod
    def _check_expected(before: Dict[str, Any], expected_fields: Dict[str, Any] | None) -> None:
        changed = [
            str(name).upper()
            for name, expected in dict(expected_fields or {}).items()
            if str(before["record"].get(str(name).upper()) or "").strip().upper()
            != str(expected or "").strip().upper()
        ]
        if changed:
            raise CloudProviderError("QRZ live record changed before REPLACE: " + ", ".join(sorted(changed)))

    def _insert_replacement(self, before: Dict[str, Any], normalized: Dict[str, Any]) -> str:
        """Send one REPLACE and return the LOGID that must be read back."""
        payload = self._replace_raw_fields(before["raw_adif"], normalized)
        result = self._post("INSERT", OPTION="REPLACE", ADIF=payload)
        result_code = str(result.get("RESULT") or "").upper()
        result_count = str(result.get("COUNT") or "").strip()
        if result_code and result_code not in {"OK", "REPLACE"}:
            raise CloudProviderError(
                f"QRZ INSERT/REPLACE returned unexpected RESULT={result_code}"
            )
        if result_count not in {"", "1"}:
            raise CloudProviderError(
                f"QRZ INSERT/REPLACE returned unexpected COUNT={result_count}"
            )
        return str(result.get("LOGID") or before["logid"]).strip()

    def _verify_replacement(
        self,
        before: Dict[str, Any],
        after: Dict[str, Any],
        normalized: Dict[str, Any],
        protected_fields: Iterable[str],
    ) -> Dict[str, Any]:
        for name, expected in normalized.items():
            actual = after["record"].get(name)
            if str(actual or "").strip().upper() != str(expected or "").strip().upper():
                raise QRZVerificationError(
                    f"QRZ post-write verification failed for {name}: "
                    f"expected {expected!r}, got {actual!r}"
                )
        protected = [str(name).upper() for name in protected_fields]
        changed = [name for name in protected if after["record"].get(name) != before["record"].get(name)]
        if changed:
            raise QRZVerificationError(
                "QRZ changed protected fields during REPLACE: " + ", ".join(sorted(changed))
            )
        return {
            "ok": True,
            "logid_before": before["logid"],
            "logid_after": after["logid"],
            "before": before["record"],
            "after": after["record"],
            "changes": normalized,
            "protected_fields": protected,
            "confirmation_lost": self.confirmation_lost(before["record"], after["record"]),
        }

    @staticmethod
    def _compare_value(name: str, value: Any) -> str:
        text = str(value or "").strip().upper()
        if name in {"QSO_DATE", "QSLRDATE", "QSLSDATE"}:
            return text.replace("-", "").replace("/", "")
        if name in {"TIME_ON", "TIME_OFF"}:
            return text.replace(":", "")[:6]
        return text

    def _verify_snapshot_identity(self, live: Dict[str, Any], snapshot: Dict[str, Any]) -> None:
        mismatches = []
        for field in self.IDENTITY_FIELDS:
            if snapshot.get(field) in (None, ""):
                continue
            if self._compare_value(field, live.get(field)) != self._compare_value(field, snapshot.get(field)):
                mismatches.append(field)
        if mismatches:
            raise CloudProviderError(
                "QRZ live record no longer matches the approved snapshot: " + ", ".join(mismatches)
            )

    def update_qso(
        self,
        external_id: str,
        changes: Dict[str, Any],
        record: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        if not external_id:
            raise CloudProviderError("QRZ LOGID is required for update")
        if not record:
            raise CloudProviderError("QRZ update requires the approved snapshot record")
        normalized = {str(k).upper(): v for k, v in dict(changes or {}).items()}
        unsupported = sorted(set(normalized) - self.GENERIC_UPDATE_FIELDS)
        if not normalized:
            raise CloudProviderError("No QRZ fields supplied for update")
        if unsupported:
            raise CloudProviderError(
                "QRZ managed update does not allow identity/confirmation fields: " + ", ".join(unsupported)
            )
        live = self.fetch_exact(external_id)
        self._verify_snapshot_identity(live["record"], record)
        expected = {
            field: record.get(field)
            for field in self.IDENTITY_FIELDS
            if record.get(field) not in (None, "")
        }
        protected = tuple(dict.fromkeys((*self.IDENTITY_FIELDS, *self.CONFIRMATION_FIELDS)))
        return self.replace_exact_fields(
            external_id,
            normalized,
            protected_fields=protected,
            expected_fields=expected,
        )

    def delete_qso(
        self,
        external_id: str,
        record: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        if not external_id:
            raise CloudProviderError("QRZ LOGID is required for delete")
        if not record:
            raise CloudProviderError("QRZ delete requires the approved snapshot record")
        before = self.fetch_exact(external_id)
        self._verify_snapshot_identity(before["record"], record)
        result = self._post("DELETE", LOGIDS=str(external_id))
        code = str(result.get("RESULT") or "").upper()
        count = str(result.get("COUNT") or "").strip()
        if code != "OK" or count not in {"", "1"}:
            raise CloudProviderError(
                f"QRZ DELETE was not confirmed (RESULT={code or '?'}, COUNT={count or '?'})"
            )
        return {
            "ok": True,
            "status": "deleted",
            "external_id": str(external_id),
            "count": int(count or "1"),
            "before": before["record"],
        }

    def _parse_page(self, data: Dict[str, str]) -> Tuple[List[Dict[str, Any]], List[str]]:
        adif = self._decode_adif(data.get("ADIF", ""))
        return ADIFParser().parse(adif)

    def _download_direct(self, expected: int) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        # This is the canonical full-book request in the QRZ documentation.
        # TYPE defaults to ADIF and STATUS defaults to ALL, so do not add any
        # extra selector that a particular QRZ deployment might reject.
        data = self._post("FETCH", OPTION="ALL")
        records, errors = self._parse_page(data)
        if errors and not records:
            raise CloudProviderError("QRZ retornou ADIF inválido no FETCH ALL: " + "; ".join(errors[:3]))

        response_count = self._response_count(data)
        if response_count and len(records) != response_count:
            raise CloudProviderError(
                f"FETCH ALL incompleto: QRZ informou COUNT={response_count}, mas foram lidos {len(records)} QSOs."
            )
        if expected and len(records) != expected:
            raise CloudProviderError(
                f"FETCH ALL retornou {len(records)} QSOs, mas STATUS informa {expected}."
            )
        return records, {
            "coverage": "API_FULL_SYNC",
            "strategy": "DIRECT_ALL",
            "remote_status_count": expected,
            "response_count": response_count,
        }

    def _download_paged(self, expected: int) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        records: List[Dict[str, Any]] = []
        after_logid = 0
        pages = 0
        seen_pages = set()

        while True:
            option = f"MAX:{self.PAGE_SIZE},AFTERLOGID:{after_logid}"
            data = self._post("FETCH", OPTION=option)
            page, errors = self._parse_page(data)
            if errors and not page:
                raise CloudProviderError(
                    f"QRZ retornou ADIF inválido na página {pages + 1}: " + "; ".join(errors[:3])
                )

            ids = self._logids(data, page)
            signature = (tuple(ids[:3]), tuple(ids[-3:]), len(page))
            if signature in seen_pages and page:
                raise CloudProviderError(
                    f"QRZ repetiu a mesma página na paginação (AFTERLOGID={after_logid})."
                )
            seen_pages.add(signature)

            if not page:
                break

            records.extend(page)
            pages += 1

            if len(page) < self.PAGE_SIZE:
                break
            if not ids:
                raise CloudProviderError(
                    f"QRZ retornou {len(page)} QSOs na página {pages}, mas não forneceu LOGIDS para continuar."
                )

            next_after = max(ids) + 1
            if next_after <= after_logid:
                raise CloudProviderError(
                    f"QRZ não avançou a paginação: AFTERLOGID={after_logid}, maior LOGID recebido={max(ids)}."
                )
            after_logid = next_after

            if expected and len(records) >= expected:
                break
            if pages > 10000:
                raise CloudProviderError("QRZ paging safety limit reached")

        if expected and len(records) != expected:
            raise CloudProviderError(
                f"Paginação QRZ retornou {len(records)} QSOs, mas STATUS informa {expected}."
            )
        return records, {
            "coverage": "API_FULL_SYNC",
            "strategy": "PAGED_MINIMAL",
            "pages": pages,
            "page_size": self.PAGE_SIZE,
            "remote_status_count": expected,
        }

    def _download_verified(self, expected: int) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        direct_error = None
        try:
            return self._download_direct(expected)
        except CloudProviderError as exc:
            direct_error = str(exc)

        try:
            records, metadata = self._download_paged(expected)
            metadata["direct_all_error"] = direct_error
            return records, metadata
        except CloudProviderError as paged_error:
            raise CloudProviderError(
                f"QRZ está conectado e STATUS informa {expected} QSOs, mas as duas formas oficiais de leitura falharam. "
                f"FETCH ALL: {direct_error} | PAGINAÇÃO: {paged_error}. "
                "O snapshot anterior foi preservado; não é necessário recadastrar a chave."
            ) from paged_error

    def fetch_all(self) -> Dict[str, Any]:
        status_before = self._post("STATUS")
        expected_before = self._status_count(status_before)
        records, metadata = self._download_verified(expected_before)

        status_after = self._post("STATUS")
        expected_after = self._status_count(status_after) or expected_before
        if expected_after != expected_before:
            # The book changed while downloading. Retry once against the new
            # authoritative count instead of saving an ambiguous snapshot.
            records, metadata = self._download_verified(expected_after)
            metadata["retried_after_remote_change"] = True
            status_after = self._post("STATUS")
            expected_after = self._status_count(status_after) or expected_after

        if expected_after > 0 and not records:
            raise CloudProviderError(
                f"QRZ informa {expected_after} QSOs no logbook, mas o download retornou 0. "
                "O snapshot anterior foi preservado."
            )
        if expected_after and len(records) != expected_after:
            raise CloudProviderError(
                f"Download QRZ incompleto: o QRZ informa {expected_after} QSOs, "
                f"mas foram baixados {len(records)}. O snapshot anterior foi preservado."
            )

        metadata["remote_status_count"] = expected_after
        metadata["verified_record_count"] = len(records)
        return {"records": records, "metadata": metadata}

    def fetch_logids(self, logids: Iterable[str]) -> Dict[str, Any]:
        ids = [str(x).strip() for x in logids if str(x).strip()]
        if not ids:
            return {"records": [], "verified": False}
        option = "LOGIDS:" + "+".join(ids) + ",TYPE:ADIF,STATUS:ALL"
        data = self._post("FETCH", OPTION=option)
        records, errors = ADIFParser().parse(data.get("ADIF", ""))
        returned = {str(r.get("APP_QRZLOG_LOGID") or r.get("QSO_ID") or "") for r in records}
        return {"records": records, "verified": all(i in returned for i in ids), "errors": errors[:10]}

    def add_qso(self, record: Dict[str, Any]) -> Dict[str, Any]:
        # Deliberately no OPTION=REPLACE: QRZ warns REPLACE can overwrite confirmations.
        data = self._post("INSERT", ADIF=record_to_adif(record))
        if data.get("RESULT", "").upper() != "OK":
            raise CloudProviderError(data.get("REASON") or "QRZ did not insert the QSO")
        return {"ok": True, "external_id": data.get("LOGID"), "result": data.get("RESULT")}
