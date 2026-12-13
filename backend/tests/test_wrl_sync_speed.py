"""WRL download speed: full download on every sync, reads paced by the API budget."""
from datetime import datetime, timedelta, UTC

import httpx
import pytest

from app.adapters import cloud_logs
from app.adapters.cloud_logs import WRLCloudAdapter


def _contact(idx: int, stamp: str) -> dict:
    return {"id": f"wrl-{idx}", "call": f"K1A{idx:03d}", "timestamp": stamp, "band": "20m", "mode": "FT8"}


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


NOW = datetime.now(UTC).replace(microsecond=0)
HISTORY = [_contact(i, _iso(NOW - timedelta(days=2, hours=i))) for i in range(1, 301)]


def _snapshot(last_full: datetime | None, extra_meta: dict | None = None) -> dict:
    meta = {"coverage": "API_FULL_SYNC", "logbook_id": None, "incremental_streak": 3, "sync_mode": "incremental"}
    if last_full is not None:
        meta["last_full_sync_at"] = _iso(last_full)
    meta.update(extra_meta or {})
    return {"records": [WRLCloudAdapter._to_record(c) for c in HISTORY], "metadata": meta}


def _server(contacts, calls):
    """Mimics the real API: newest first, max 100 rows, meta.count = rows in this page."""
    ordered = sorted(contacts, key=lambda c: c["timestamp"], reverse=True)

    def handler(request):
        params = request.url.params
        calls.append(dict(params))
        rows = ordered
        if params.get("since"):
            rows = [c for c in rows if c["timestamp"] >= params["since"]]
        if params.get("until"):
            rows = [c for c in rows if c["timestamp"] <= params["until"]]
        limit = int(params.get("limit") or 25)
        assert limit <= 100
        offset = int(params.get("cursor") or 0)
        chunk = rows[offset: offset + limit]
        nxt = str(offset + limit) if offset + limit < len(rows) else None
        return httpx.Response(200, json={"data": chunk, "meta": {"count": len(chunk), "limit": limit, "nextCursor": nxt}})

    return handler


def _run(snapshot, contacts, **kwargs):
    calls = []
    with httpx.Client(transport=httpx.MockTransport(_server(contacts, calls))) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_incremental(snapshot, **kwargs)
    return result, calls


@pytest.fixture
def incremental_mode(monkeypatch):
    monkeypatch.setattr(WRLCloudAdapter, "FULL_ON_EVERY_SYNC", False)


def test_every_sync_downloads_the_whole_logbook():
    # Bruno: "Atualizar" must always bring edits and deletions made on the WRL site.
    survivors = [c for c in HISTORY if c["id"] != "wrl-150"]
    result, calls = _run(_snapshot(NOW - timedelta(hours=1)), survivors)
    assert result["metadata"]["sync_mode"] == "full"
    assert len(result["records"]) == 299
    assert "wrl-150" not in {r["APP_WRL_ID"] for r in result["records"]}
    assert all(c.get("limit") == "100" for c in calls)


def test_page_count_is_not_mistaken_for_logbook_total(incremental_mode):
    # Regression: meta.count (rows in the page) made every sync fall back to a full download.
    new = [_contact(900, _iso(NOW - timedelta(minutes=5)))]
    result, calls = _run(_snapshot(NOW - timedelta(days=1)), HISTORY + new)
    assert result["metadata"]["sync_mode"] == "incremental"
    assert len(calls) == 1
    assert calls[0]["since"]
    assert len(result["records"]) == 301
    assert result["records"][0]["APP_WRL_ID"] == "wrl-900"
    assert result["metadata"]["last_full_sync_at"] == _iso(NOW - timedelta(days=1))


def test_full_refresh_runs_once_a_week(incremental_mode):
    result, calls = _run(_snapshot(NOW - timedelta(days=8)), HISTORY)
    assert result["metadata"]["sync_mode"] == "full"
    assert len(calls) >= 3
    assert len(result["records"]) == 300
    stamp = datetime.fromisoformat(result["metadata"]["last_full_sync_at"].replace("Z", "+00:00"))
    assert NOW - timedelta(minutes=5) <= stamp


def test_force_full_still_downloads_everything():
    result, _ = _run(_snapshot(NOW - timedelta(hours=1)), HISTORY, force_full=True)
    assert result["metadata"]["sync_mode"] == "full"


def test_legacy_snapshot_uses_download_time_of_last_full_sync(incremental_mode):
    snap = _snapshot(None, {"sync_mode": "full", "incremental_streak": 0})
    snap["downloaded_at"] = (NOW - timedelta(days=2)).isoformat()
    result, calls = _run(snap, HISTORY)
    assert result["metadata"]["sync_mode"] == "incremental"
    assert len(calls) == 1


def test_future_dated_qso_does_not_hide_new_contacts(incremental_mode):
    snap = _snapshot(NOW - timedelta(days=1))
    snap["records"].insert(0, WRLCloudAdapter._to_record(_contact(999, "2099-01-01T00:00:00Z")))
    new = [_contact(901, _iso(NOW - timedelta(minutes=1)))]
    result, calls = _run(snap, HISTORY + new + [_contact(999, "2099-01-01T00:00:00Z")])
    assert "wrl-901" in {r["APP_WRL_ID"] for r in result["records"]}
    assert calls[0]["since"] <= _iso(NOW)


def test_reads_are_paced_under_the_per_minute_budget(monkeypatch):
    clock = {"t": 1000.0}
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock["t"] += seconds

    monkeypatch.setattr(cloud_logs.time, "monotonic", lambda: clock["t"])
    monkeypatch.setattr(cloud_logs.time, "sleep", fake_sleep)
    monkeypatch.setattr(WRLCloudAdapter, "read_interval", 60.0 / WRLCloudAdapter.READS_PER_MINUTE)
    handler = _server(HISTORY, [])
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            for _ in range(4):
                adapter._request("GET", "/v1/contacts", params={"limit": 100})
    elapsed = clock["t"] - 1000.0
    assert WRLCloudAdapter.READS_PER_MINUTE < 120
    assert elapsed >= 3 * 60.0 / WRLCloudAdapter.READS_PER_MINUTE - 1e-6


def test_exhausted_budget_waits_for_reset(monkeypatch):
    sleeps = []
    monkeypatch.setattr(cloud_logs.time, "sleep", sleeps.append)
    reset = int(cloud_logs.time.time()) + 20

    def handler(request):
        return httpx.Response(
            200,
            json={"data": [], "meta": {"nextCursor": None}},
            headers={"X-RateLimit-Limit": "120", "X-RateLimit-Remaining": "3", "X-RateLimit-Reset": str(reset)},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            adapter._request("GET", "/v1/contacts")
            adapter._request("GET", "/v1/contacts")
    assert sleeps and max(sleeps) > 15


def test_reads_run_unpaced_while_the_minute_budget_lasts(monkeypatch):
    clock = {"t": 1000.0}
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock["t"] += seconds

    monkeypatch.setattr(cloud_logs.time, "monotonic", lambda: clock["t"])
    monkeypatch.setattr(cloud_logs.time, "sleep", fake_sleep)
    monkeypatch.setattr(WRLCloudAdapter, "read_interval", 60.0 / WRLCloudAdapter.READS_PER_MINUTE)
    reset = int(cloud_logs.time.time()) + 50

    def handler(request):
        return httpx.Response(
            200,
            json={"data": [], "meta": {"nextCursor": None}},
            headers={"X-RateLimit-Limit": "120", "X-RateLimit-Remaining": "90", "X-RateLimit-Reset": str(reset)},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            for _ in range(5):
                adapter._request("GET", "/v1/contacts")
    # Only the first read (before any header was seen) may be spaced.
    assert sum(sleeps) < 1.0


def test_full_sync_splits_the_log_into_equal_slices_from_the_last_snapshot(monkeypatch):
    monkeypatch.setattr(WRLCloudAdapter, "PARALLEL_WORKERS", 4)
    survivors = [c for c in HISTORY if c["id"] != "wrl-10"]
    added = [
        _contact(950, _iso(NOW - timedelta(minutes=3))),  # newer than the snapshot
        _contact(951, _iso(NOW - timedelta(days=4000))),  # back-dated, older than the snapshot
    ]
    result, calls = _run(_snapshot(NOW - timedelta(hours=1)), survivors + added)
    ids = {r["APP_WRL_ID"] for r in result["records"]}
    assert result["metadata"]["window_strategy"] == "balanced_from_snapshot"
    assert result["metadata"]["parallel_windows"] == 3
    assert len(result["records"]) == 301
    assert {"wrl-950", "wrl-951"} <= ids and "wrl-10" not in ids
    # 300 QSOs in 3 slices of ~100: at most two pages each, no sequential tail.
    assert len(calls) <= 6
