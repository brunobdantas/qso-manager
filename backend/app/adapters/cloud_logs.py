"""Cloud logbook adapters for QRZ, WRL, Club Log and eQSL.

All credentials stay in the Python backend. Downloads are read-only; mutating
operations are deliberately small, explicit and provider-capability aware.
"""
from __future__ import annotations

import re
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime, UTC
from typing import Any, Dict, Iterable, List, Optional

import httpx

from ..adif.parser import ADIFParser
from ..core.version import __version__


class CloudProviderError(RuntimeError):
    pass


class CloudRateLimitError(CloudProviderError):
    """The provider refused the request before doing anything; it may be sent again."""

    def __init__(self, message: str, retry_after: Optional[float] = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


def ensure_success(response: httpx.Response, label: str) -> None:
    """Raise on an HTTP error without the request URL, which may hold a password."""
    if response.is_error:
        raise CloudProviderError(f"{label} retornou HTTP {response.status_code}")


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

    # WRL Developer API budget (OpenAPI, 2026-12): 120 reads/min, 20,000 reads/day and
    # GET /v1/contacts returns at most 100 rows, so a full download of N QSOs needs
    # N/100 reads and cannot beat N/12000 minutes. Reads use the whole per-minute
    # budget as fast as the X-RateLimit-* headers allow and stop just before it runs
    # out, so a download never trips a 429 (whose Retry-After can stall every worker
    # for up to a minute). Without those headers reads are paced under the budget.
    # Shared by all adapter instances.
    PAGE_SIZE = 100
    READS_PER_MINUTE = 115
    read_interval = 60.0 / READS_PER_MINUTE
    PARALLEL_WORKERS = 12
    # Bruno's rule: every "Atualizar" downloads the whole logbook, because the API has
    # no feed of contacts edited or deleted on the WRL site.
    FULL_ON_EVERY_SYNC = True
    FULL_REFRESH_DAYS = 7
    _pace_lock = threading.Lock()
    _next_read_slot = 0.0
    _rl_until = 0.0
    _header_paced = False

    def _wait_rate_gate(self) -> None:
        cls = WRLCloudAdapter
        with cls._pace_lock:
            now = time.monotonic()
            slot = max(now, cls._next_read_slot, cls._rl_until)
            cls._next_read_slot = slot + (0.0 if cls._header_paced else cls.read_interval)
        wait = slot - now
        if wait > 0:
            time.sleep(wait)

    def _trip_rate_gate(self, delay: float) -> None:
        cls = WRLCloudAdapter
        target = time.monotonic() + delay
        with cls._pace_lock:
            if target > cls._rl_until:
                cls._rl_until = target

    def _observe_rate_headers(self, headers: Any) -> None:
        try:
            limit = int(headers.get("X-RateLimit-Limit") or 0)
            remaining = int(headers.get("X-RateLimit-Remaining"))
            reset = float(headers.get("X-RateLimit-Reset") or 0)
        except (TypeError, ValueError):
            return
        cls = WRLCloudAdapter
        if not 0 < limit <= 1000 or reset <= 0:
            return  # Not the per-minute read window; keep fixed pacing.
        cls._header_paced = True
        # Keep one slot per worker that may already be in flight.
        if remaining <= self.PARALLEL_WORKERS:
            delay = reset - time.time() if reset > 1_000_000_000 else reset
            self._trip_rate_gate(min(max(delay, 0.0) + 0.5, 65.0))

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
                wait = response.headers.get("Retry-After", "")
                raise CloudRateLimitError(
                    f"WRL rate limit reached; retry after {wait or '?'} seconds",
                    float(wait) if re.fullmatch(r"\d+(\.\d+)?", wait) else None,
                )
            if method.upper() == "GET":
                self._observe_rate_headers(response.headers)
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
            # Not under DXCC: WRL works it out by itself and does not accept it back.
            "APP_WRL_DXCC": contact.get("dxcc"),
        }
        activities = contact.get("theirActivities") or []
        islands = [a for a in activities if str(a.get("type") or "").upper() == "IOTA" and a.get("ref")]
        if islands:
            record["IOTA"] = str(islands[0]["ref"]).upper()
        others = [
            {"type": a.get("type"), "ref": a["ref"], "isPrimary": bool(a.get("isPrimary"))}
            for a in activities if a.get("ref") and a not in islands[:1]
        ]
        if others:
            record["APP_WRL_OTHER_ACTIVITIES"] = others
        return {k: v for k, v in record.items() if v is not None and v != ""}

    @staticmethod
    def _parse_stamp(value: Any) -> Optional[datetime]:
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)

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
        from datetime import timedelta

        records: List[Dict[str, Any]] = []
        cursor: Optional[str] = None
        seen_cursors = set()
        pages = 0
        started = time.monotonic()
        requested_logbook = self.credentials.get("logbook_id")
        page_size = self.PAGE_SIZE  # WRL maximum; larger values are rejected.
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
            payload = self._request("GET", "/v1/contacts", params=params)
            contacts = payload.get("data") or []
            if not isinstance(contacts, list):
                raise CloudProviderError("WRL contacts endpoint returned an invalid data collection")
            meta = payload.get("meta") or {}
            if incremental_active:
                # meta.count is the number of rows in *this page*, never the logbook size;
                # treating it as a total made every incremental sync fall back to full.
                remote_total = meta.get("total") or meta.get("totalCount")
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

                    return self._download_windows(
                        windows,
                        page_size=page_size,
                        started=started,
                        progress_callback=progress_callback,
                        seed_records=records,
                        seed_pages=pages,
                    )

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

    def _download_windows(
        self,
        windows: List[tuple[Optional[str], Optional[str]]],
        *,
        page_size: int,
        started: float,
        progress_callback=None,
        seed_records: Optional[List[Dict[str, Any]]] = None,
        seed_pages: int = 0,
    ) -> Dict[str, Any]:
        """Download time windows in parallel, then merge newest-first without duplicates."""
        from concurrent.futures import ThreadPoolExecutor, as_completed

        progress_lock = threading.Lock()
        all_records = list(seed_records or [])
        total_pages = seed_pages
        total_count = len(all_records)

        def on_worker_page(count: int) -> None:
            nonlocal total_pages, total_count
            with progress_lock:
                total_pages += 1
                total_count += count
                if progress_callback is not None:
                    progress_callback(total_pages, total_count, round(time.monotonic() - started, 2))

        with ThreadPoolExecutor(max_workers=self.PARALLEL_WORKERS, thread_name_prefix="wrl-win") as pool:
            futures = [
                pool.submit(self._fetch_window, page_size=page_size, since=w_since, until=w_until, on_page=on_worker_page)
                for w_since, w_until in windows
            ]
            for fut in as_completed(futures):
                win_recs, _ = fut.result()
                all_records.extend(win_recs)

        # Window bounds are inclusive on both sides: drop the overlaps by WRL id.
        deduped: List[Dict[str, Any]] = []
        seen_ids = set()
        for rec in all_records:
            wrl_id = rec.get("APP_WRL_ID")
            if wrl_id:
                if wrl_id in seen_ids:
                    continue
                seen_ids.add(wrl_id)
            deduped.append(rec)
        deduped.sort(key=lambda r: (str(r.get("QSO_DATE") or ""), str(r.get("TIME_ON") or "")), reverse=True)
        return {
            "records": deduped,
            "stopped_early": False,
            "remote_deletion_detected": False,
            "metadata": {
                "pages": total_pages,
                "coverage": "API_FULL_SYNC",
                "page_size_requested": page_size,
                "logbook_id": self.credentials.get("logbook_id"),
                "parallel_windows": len(windows),
                "duration_seconds": round(time.monotonic() - started, 2),
            },
        }

    def _balanced_windows(self, previous_records: List[Dict[str, Any]]) -> List[tuple[Optional[str], Optional[str]]]:
        """Split the log into equal slices using the dates of the last snapshot.

        With equal slices every worker finishes at about the same time, so a full
        download is limited only by the API read budget and not by one long window
        paged sequentially at the end. The first and last slices are open-ended, so
        QSOs added (or back-dated) since the last snapshot are still covered.
        """
        stamps = sorted(
            dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            for dt in (self._record_dt(r) for r in previous_records)
            if dt is not None
        )
        slices = min(self.PARALLEL_WORKERS, len(stamps) // self.PAGE_SIZE)
        if slices < 2:
            return []
        bounds: List[str] = []
        for i in range(1, slices):
            stamp = stamps[i * len(stamps) // slices]
            if not bounds or stamp > bounds[-1]:
                bounds.append(stamp)
        edges: List[Optional[str]] = [None, *bounds, None]
        return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]

    def fetch_all(self, progress_callback=None, previous_records: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        windows = self._balanced_windows(previous_records or [])
        if windows:
            result = self._download_windows(
                windows,
                page_size=self.PAGE_SIZE,
                started=time.monotonic(),
                progress_callback=progress_callback,
            )
            result["metadata"]["window_strategy"] = "balanced_from_snapshot"
        else:
            result = self._fetch_pages(progress_callback=progress_callback, allow_parallel=True)
        result["metadata"]["sync_mode"] = "full"
        result["metadata"]["incremental_streak"] = 0
        result["metadata"]["last_full_sync_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"records": result["records"], "metadata": result["metadata"]}

    def fetch_incremental(
        self,
        previous_snapshot: Optional[Dict[str, Any]] = None,
        progress_callback=None,
        force_full: bool = False,
    ) -> Dict[str, Any]:
        from datetime import timedelta

        if self.FULL_ON_EVERY_SYNC:
            force_full = True
        prev = previous_snapshot or {}
        prev_records = list(prev.get("records") or [])
        prev_meta = dict(prev.get("metadata") or {})
        requested_logbook = (str(self.credentials.get("logbook_id") or "").strip()) or None
        prev_logbook = (str(prev_meta.get("logbook_id") or "").strip()) or None
        streak = int(prev_meta.get("incremental_streak") or 0)

        # Incremental syncs only see new QSOs (the API has no "updated since" or deleted
        # feed), so a full refresh runs once a week to pick up edits/deletions made on
        # the WRL site. Older snapshots without the stamp keep the 50-sync rule.
        last_full = self._parse_stamp(prev_meta.get("last_full_sync_at"))
        if last_full is None and prev_meta.get("sync_mode") == "full":
            last_full = self._parse_stamp(prev.get("downloaded_at"))
        if last_full is not None:
            refresh_due = datetime.now(UTC) - last_full >= timedelta(days=self.FULL_REFRESH_DAYS)
        else:
            refresh_due = streak >= 50
        can_incremental = (
            not force_full
            and bool(prev_records)
            and prev_meta.get("coverage") == "API_FULL_SYNC"
            and prev_logbook == requested_logbook
            and not refresh_due
        )
        prev_by_id = {r["APP_WRL_ID"]: r for r in prev_records if r.get("APP_WRL_ID")} if can_incremental else {}
        if not prev_by_id:
            same_logbook = prev_logbook == requested_logbook
            return self.fetch_all(
                progress_callback=progress_callback,
                previous_records=prev_records if same_logbook else None,
            )

        newest_dt = None
        for r in prev_records:
            dt = self._record_dt(r)
            if dt is not None and (newest_dt is None or dt > newest_dt):
                newest_dt = dt
        if newest_dt is not None:
            # A mistyped future QSO date must not hide newly logged contacts.
            newest_dt = min(newest_dt, datetime.now(UTC))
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
            meta["last_full_sync_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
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
        if prev_meta.get("last_full_sync_at"):
            meta["last_full_sync_at"] = prev_meta["last_full_sync_at"]
        elif last_full is not None:
            meta["last_full_sync_at"] = last_full.strftime("%Y-%m-%dT%H:%M:%SZ")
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

    def fetch_contact(self, external_id: str) -> Dict[str, Any]:
        """The contact as it is on WRL now, in the same shape as the snapshot."""
        if not external_id:
            raise CloudProviderError("WRL contact id is required")
        data = self._request("GET", f"/v1/contacts/{external_id}").get("data") or {}
        if str(data.get("id") or "") != str(external_id):
            raise CloudProviderError("WRL returned a different contact")
        return self._to_record(data)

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
        if "IOTA" in changes:
            # WRL replaces the whole list: the live record is needed to keep parks and summits.
            if record is None:
                raise CloudProviderError("WRL needs the current contact to change its IOTA")
            activities = [
                {k: v for k, v in a.items() if v is not None} for a in record.get("APP_WRL_OTHER_ACTIVITIES") or []
            ]
            if changes["IOTA"]:
                activities.append({"type": "IOTA", "ref": str(changes["IOTA"]).upper()})
            payload["theirActivities"] = activities
        if "QSO_DATE" in changes or "TIME_ON" in changes:
            raise CloudProviderError("WRL time update needs the complete original date/time context; use the managed QSO action instead")
        if not payload:
            raise CloudProviderError("No supported WRL fields supplied for update")
        result = self._request("PATCH", f"/v1/contacts/{external_id}", json=payload)
        return {"ok": True, "data": result.get("data")}

    def get_contact(self, external_id: str) -> Dict[str, Any]:
        """Read one contact back (one read from the 120/min budget)."""
        if not external_id:
            raise CloudProviderError("WRL contact id is required")
        data = self._request("GET", f"/v1/contacts/{external_id}").get("data")
        if not isinstance(data, dict) or not data.get("id"):
            raise CloudProviderError("WRL did not return the contact")
        return data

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
