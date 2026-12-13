"""Cloud logbook adapters for QRZ, WRL, Club Log and eQSL.

All credentials stay in the Python backend. Downloads are read-only; mutating
operations are deliberately small, explicit and provider-capability aware.
"""
from __future__ import annotations

import html
import re
import time
from abc import ABC, abstractmethod
from datetime import datetime, UTC
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import parse_qs, urljoin

import httpx

from ..adif.parser import ADIFParser
from ..core.version import __version__


class CloudProviderError(RuntimeError):
    pass


def _adif_field(name: str, value: Any) -> str:
    if value is None or value == "":
        return ""
    text = str(value)
    upper = name.upper()
    if upper in {"QSO_DATE", "QSLRDATE", "QSLSDATE"}:
        text = text.replace("-", "")
    if upper in {"TIME_ON", "TIME_OFF"}:
        text = text.replace(":", "")
    return f"<{name}:{len(text)}>{text}"


def record_to_adif(record: Dict[str, Any]) -> str:
    preferred = [
        "CALL", "QSO_DATE", "TIME_ON", "TIME_OFF", "BAND", "FREQ", "MODE", "SUBMODE",
        "RST_SENT", "RST_RCVD", "GRIDSQUARE", "STATE", "CNTY", "COUNTRY", "DXCC", "CQZ",
        "ITUZ", "CONT", "IOTA", "COMMENT", "NAME", "QTH", "STATION_CALLSIGN", "MY_GRIDSQUARE",
    ]
    fields: List[str] = []
    emitted = set()
    for key in preferred:
        if key in record:
            fields.append(_adif_field(key, record.get(key)))
            emitted.add(key)
    for key, value in record.items():
        key = str(key).upper()
        if key in emitted or key.startswith("_"):
            continue
        if value is None or isinstance(value, (dict, list, tuple)):
            continue
        fields.append(_adif_field(key, value))
    return "".join(fields) + "<EOR>"


def records_to_adif(records: Iterable[Dict[str, Any]], program_id: str = "PU2BRU-QSO-Manager") -> str:
    header = _adif_field("ADIF_VER", "3.1.4") + _adif_field("PROGRAMID", program_id) + "<EOH>\n"
    return header + "\n".join(record_to_adif(row) for row in records)


class CloudLogAdapter(ABC):
    provider: str
    capabilities: Dict[str, Any]

    def __init__(self, credentials: Dict[str, Any], client: Optional[httpx.Client] = None) -> None:
        self.credentials = credentials
        self.client = client or self._build_client()
        self._owns_client = client is None

    @staticmethod
    def _build_client() -> httpx.Client:
        """Create the shared HTTP client without failing on an unsupported host proxy.

        HTTPX 0.26 accepts ``socks5`` but some launchers expose ``socks5h`` in
        the process environment.  Prefer the configured environment in normal
        installations and fail over to a direct client only for this specific
        incompatibility.  Credentials and proxy URLs are never included in the
        resulting error path.
        """
        limits = httpx.Limits(max_keepalive_connections=16, max_connections=24)
        try:
            return httpx.Client(timeout=60.0, follow_redirects=True, limits=limits)
        except (ValueError, ImportError) as exc:
            if not any(token in str(exc) for token in ("Unknown scheme for proxy URL", "SOCKS proxy", "socksio")):
                raise
            return httpx.Client(timeout=60.0, follow_redirects=True, trust_env=False, limits=limits)

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    @abstractmethod
    def test_connection(self) -> Dict[str, Any]: ...

    @abstractmethod
    def fetch_all(self) -> Dict[str, Any]: ...

    def add_qso(self, record: Dict[str, Any]) -> Dict[str, Any]:
        raise CloudProviderError(f"{self.provider} does not support add through this adapter")

    def update_qso(
        self,
        external_id: str,
        changes: Dict[str, Any],
        record: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise CloudProviderError(f"{self.provider} does not support update through this adapter")

    def delete_qso(self, external_id: str, record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        raise CloudProviderError(f"{self.provider} does not support delete through this adapter")


class QRZCloudAdapter(CloudLogAdapter):
    provider = "QRZ"
    endpoint = "https://logbook.qrz.com/api"
    capabilities = {"read": True, "add": True, "update": False, "delete": False}

    def _post(self, action: str, **fields: Any) -> Dict[str, str]:
        key = str(self.credentials.get("api_key") or "").strip()
        if not key:
            raise CloudProviderError("QRZ API Key is required")
        data = {"KEY": key, "ACTION": action.upper()}
        data.update({k: str(v) for k, v in fields.items() if v is not None})
        response = self.client.post(
            self.endpoint,
            data=data,
            headers={"User-Agent": f"PU2BRU-QSO-Manager/{__version__} (PU2BRU)"},
        )
        response.raise_for_status()
        parsed = {k.upper(): values[-1] for k, values in parse_qs(response.text, keep_blank_values=True).items()}
        result = parsed.get("RESULT", "").upper()
        if result in {"FAIL", "AUTH"}:
            raise CloudProviderError(parsed.get("REASON") or f"QRZ returned {result}")
        return parsed

    def test_connection(self) -> Dict[str, Any]:
        data = self._post("STATUS")
        return {"ok": data.get("RESULT", "").upper() == "OK", "status": data.get("DATA", "")}

    def fetch_all(self) -> Dict[str, Any]:
        parser = ADIFParser()
        records: List[Dict[str, Any]] = []
        after_logid = 0
        pages = 0
        while True:
            option = f"MAX:250,AFTERLOGID:{after_logid},TYPE:ADIF,STATUS:ALL"
            data = self._post("FETCH", OPTION=option)
            adif = data.get("ADIF", "")
            page, errors = parser.parse(adif)
            if errors and not page:
                raise CloudProviderError("QRZ returned invalid ADIF: " + "; ".join(errors[:3]))
            records.extend(page)
            pages += 1
            if len(page) < 250:
                break
            logids: List[int] = []
            for row in page:
                raw = row.get("APP_QRZLOG_LOGID") or row.get("QSO_ID")
                try:
                    logids.append(int(str(raw)))
                except (TypeError, ValueError):
                    pass
            if not logids:
                for token in (data.get("LOGIDS") or "").split(","):
                    try:
                        logids.append(int(token.strip()))
                    except ValueError:
                        pass
            if not logids:
                raise CloudProviderError("QRZ paging could not identify the last LOGID")
            next_after = max(logids) + 1
            if next_after <= after_logid:
                raise CloudProviderError("QRZ paging did not advance")
            after_logid = next_after
            if pages > 10000:
                raise CloudProviderError("QRZ paging safety limit reached")
        return {"records": records, "metadata": {"pages": pages, "coverage": "API_FULL_SYNC"}}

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


class WRLCloudAdapter(CloudLogAdapter):
    provider = "WRL"
    base_url = "https://api.worldradioleague.com"
    capabilities = {
        "read": True, "add": True, "update": True, "delete": True,
        "update_fields": [
            "CALL", "FREQ", "BAND", "MODE", "SUBMODE", "RST_SENT", "RST_RCVD",
            "COMMENT", "STATION_CALLSIGN", "MY_GRIDSQUARE", "NAME", "GRIDSQUARE",
            "QTH", "STATE", "OPERATOR",
        ],
        "requires_external_id": True,
        "write_mode": "official_rest_crud",
        "max_batch": 10000,
    }

    def _headers(self) -> Dict[str, str]:
        cached = getattr(self, "_cached_headers", None)
        if cached is not None:
            return cached
        key = str(self.credentials.get("api_key") or "").strip()
        if not key:
            raise CloudProviderError("WRL Developer API Key is required")
        cached = {"Authorization": f"Bearer {key}", "User-Agent": f"PU2BRU-QSO-Manager/{__version__}"}
        self._cached_headers = cached
        return cached

    def _rate_gate(self) -> tuple[Any, float]:
        import threading
        lock = getattr(self, "_rl_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._rl_lock = lock
            self._rl_until = 0.0
        return lock, float(getattr(self, "_rl_until", 0.0))

    def _wait_rate_gate(self) -> None:
        lock, until = self._rate_gate()
        wait = until - time.monotonic()
        if wait > 0:
            time.sleep(wait)

    def _trip_rate_gate(self, delay: float) -> None:
        lock, _ = self._rate_gate()
        target = time.monotonic() + delay
        with lock:
            if target > float(getattr(self, "_rl_until", 0.0)):
                self._rl_until = target

    def _request(self, method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
        # Read requests can retry safely. Never replay POST/PATCH/DELETE automatically.
        attempts = 8 if method.upper() == "GET" else 1
        headers = self._headers()
        for attempt in range(attempts):
            if method.upper() == "GET":
                self._wait_rate_gate()
            try:
                response = self.client.request(method, self.base_url + path, headers=headers, **kwargs)
            except (httpx.TimeoutException, httpx.TransportError):
                if attempt + 1 >= attempts:
                    raise
                time.sleep(min(2 ** attempt, 8))
                continue
            if response.status_code in {429, 500, 502, 503, 504} and attempt + 1 < attempts:
                retry_after = response.headers.get("Retry-After", "")
                try:
                    delay = min(max(float(retry_after), 0.25), 90.0)
                except ValueError:
                    delay = min(2 ** attempt, 8)
                if response.status_code == 429:
                    # Pause all parallel workers together until the WRL window resets.
                    self._trip_rate_gate(delay + 0.2)
                else:
                    time.sleep(delay)
                continue
            if response.status_code == 429:
                raise CloudProviderError("WRL rate limit reached; retry after " + response.headers.get("Retry-After", "?") + " seconds")
            remaining_hdr = response.headers.get("X-RateLimit-Remaining")
            if remaining_hdr is not None:
                try:
                    if int(remaining_hdr) < 4:
                        self._trip_rate_gate(0.5)
                except ValueError:
                    pass
            if response.status_code == 204 or not response.content:
                payload = {"data": None, "meta": {}, "error": None}
            else:
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise CloudProviderError(f"WRL returned non-JSON response ({response.status_code})") from exc
            if not response.is_success or payload.get("error"):
                err = payload.get("error") or {}
                message = err.get("message") if isinstance(err, dict) else str(err)
                if method.upper() == "GET" and path == "/v1/contacts" and response.status_code in (400, 422):
                    raise CloudProviderError("WRL_PAGE_SIZE_UNSUPPORTED: " + (message or str(response.status_code)))
                raise CloudProviderError(message or f"WRL HTTP {response.status_code}")
            return payload
        raise CloudProviderError("WRL request retry budget exceeded")

    def test_connection(self) -> Dict[str, Any]:
        payload = self._request("GET", "/v1/me")
        return {"ok": True, "account": payload.get("data") or {}}

    @staticmethod
    def _band(value: Any) -> Optional[str]:
        if value is None or value == "":
            return None
        text = str(value).strip().lower()
        if text.endswith("m") or text.endswith("cm"):
            return text
        try:
            n = float(value)
        except (TypeError, ValueError):
            return text
        if n >= 1:
            return f"{n:g}m"
        return f"{n * 100:g}cm"

    @staticmethod
    def _to_record(contact: Dict[str, Any]) -> Dict[str, Any]:
        stamp = str(contact.get("timestamp") or "")
        qso_date = time_on = None
        if stamp:
            # Fast-path standard UTC ISO-8601 (e.g. 2026-11-09T12:00:00Z or .000Z)
            if (
                len(stamp) >= 20
                and stamp[-1] == "Z"
                and stamp[4] == "-"
                and stamp[7] == "-"
                and stamp[10] == "T"
                and stamp[13] == ":"
                and stamp[16] == ":"
            ):
                qso_date = stamp[:10]
                time_on = stamp[11:19]
            else:
                try:
                    dt = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(UTC)
                    qso_date = dt.strftime("%Y-%m-%d")
                    time_on = dt.strftime("%H:%M:%S")
                except ValueError:
                    pass
        record: Dict[str, Any] = {
            "CALL": contact.get("call"), "QSO_DATE": qso_date, "TIME_ON": time_on,
            "FREQ": contact.get("freq"), "BAND": WRLCloudAdapter._band(contact.get("band")),
            "MODE": contact.get("mode"), "RST_SENT": contact.get("rstSent"), "RST_RCVD": contact.get("rstRcvd"),
            "GRIDSQUARE": contact.get("gridsquare"), "STATE": contact.get("state"),
            "COMMENT": contact.get("notes"), "NAME": contact.get("name"), "QTH": contact.get("qth"),
            "STATION_CALLSIGN": contact.get("stationCallsign"), "MY_GRIDSQUARE": contact.get("myGridsquare"),
            "APP_WRL_ID": contact.get("id"), "APP_WRL_LOGBOOK_ID": contact.get("logbookId"),
        }
        return {k: v for k, v in record.items() if v is not None and v != ""}

    @staticmethod
    def _record_dt(record: Dict[str, Any]) -> Optional[datetime]:
        d = record.get("QSO_DATE")
        t = record.get("TIME_ON") or "00:00:00"
        if not d:
            return None
        try:
            return datetime.fromisoformat(f"{d}T{t}+00:00")
        except ValueError:
            return None

    def _fetch_window(
        self,
        *,
        page_size: int,
        since: Optional[str] = None,
        until: Optional[str] = None,
        on_page=None,
    ) -> tuple[List[Dict[str, Any]], int]:
        records: List[Dict[str, Any]] = []
        cursor: Optional[str] = None
        seen_cursors = set()
        pages = 0
        requested_logbook = self.credentials.get("logbook_id")
        while True:
            params: Dict[str, Any] = {"limit": page_size}
            if cursor:
                params["cursor"] = cursor
            if requested_logbook:
                params["logbookId"] = requested_logbook
            if since:
                params["since"] = since
            if until:
                params["until"] = until
            payload = self._request("GET", "/v1/contacts", params=params)
            contacts = payload.get("data") or []
            if not isinstance(contacts, list):
                raise CloudProviderError("WRL contacts endpoint returned an invalid data collection")
            page_records = [self._to_record(c) for c in contacts]
            records.extend(page_records)
            pages += 1
            if on_page is not None:
                on_page(len(page_records))
            next_cursor = (payload.get("meta") or {}).get("nextCursor")
            if not next_cursor:
                break
            if next_cursor == cursor or next_cursor in seen_cursors:
                raise CloudProviderError("WRL pagination repeated a cursor; previous snapshot was preserved")
            seen_cursors.add(next_cursor)
            cursor = next_cursor
            if pages > 10000:
                raise CloudProviderError("WRL paging safety limit reached")
        return records, pages

    def _fetch_pages(
        self,
        *,
        progress_callback=None,
        prev_by_id: Optional[Dict[str, Dict[str, Any]]] = None,
        overlap_threshold: int = 50,
        since: Optional[str] = None,
        allow_parallel: bool = False,
    ) -> Dict[str, Any]:
        # Cursor pagination must remain sequential within a window, but full syncs can
        # partition historical time ranges across parallel workers using `since`/`until`.
        from concurrent.futures import ThreadPoolExecutor, as_completed
        from datetime import timedelta
        import threading

        records: List[Dict[str, Any]] = []
        cursor: Optional[str] = None
        seen_cursors = set()
        pages = 0
        started = time.monotonic()
        requested_logbook = self.credentials.get("logbook_id")
        page_size = 250  # Negotiate on first page, fall back to 100 on 400/422.
        incremental_active = bool(prev_by_id)
        consecutive_unchanged = 0
        last_stamp: Optional[str] = None
        stopped_early = False
        remote_deletion_detected = False

        while True:
            params: Dict[str, Any] = {"limit": page_size}
            if cursor:
                params["cursor"] = cursor
            if requested_logbook:
                params["logbookId"] = requested_logbook
            if since:
                params["since"] = since
            try:
                payload = self._request("GET", "/v1/contacts", params=params)
            except CloudProviderError as exc:
                if pages == 0 and page_size != 100 and "WRL_PAGE_SIZE_UNSUPPORTED" in str(exc):
                    page_size = 100
                    continue
                raise
            contacts = payload.get("data") or []
            if not isinstance(contacts, list):
                raise CloudProviderError("WRL contacts endpoint returned an invalid data collection")
            meta = payload.get("meta") or {}
            if incremental_active:
                remote_total = meta.get("total") or meta.get("totalCount") or meta.get("count")
                if isinstance(remote_total, int) and remote_total < len(prev_by_id or {}):
                    # Remote deletions detected; fall back to full sync so deleted records are removed.
                    incremental_active = False
                    remote_deletion_detected = True

            page_records: List[Dict[str, Any]] = []
            for c in contacts:
                rec = self._to_record(c)
                page_records.append(rec)
                if incremental_active:
                    stamp = f"{rec.get('QSO_DATE') or ''}T{rec.get('TIME_ON') or ''}"
                    if last_stamp and stamp > last_stamp:
                        # Not reverse-chronological; disable early stop to avoid missing records.
                        incremental_active = False
                    last_stamp = stamp
                    wrl_id = rec.get("APP_WRL_ID")
                    prev_rec = prev_by_id.get(wrl_id) if wrl_id else None
                    if prev_rec is not None and prev_rec == rec:
                        consecutive_unchanged += 1
                    else:
                        consecutive_unchanged = 0

            records.extend(page_records)
            pages += 1
            if progress_callback is not None:
                progress_callback(pages, len(records), round(time.monotonic() - started, 2))
            next_cursor = meta.get("nextCursor")
            if not next_cursor:
                break
            if incremental_active and consecutive_unchanged >= overlap_threshold:
                stopped_early = True
                break

            # Parallelize remaining history when doing a full sync on a real multi-page log.
            if (
                allow_parallel
                and pages == 1
                and not since
                and not incremental_active
                and len(page_records) >= page_size
            ):
                newest_dt = self._record_dt(page_records[0])
                oldest_dt = self._record_dt(page_records[-1])
                if newest_dt is not None and oldest_dt is not None and newest_dt >= oldest_dt:
                    page1_span = max(timedelta(hours=4), newest_dt - oldest_dt)
                    w1 = max(timedelta(days=1), min(timedelta(days=14), page1_span * 4))
                    offsets = [w1, w1 * 2.5, w1 * 5]
                    for days in (15, 30, 50, 75, 110, 150, 200, 270, 365, 480, 620, 800, 1050, 1400, 1825, 2555, 3650):
                        td = timedelta(days=days)
                        if td > offsets[-1] * 1.2:
                            offsets.append(td)
                    windows: List[tuple[Optional[str], Optional[str]]] = []
                    prev_bound = oldest_dt
                    for off in offsets:
                        lower = oldest_dt - off
                        windows.append((
                            lower.strftime("%Y-%m-%dT%H:%M:%SZ"),
                            prev_bound.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        ))
                        prev_bound = lower
                    windows.append((None, prev_bound.strftime("%Y-%m-%dT%H:%M:%SZ")))

                    progress_lock = threading.Lock()
                    total_pages = pages
                    total_count = len(records)

                    def on_worker_page(count: int) -> None:
                        nonlocal total_pages, total_count
                        with progress_lock:  # noqa: B023 - workers finish inside this iteration
                            total_pages += 1
                            total_count += count
                            if progress_callback is not None:
                                progress_callback(total_pages, total_count, round(time.monotonic() - started, 2))

                    all_records = list(records)
                    with ThreadPoolExecutor(max_workers=12, thread_name_prefix="wrl-win") as pool:
                        futures = [
                            pool.submit(
                                self._fetch_window,
                                page_size=page_size,
                                since=w_since,
                                until=w_until,
                                on_page=on_worker_page,
                            )
                            for w_since, w_until in windows
                        ]
                        for fut in as_completed(futures):
                            win_recs, _ = fut.result()
                            all_records.extend(win_recs)

                    # Deduplicate boundary overlaps by APP_WRL_ID and sort newest-first.
                    deduped: List[Dict[str, Any]] = []
                    seen_ids = set()
                    for rec in all_records:
                        wrl_id = rec.get("APP_WRL_ID")
                        if wrl_id:
                            if wrl_id in seen_ids:
                                continue
                            seen_ids.add(wrl_id)
                        deduped.append(rec)
                    deduped.sort(
                        key=lambda r: (str(r.get("QSO_DATE") or ""), str(r.get("TIME_ON") or "")),
                        reverse=True,
                    )
                    return {
                        "records": deduped,
                        "stopped_early": False,
                        "remote_deletion_detected": False,
                        "metadata": {
                            "pages": total_pages,
                            "coverage": "API_FULL_SYNC",
                            "page_size_requested": page_size,
                            "logbook_id": requested_logbook,
                            "parallel_windows": len(windows),
                            "duration_seconds": round(time.monotonic() - started, 2),
                        },
                    }

            if next_cursor == cursor or next_cursor in seen_cursors:
                raise CloudProviderError("WRL pagination repeated a cursor; previous snapshot was preserved")
            seen_cursors.add(next_cursor)
            cursor = next_cursor
            if pages > 10000:
                raise CloudProviderError("WRL paging safety limit reached")
        return {
            "records": records,
            "stopped_early": stopped_early,
            "remote_deletion_detected": remote_deletion_detected,
            "metadata": {
                "pages": pages, "coverage": "API_FULL_SYNC",
                "page_size_requested": page_size,
                "logbook_id": requested_logbook,
                "duration_seconds": round(time.monotonic() - started, 2),
            },
        }

    def fetch_all(self, progress_callback=None) -> Dict[str, Any]:
        result = self._fetch_pages(progress_callback=progress_callback, allow_parallel=True)
        result["metadata"]["sync_mode"] = "full"
        result["metadata"]["incremental_streak"] = 0
        return {"records": result["records"], "metadata": result["metadata"]}

    def fetch_incremental(
        self,
        previous_snapshot: Optional[Dict[str, Any]] = None,
        progress_callback=None,
        force_full: bool = False,
    ) -> Dict[str, Any]:
        from datetime import timedelta

        prev = previous_snapshot or {}
        prev_records = list(prev.get("records") or [])
        prev_meta = dict(prev.get("metadata") or {})
        requested_logbook = (str(self.credentials.get("logbook_id") or "").strip()) or None
        prev_logbook = (str(prev_meta.get("logbook_id") or "").strip()) or None
        streak = int(prev_meta.get("incremental_streak") or 0)

        can_incremental = (
            not force_full
            and bool(prev_records)
            and prev_meta.get("coverage") == "API_FULL_SYNC"
            and prev_logbook == requested_logbook
            and streak < 50
        )
        prev_by_id = {r["APP_WRL_ID"]: r for r in prev_records if r.get("APP_WRL_ID")} if can_incremental else {}
        if not prev_by_id:
            return self.fetch_all(progress_callback=progress_callback)

        newest_dt = None
        for r in prev_records:
            dt = self._record_dt(r)
            if dt is not None and (newest_dt is None or dt > newest_dt):
                newest_dt = dt
        since_iso = (newest_dt - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ") if newest_dt else None

        overlap_threshold = min(50, len(prev_by_id))
        result = self._fetch_pages(
            progress_callback=progress_callback,
            prev_by_id=prev_by_id,
            overlap_threshold=overlap_threshold,
            since=since_iso,
            allow_parallel=False,
        )
        if result.get("remote_deletion_detected"):
            return self.fetch_all(progress_callback=progress_callback)

        fetched = result["records"]
        meta = result["metadata"]
        if not result["stopped_early"] and not since_iso:
            meta["sync_mode"] = "full"
            meta["incremental_streak"] = 0
            return {"records": fetched, "metadata": meta}

        fetched_ids = {r.get("APP_WRL_ID") for r in fetched if r.get("APP_WRL_ID")}
        reused = [r for r in prev_records if r.get("APP_WRL_ID") not in fetched_ids]
        merged = fetched + reused
        merged.sort(
            key=lambda r: (str(r.get("QSO_DATE") or ""), str(r.get("TIME_ON") or "")),
            reverse=True,
        )
        meta["sync_mode"] = "incremental"
        meta["incremental_streak"] = streak + 1
        meta["fetched_records"] = len(fetched)
        meta["reused_records"] = len(reused)
        return {"records": merged, "metadata": meta}

    @staticmethod
    def _create_payload(
        record: Dict[str, Any],
        logbook_id: Optional[str] = None,
        default_callsign: Optional[str] = None,
    ) -> Dict[str, Any]:
        qso_date = str(record.get("QSO_DATE") or "").replace("-", "")
        time_on = str(record.get("TIME_ON") or "").replace(":", "")[:6].ljust(6, "0")
        freq = record.get("FREQ")
        band = record.get("BAND")
        mode = record.get("SUBMODE") or record.get("MODE")
        if not all([record.get("CALL"), qso_date, time_on, freq, band, mode]):
            raise CloudProviderError("WRL add requires CALL, QSO_DATE, TIME_ON, FREQ, BAND and MODE/SUBMODE")
        payload: Dict[str, Any] = {
            "programId": "PU2BRU-QSO-Manager", "call": record["CALL"],
            # WRL's OpenAPI contract uses one ISO-8601 UTC timestamp, not the
            # legacy qsoDate/timeOn object accepted by some early clients.
            "timestamp": f"{qso_date[:4]}-{qso_date[4:6]}-{qso_date[6:8]}T{time_on[:2]}:{time_on[2:4]}:{time_on[4:6]}Z",
            "freq": float(freq), "band": band, "mode": mode,
        }
        mapping = {
            "RST_SENT": "rstSent", "RST_RCVD": "rstRcvd", "COMMENT": "notes",
            "STATION_CALLSIGN": "stationCallsign", "MY_GRIDSQUARE": "myGridsquare",
            "NAME": "name", "GRIDSQUARE": "gridsquare", "QTH": "qth", "STATE": "state", "OPERATOR": "operator",
        }
        for source, target in mapping.items():
            if record.get(source) not in (None, ""):
                payload[target] = str(record[source])
        if not payload.get("stationCallsign") and default_callsign:
            payload["stationCallsign"] = str(default_callsign).strip().upper()
        if logbook_id:
            payload["logbookId"] = logbook_id
        return payload

    def add_qso(self, record: Dict[str, Any]) -> Dict[str, Any]:
        payload = self._create_payload(
            record,
            self.credentials.get("logbook_id"),
            self.credentials.get("callsign"),
        )
        result = self._request("POST", "/v1/contacts", json=payload)
        data = result.get("data") or {}
        return {"ok": True, "external_id": data.get("id"), "data": data, "meta": result.get("meta")}

    def update_qso(
        self,
        external_id: str,
        changes: Dict[str, Any],
        record: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not external_id:
            raise CloudProviderError("WRL contact id is required for update")
        mapping = {
            "CALL": "call", "FREQ": "freq", "BAND": "band", "MODE": "mode", "SUBMODE": "mode",
            "RST_SENT": "rstSent", "RST_RCVD": "rstRcvd", "COMMENT": "notes", "STATION_CALLSIGN": "stationCallsign",
            "MY_GRIDSQUARE": "myGridsquare", "NAME": "name", "GRIDSQUARE": "gridsquare", "QTH": "qth",
            "STATE": "state", "OPERATOR": "operator",
        }
        payload: Dict[str, Any] = {}
        for key, value in changes.items():
            if key in mapping:
                payload[mapping[key]] = value
        if "QSO_DATE" in changes or "TIME_ON" in changes:
            raise CloudProviderError("WRL time update needs the complete original date/time context; use the managed QSO action instead")
        if not payload:
            raise CloudProviderError("No supported WRL fields supplied for update")
        result = self._request("PATCH", f"/v1/contacts/{external_id}", json=payload)
        return {"ok": True, "data": result.get("data")}

    def delete_qso(self, external_id: str, record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not external_id:
            raise CloudProviderError("WRL contact id is required for delete")
        result = self._request("DELETE", f"/v1/contacts/{external_id}")
        return {"ok": True, "data": result.get("data")}


class ClubLogCloudAdapter(CloudLogAdapter):
    provider = "CLUBLOG"
    capabilities = {
        "read": True, "add": True, "update": True, "delete": True,
        "update_fields": ["CALL"],
        "requires_external_id": False,
        "requires_snapshot_record": True,
        "write_mode": "realtime_add_delete_qslcall",
        "max_batch": 10,
        "update_note": "A API do Club Log corrige somente o indicativo (QSLCALL).",
    }
    base_url = "https://clublog.org"

    def _required(self) -> Dict[str, str]:
        values = {
            "email": str(self.credentials.get("email") or "").strip(),
            "password": str(self.credentials.get("app_password") or self.credentials.get("password") or "").strip(),
            "callsign": str(self.credentials.get("callsign") or "").strip().upper(),
        }
        if not all(values.values()):
            raise CloudProviderError("Club Log requires email, Application Password and callsign")
        return values

    def fetch_all(self) -> Dict[str, Any]:
        fields = self._required()
        response = self.client.post(self.base_url + "/getadif.php", data={"email": fields["email"], "password": fields["password"], "call": fields["callsign"]})
        response.raise_for_status()
        text = response.text
        records, errors = ADIFParser().parse(text)
        if not records:
            msg = re.sub(r"<[^>]+>", " ", text)[:500].strip()
            raise CloudProviderError("Club Log did not return an ADIF log" + (f": {msg}" if msg else ""))
        return {"records": records, "metadata": {"coverage": "API_FULL_SYNC", "parse_errors": errors[:10], "minimalist_export": True}}

    def test_connection(self) -> Dict[str, Any]:
        result = self.fetch_all()
        return {"ok": True, "records": len(result["records"]), "note": "Club Log validates credentials by downloading the log."}

    def add_qso(self, record: Dict[str, Any]) -> Dict[str, Any]:
        fields = self._required()
        api_key = str(self.credentials.get("api_key") or "").strip()
        if not api_key:
            raise CloudProviderError("Club Log API key is required for uploads")
        response = self.client.post(self.base_url + "/realtime.php", data={
            "email": fields["email"], "password": fields["password"], "callsign": fields["callsign"],
            "adif": record_to_adif(record), "api": api_key,
        })
        if not response.is_success:
            raise CloudProviderError(response.text.strip() or f"Club Log HTTP {response.status_code}")
        return {"ok": True, "message": response.text.strip()}

    def update_qso(
        self,
        external_id: str,
        changes: Dict[str, Any],
        record: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Correct CALL through Club Log's documented QSLCALL mechanism.

        Club Log explicitly does not expose a generic real-time field update.
        The original QSO fields must therefore be preserved exactly and only a
        replacement callsign may be supplied.
        """
        normalized = {str(k).upper(): v for k, v in dict(changes or {}).items()}
        if set(normalized) != {"CALL"} or not str(normalized.get("CALL") or "").strip():
            raise CloudProviderError("Club Log realtime update supports only CALL through QSLCALL")
        if not record:
            raise CloudProviderError("Club Log CALL correction requires the exact original QSO record")
        fields = self._required()
        api_key = str(self.credentials.get("api_key") or "").strip()
        if not api_key:
            raise CloudProviderError("Club Log API key is required for update")
        original = dict(record)
        original["QSLCALL"] = str(normalized["CALL"]).strip().upper()
        response = self.client.post(self.base_url + "/realtime.php", data={
            "email": fields["email"], "password": fields["password"],
            "callsign": fields["callsign"], "adif": record_to_adif(original),
            "api": api_key,
        })
        if not response.is_success:
            raise CloudProviderError(response.text.strip() or f"Club Log HTTP {response.status_code}")
        body = response.text.strip()
        lowered = body.lower()
        if "error" in lowered or "not modified" in lowered or "not updated" in lowered:
            raise CloudProviderError(body or "Club Log did not confirm the CALL correction")
        return {"ok": True, "status": "call_corrected", "message": body}

    @staticmethod
    def _band_id(band: Any) -> str:
        text = str(band or "").strip().lower()
        mapping = {"70cm": "70", "23cm": "23", "13cm": "13"}
        if text in mapping:
            return mapping[text]
        if text.endswith("m"):
            return text[:-1]
        raise CloudProviderError(f"Club Log delete cannot map band {band!r}")

    def delete_qso(self, external_id: str, record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not record:
            raise CloudProviderError("Club Log delete requires the exact QSO record")
        fields = self._required()
        api_key = str(self.credentials.get("api_key") or "").strip()
        if not api_key:
            raise CloudProviderError("Club Log API key is required for delete")
        date = str(record.get("QSO_DATE") or "").replace("/", "-")
        if len(date) == 8 and "-" not in date:
            date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
        time = str(record.get("TIME_ON") or "").replace(":", "")
        if len(time) < 4:
            raise CloudProviderError("Club Log delete requires exact QSO time")
        time = (time + "000000")[:6]
        stamp = f"{date} {time[:2]}:{time[2:4]}:{time[4:6]}"
        response = self.client.post(self.base_url + "/delete.php", data={
            "email": fields["email"], "password": fields["password"], "callsign": fields["callsign"],
            "dxcall": record.get("CALL"), "datetime": stamp, "bandid": self._band_id(record.get("BAND")), "api": api_key,
        })
        if not response.is_success:
            raise CloudProviderError(response.text.strip() or f"Club Log HTTP {response.status_code}")
        body = response.text.strip()
        if "not deleted" in body.lower():
            raise CloudProviderError(body)
        return {"ok": True, "message": body}


class EQSLCloudAdapter(CloudLogAdapter):
    provider = "EQSL"
    capabilities = {
        "read": True, "add": True, "update": False, "delete": False,
        "update_fields": [], "requires_external_id": False,
        "write_mode": "official_import_only",
        "update_note": "A interface pública documentada do eQSL permite importar, mas não editar ou excluir.",
    }
    base_url = "https://www.eqsl.cc/qslcard/"

    def _required(self) -> Dict[str, str]:
        username = str(self.credentials.get("username") or "").strip().upper()
        password = str(self.credentials.get("password") or "").strip()
        if not username or not password:
            raise CloudProviderError("eQSL requires callsign/Username and password")
        return {"Username": username, "Password": password}

    def _params(self) -> Dict[str, str]:
        params = self._required()
        nickname = str(self.credentials.get("qth_nickname") or "").strip()
        if nickname:
            params["QTHNickname"] = nickname
        return params

    def fetch_all(self) -> Dict[str, Any]:
        response = self.client.get(urljoin(self.base_url, "DownloadADIF.cfm"), params=self._params())
        response.raise_for_status()
        body = html.unescape(response.text)
        records, errors = ADIFParser().parse(body)
        if records:
            return {"records": records, "metadata": {"coverage": "API_FULL_SYNC", "normalized_export": True, "parse_errors": errors[:10]}}
        hrefs = re.findall(r'href=["\']([^"\']+\.(?:adi|adif)(?:\?[^"\']*)?)["\']', body, flags=re.I)
        for href in hrefs:
            downloaded = self.client.get(urljoin(str(response.url), href))
            if not downloaded.is_success:
                continue
            page, page_errors = ADIFParser().parse(downloaded.text)
            if page:
                return {"records": page, "metadata": {"coverage": "API_FULL_SYNC", "normalized_export": True, "parse_errors": page_errors[:10]}}
        text = re.sub(r"<[^>]+>", " ", body)
        text = re.sub(r"\s+", " ", text).strip()
        raise CloudProviderError("eQSL OutBox download did not return ADIF" + (f": {text[:300]}" if text else ""))

    def test_connection(self) -> Dict[str, Any]:
        response = self.client.get(urljoin(self.base_url, "DisplayLastUploadDate.cfm"), params=self._params())
        response.raise_for_status()
        body = re.sub(r"<[^>]+>", " ", html.unescape(response.text))
        if "invalid" in body.lower() and "password" in body.lower():
            raise CloudProviderError("eQSL rejected the credentials")
        return {"ok": True, "message": re.sub(r"\s+", " ", body).strip()[:250]}

    def add_qso(self, record: Dict[str, Any]) -> Dict[str, Any]:
        auth = self._required()
        qth = str(self.credentials.get("qth_nickname") or "").strip()
        payload_record = dict(record)
        payload_record["EQSL_USER"] = auth["Username"]
        payload_record["EQSL_PSWD"] = auth["Password"]
        if qth:
            payload_record["APP_EQSL_QTH_NICKNAME"] = qth
        response = self.client.post(urljoin(self.base_url, "ImportADIF.cfm"), data={"ADIFData": record_to_adif(payload_record)})
        response.raise_for_status()
        body = re.sub(r"<[^>]+>", " ", html.unescape(response.text))
        clean = re.sub(r"\s+", " ", body).strip()
        if "0 out of" in clean.lower() or "error" in clean.lower():
            raise CloudProviderError(clean[:500])
        return {"ok": True, "message": clean[:500]}


PROVIDERS = {
    "QRZ": QRZCloudAdapter,
    "WRL": WRLCloudAdapter,
    "CLUBLOG": ClubLogCloudAdapter,
    "EQSL": EQSLCloudAdapter,
}


def adapter_for(provider: str, credentials: Dict[str, Any], client: Optional[httpx.Client] = None) -> CloudLogAdapter:
    name = provider.strip().upper()
    cls = PROVIDERS.get(name)
    if not cls:
        raise CloudProviderError(f"Unsupported provider: {provider}")
    return cls(credentials, client=client)
