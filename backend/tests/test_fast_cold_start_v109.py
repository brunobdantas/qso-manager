"""Regression coverage for persistent analysis cache and fast WRL ingest."""
from pathlib import Path

import httpx
import pytest

from app.adapters.cloud_logs import WRLCloudAdapter, CloudProviderError
from app.services.bootstrap_cache_service import BootstrapCache
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.v9_product_service import V9ProductService


def _service(tmp_path: Path):
    return V9ProductService(
        credentials=CredentialStore(root=tmp_path),
        snapshots=CloudSnapshotStore(root=tmp_path),
    )


def test_bootstrap_persists_derived_analysis_across_restart(tmp_path, monkeypatch):
    first = _service(tmp_path)
    first.snapshots.save("QRZ", [{
        "CALL": "K1ABC", "QSO_DATE": "2026-11-09",
        "TIME_ON": "12:00:00", "BAND": "15M", "MODE": "FT8",
    }])
    first_boot = first.bootstrap()
    assert first_boot["workspace"]["summary"]["logical_qsos"] == 1
    assert BootstrapCache(first.snapshots).path.exists()

    restarted = _service(tmp_path)
    def forbidden(*args, **kwargs):
        raise AssertionError("expensive analysis was recomputed on cold start")
    monkeypatch.setattr(restarted, "_workspace", forbidden)
    monkeypatch.setattr(restarted, "qsl_analysis", forbidden)
    cached_boot = restarted.bootstrap()
    assert cached_boot["workspace"] == first_boot["workspace"]
    assert cached_boot["dashboard"]["summary"] == first_boot["dashboard"]["summary"]


def test_cache_invalidates_when_snapshot_changes(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [{
        "CALL": "K1ABC", "QSO_DATE": "2026-11-09",
        "TIME_ON": "12:00:00", "BAND": "15M", "MODE": "FT8",
    }])
    service.bootstrap()
    assert BootstrapCache(service.snapshots).load() is not None
    service.snapshots.save("WRL", [{
        "CALL": "K1XYZ", "QSO_DATE": "2026-11-09",
        "TIME_ON": "12:01:00", "BAND": "15M", "MODE": "FT8",
    }])
    assert BootstrapCache(service.snapshots).load() is None
    assert service.bootstrap()["workspace"]["summary"]["logical_qsos"] >= 2


def test_full_wrl_adif_can_be_imported_and_preserves_previous_on_error(tmp_path):
    service = _service(tmp_path)
    sample = "<EOH><CALL:5>K1ABC<QSO_DATE:8>20261109<TIME_ON:6>120000<BAND:3>15M<MODE:3>FT8<EOR>"
    result = service.import_local_adif("WRL", sample, "wrl-full.adi")
    assert result["records"] == 1
    assert service.snapshots.summary("WRL")["metadata"]["source"] == "manual_wrl_adif"
    with pytest.raises(CloudProviderError):
        service.import_local_adif("WRL", "<EOH><CALL:5>K1ABC<EOR>", "bad.adi")
    assert service.snapshots.summary("WRL")["records"] == 1


def test_wrl_pagination_negotiation_falls_back_to_100():
    queries = []
    def handler(request):
        limit = request.url.params.get("limit")
        queries.append(limit)
        if limit == "250":
            return httpx.Response(422, json={"error": {"message": "page size too large"}})
        return httpx.Response(200, json={"data": [{
            "id": "one", "call": "K1ABC", "timestamp": "2026-11-09T12:00:00Z", "band": "15m", "mode": "FT8"
        }], "meta": {"nextCursor": None}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_all()
    assert queries == ["250", "100"]
    assert result["metadata"]["page_size_requested"] == 100
    assert result["records"][0]["CALL"] == "K1ABC"


def test_wrl_can_request_250_when_supported():
    observed = []
    def handler(request):
        observed.append(request.url.params.get("limit"))
        return httpx.Response(200, json={"data": [], "meta": {}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_all()
    assert observed == ["250"]
    assert result["metadata"]["page_size_requested"] == 250


def test_wrl_incremental_stops_early_and_preserves_older_records():
    pages_requested = []

    def make_contact(idx: int, stamp: str):
        return {
            "id": f"wrl-{idx}",
            "call": f"K1A{idx:02d}",
            "timestamp": stamp,
            "band": "15m",
            "mode": "FT8",
        }

    # Build a 60-record previous snapshot (wrl-60 down to wrl-1)
    prev_records = [
        WRLCloudAdapter._to_record(make_contact(i, f"2026-11-{(i // 3) + 1:02d}T12:{i % 60:02d}:00Z"))
        for i in range(60, 0, -1)
    ]
    prev_snapshot = {
        "records": prev_records,
        "metadata": {"coverage": "API_FULL_SYNC", "logbook_id": None, "incremental_streak": 0},
    }

    def handler(request):
        cursor = request.url.params.get("cursor")
        pages_requested.append(cursor or "page-1")
        if cursor is None:
            # 1 new record + 52 unchanged known records -> exceeds overlap_threshold=50 on page 1,
            # but still has nextCursor="page-2" which should NOT be fetched!
            data = [make_contact(61, "2026-11-25T10:00:00Z")] + [
                make_contact(i, f"2026-11-{(i // 3) + 1:02d}T12:{i % 60:02d}:00Z")
                for i in range(60, 8, -1)
            ]
            return httpx.Response(200, json={"data": data, "meta": {"nextCursor": "page-2"}})
        raise AssertionError("Should not have requested page-2 during incremental sync")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_incremental(prev_snapshot)

    assert pages_requested == ["page-1"]
    assert result["metadata"]["sync_mode"] == "incremental"
    assert len(result["records"]) == 61
    assert result["records"][0]["APP_WRL_ID"] == "wrl-61"
    assert result["records"][-1]["APP_WRL_ID"] == "wrl-1"


def test_wrl_incremental_falls_back_to_full_on_remote_deletion():
    pages_requested = []

    def make_contact(idx: int, stamp: str):
        return {
            "id": f"wrl-{idx}",
            "call": f"K1A{idx:02d}",
            "timestamp": stamp,
            "band": "15m",
            "mode": "FT8",
        }

    prev_records = [
        WRLCloudAdapter._to_record(make_contact(i, f"2026-11-01T12:{i:02d}:00Z"))
        for i in range(55, 0, -1)
    ]
    prev_snapshot = {
        "records": prev_records,
        "metadata": {"coverage": "API_FULL_SYNC", "logbook_id": None, "incremental_streak": 0},
    }

    def handler(request):
        cursor = request.url.params.get("cursor")
        pages_requested.append(cursor or "page-1")
        if cursor is None:
            # meta.total=54 < 55 means 1 record was deleted remotely -> must fetch page-2
            data = [make_contact(i, f"2026-11-01T12:{i:02d}:00Z") for i in range(55, 2, -1)]
            return httpx.Response(200, json={"data": data, "meta": {"nextCursor": "page-2", "total": 54}})
        data = [make_contact(1, "2026-11-01T12:01:00Z")]
        return httpx.Response(200, json={"data": data, "meta": {"nextCursor": None, "total": 54}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_incremental(prev_snapshot)

    assert pages_requested[-2:] == ["page-1", "page-2"]
    assert result["metadata"]["sync_mode"] == "full"
    assert len(result["records"]) == 54


def test_wrl_parallel_windows_on_full_page():
    from datetime import datetime, timedelta, timezone

    base = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    # Generate 220 contacts spanning ~22 days (1 every 2.4 hours)
    all_contacts = [
        {
            "id": f"wrl-{i}",
            "call": f"PU2{i:03d}",
            "timestamp": (base - timedelta(hours=i * 2.4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "band": "20m",
            "mode": "FT8",
        }
        for i in range(220)
    ]
    seen_since_until = []

    def handler(request):
        limit = int(request.url.params.get("limit") or 100)
        if limit == 250:
            return httpx.Response(422, json={"error": {"message": "max limit 100"}})
        since = request.url.params.get("since")
        until = request.url.params.get("until")
        cursor = request.url.params.get("cursor")
        seen_since_until.append((since, until, cursor))

        filtered = all_contacts
        if since:
            filtered = [c for c in filtered if c["timestamp"] >= since]
        if until:
            filtered = [c for c in filtered if c["timestamp"] <= until]
        offset = int(cursor or 0)
        chunk = filtered[offset : offset + limit]
        next_cursor = str(offset + limit) if (offset + limit) < len(filtered) else None
        return httpx.Response(200, json={"data": chunk, "meta": {"nextCursor": next_cursor}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with WRLCloudAdapter({"api_key": "fake"}, client=client) as adapter:
            result = adapter.fetch_all()

    assert result["metadata"]["sync_mode"] == "full"
    assert result["metadata"]["parallel_windows"] >= 4
    assert len(result["records"]) == 220
    assert len({r["APP_WRL_ID"] for r in result["records"]}) == 220
    assert any(s is not None or u is not None for s, u, _ in seen_since_until)


