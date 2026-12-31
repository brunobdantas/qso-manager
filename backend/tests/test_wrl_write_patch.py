"""After a write to WRL the local snapshot takes the contact WRL returned.

No full download (about two minutes for 28 thousand QSOs) after "Corrigir no WRL".
"""
import httpx
import pytest

from app.adapters.cloud_logs import WRLCloudAdapter
from app.services import cloud_hub_service
from app.services.cloud_hub_fast_service import CloudHubService
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore


def contact(idx, stamp, **extra):
    return {"id": f"wrl-{idx}", "call": f"K1A{idx:02d}", "timestamp": stamp, "band": "20m",
            "freq": 14.074, "mode": "FT8", **extra}


STORED = [contact(3, "2026-12-03T10:00:00Z"), contact(2, "2026-12-02T10:00:00Z"), contact(1, "2026-12-01T10:00:00Z")]


@pytest.fixture
def hub(tmp_path, monkeypatch):
    credentials = CredentialStore(tmp_path / "credentials")
    credentials.set("WRL", {"api_key": "fake"})
    snapshots = CloudSnapshotStore(tmp_path / "data")
    snapshots.save("WRL", [WRLCloudAdapter._to_record(c) for c in STORED],
                   {"coverage": "API_FULL_SYNC", "sync_mode": "full"})
    snapshots.save("QRZ", [{"CALL": "K1NEW", "QSO_DATE": "2026-12-04", "TIME_ON": "08:00:00",
                            "BAND": "20m", "FREQ": 14.074, "MODE": "FT8"}])
    return CloudHubService(credentials=credentials, snapshots=snapshots)


def serve(monkeypatch, handler):
    calls = []

    def recording(request):
        calls.append((request.method, request.url.path))
        return handler(request)

    client = httpx.Client(transport=httpx.MockTransport(recording))
    monkeypatch.setattr(cloud_hub_service, "adapter_for",
                        lambda provider, creds: WRLCloudAdapter(creds, client=client))
    return calls


def wrl_ids(hub):
    return [r["APP_WRL_ID"] for r in hub.snapshots.load("WRL")["records"]]


def index_of(hub, wrl_id):
    return wrl_ids(hub).index(wrl_id)


def test_update_takes_the_contact_returned_by_patch(hub, monkeypatch):
    def handler(request):
        assert request.method == "PATCH"
        return httpx.Response(200, json={"data": contact(2, "2026-12-02T10:00:00Z", gridsquare="GG66", state="SP")})

    calls = serve(monkeypatch, handler)
    result = hub.update_remote("WRL", index_of(hub, "wrl-2"), {"GRIDSQUARE": "GG66"}, confirm=True)
    assert result["needs_resync"] is False
    assert calls == [("PATCH", "/v1/contacts/wrl-2")]
    record = hub.snapshots.load("WRL")["records"][index_of(hub, "wrl-2")]
    assert record["GRIDSQUARE"] == "GG66" and record["STATE"] == "SP"
    assert wrl_ids(hub) == ["wrl-3", "wrl-2", "wrl-1"]


def test_update_reads_the_contact_back_when_patch_returns_no_body(hub, monkeypatch):
    def handler(request):
        if request.method == "PATCH":
            return httpx.Response(204)
        return httpx.Response(200, json={"data": contact(1, "2026-12-01T10:00:00Z", name="Ana")})

    calls = serve(monkeypatch, handler)
    result = hub.update_remote("WRL", index_of(hub, "wrl-1"), {"NAME": "Ana"}, confirm=True)
    assert result["needs_resync"] is False
    assert calls == [("PATCH", "/v1/contacts/wrl-1"), ("GET", "/v1/contacts/wrl-1")]
    assert hub.snapshots.load("WRL")["records"][index_of(hub, "wrl-1")]["NAME"] == "Ana"


def test_update_falls_back_to_full_download_when_the_contact_cannot_be_read(hub, monkeypatch):
    def handler(request):
        if request.method == "PATCH":
            return httpx.Response(204)
        return httpx.Response(404, json={"error": {"message": "not found"}})

    serve(monkeypatch, handler)
    result = hub.update_remote("WRL", index_of(hub, "wrl-1"), {"NAME": "Ana"}, confirm=True)
    assert result["needs_resync"] is True
    assert result["snapshot_patch"] is None


def test_delete_removes_the_contact_from_the_snapshot(hub, monkeypatch):
    serve(monkeypatch, lambda r: httpx.Response(200, json={"data": {"id": "wrl-3", "deleted": True}}))
    result = hub.delete_remote("WRL", index_of(hub, "wrl-3"), confirm=True)
    assert result["needs_resync"] is False
    assert wrl_ids(hub) == ["wrl-2", "wrl-1"]


def test_add_puts_the_created_contact_in_date_order(hub, monkeypatch):
    def handler(request):
        assert request.method == "POST"
        return httpx.Response(201, json={"data": {**contact(9, "2026-12-04T08:00:00Z"), "call": "K1NEW",
                                                  "enrichment": "pending"}})

    serve(monkeypatch, handler)
    result = hub.publish("QRZ", 0, "WRL", confirm=True)
    assert result["needs_resync"] is False
    assert wrl_ids(hub) == ["wrl-9", "wrl-3", "wrl-2", "wrl-1"]


def test_batch_patches_apply_once_at_the_end(hub, monkeypatch):
    responses = {
        "/v1/contacts/wrl-1": contact(1, "2026-12-01T10:00:00Z", name="Ana"),
        "/v1/contacts/wrl-2": contact(2, "2026-12-02T10:00:00Z", name="Bia"),
    }
    serve(monkeypatch, lambda r: httpx.Response(200, json={"data": responses[r.url.path]}))
    i1, i2 = index_of(hub, "wrl-1"), index_of(hub, "wrl-2")
    first = hub.update_remote("WRL", i1, {"NAME": "Ana"}, confirm=True, defer_snapshot=True)
    second = hub.update_remote("WRL", i2, {"NAME": "Bia"}, confirm=True, defer_snapshot=True)
    assert "NAME" not in hub.snapshots.load("WRL")["records"][i1]
    hub.apply_snapshot_patches("WRL", [first["snapshot_patch"], second["snapshot_patch"]])
    names = {r["APP_WRL_ID"]: r.get("NAME") for r in hub.snapshots.load("WRL")["records"]}
    assert names == {"wrl-3": None, "wrl-2": "Bia", "wrl-1": "Ana"}
