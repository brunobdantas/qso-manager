import pytest

from app.services.award_master_service import AwardMasterError, AwardMasterService
from app.services.award_master_session import AwardMasterSession
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.product_service import ProductService


def _qso(call, time="12:00:00", band="15M", mode="FT8", **extra):
    return {"CALL": call, "QSO_DATE": "2026-11-10", "TIME_ON": time, "BAND": band, "MODE": mode, **extra}


def _store(tmp_path):
    store = CloudSnapshotStore(root=tmp_path)
    store.save("QRZ", [_qso("K1ABC"), _qso("PY2ZZ", "14:10:00")])
    store.save("LOTW", [
        _qso("K1ABC", QSL_RCVD="Y", QSLRDATE="2026-11-12"),
        _qso("PY2ZZ", "14:20:00"),
        _qso("8Q0JIA", "21:36:00", band="12M"),
    ], {"confirmations_only": False})
    return store


def test_excluded_list_says_why_each_qso_was_left_out(tmp_path):
    session = AwardMasterSession(_store(tmp_path))
    page = session.items("excluded")
    assert page["total"] == 2
    assert [(r["call"], r["reason_code"], r.get("repeats_time")) for r in page["items"]] == [
        ("8Q0JIA", "lotw_only", None), ("PY2ZZ", "repeated", "14:10"),
    ]
    assert page["bands"] == ["12M", "15M"]
    assert session.items("excluded", q="8q0")["filtered_total"] == 1
    assert session.items("excluded", band="15M")["items"][0]["call"] == "PY2ZZ"
    assert session.items("excluded", reason="repeated")["filtered_total"] == 1
    assert session.items("excluded", limit=1, offset=1)["items"][0]["call"] == "PY2ZZ"


def test_same_build_serves_every_request_until_a_source_changes(tmp_path, monkeypatch):
    store = _store(tmp_path)
    calls = []
    build = AwardMasterService.build_from_snapshots
    monkeypatch.setattr(
        AwardMasterService, "build_from_snapshots",
        lambda self, snapshots=None: calls.append(1) or build(self, snapshots),
    )
    session = AwardMasterSession(store)
    session.preview()
    content = session.certified_export()["content"]
    session.audit_csv()
    assert len(calls) == 1
    assert content == build(AwardMasterService(), store)["content"]
    store.save("QRZ", [_qso("K1ABC"), _qso("PY2ZZ", "14:10:00"), _qso("LU1AA", "15:00:00")])
    assert "LU1AA" in AwardMasterSession(store).certified_export()["content"]
    assert len(calls) == 2


def test_routine_reports_when_the_last_master_is_outdated(tmp_path):
    store = _store(tmp_path)
    service = ProductService(credentials=CredentialStore(root=tmp_path), snapshots=store)
    first = service.routine()
    assert first["master"] == {"ready": True, "up_to_date": False, "last_export": None}
    assert first["eqsl_qrz"] == {"ready": False, "safe_updates": 0, "review": 0}

    AwardMasterSession(store).certified_export()
    after = service.routine()["master"]
    assert after["up_to_date"] is True
    assert (after["last_export"]["records"], after["last_export"]["excluded"]) == (2, 2)

    store.save("QRZ", [_qso("K1ABC")])
    assert service.routine()["master"]["up_to_date"] is False


def test_routine_counts_pending_eqsl_updates(tmp_path):
    store = _store(tmp_path)
    store.save("QRZ", [_qso("K1ABC", APP_QRZLOG_LOGID="1")])
    store.save("EQSL_INBOX", [_qso("K1ABC", EQSL_QSL_RCVD="Y", EQSL_QSLRDATE="2026-11-12")])
    service = ProductService(credentials=CredentialStore(root=tmp_path), snapshots=store)
    assert service.routine()["eqsl_qrz"] == {
        "ready": True, "safe_updates": service.eqsl_qrz_plan()["summary"]["safe_updates"], "review": 0,
    }
    assert service.routine()["eqsl_qrz"]["safe_updates"] == 1


def test_a_blocked_master_is_not_remembered_as_exported(tmp_path, monkeypatch):
    session = AwardMasterSession(_store(tmp_path))
    session.result()["report"]["safe_to_export"] = False
    with pytest.raises(AwardMasterError):
        session.certified_export()
    assert session.last_export() is None


def test_routine_counts_again_after_a_pair_is_ignored(tmp_path, monkeypatch):
    service = ProductService(tmp_path)
    calls = []

    def fake_plan(self, refresh=False):
        calls.append(1)
        return {"summary": {"safe_updates": 0, "review": 3 - len(calls)}}

    class Ignoring:
        def set_ignored(self, pair_ids, ignored):
            return {"changed": len(pair_ids)}

    monkeypatch.setattr(ProductService, "eqsl_qrz_plan", fake_plan)
    monkeypatch.setattr(ProductService, "_eqsl_qrz_service", lambda self: Ignoring())
    monkeypatch.setattr(ProductService, "_routine_eqsl_cache", None)
    monkeypatch.setattr(service.snapshots, "summary", lambda p: {"provider": p, "records": 1})
    assert service.routine()["eqsl_qrz"]["review"] == 2
    assert service.routine()["eqsl_qrz"]["review"] == 2
    service.eqsl_qrz_ignore(["a"])
    assert service.routine()["eqsl_qrz"]["review"] == 1
