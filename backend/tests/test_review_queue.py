import pytest

from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.integrity_service import IntegrityService, IntegrityStore
from app.services.product_service import ProductService
from app.services.qso_manager_workspace import QSOManagerWorkspace

FULL = {"coverage": "API_FULL_SYNC"}


def _qso(call, **extra):
    return {
        "CALL": call, "QSO_DATE": "2026-11-10", "TIME_ON": "12:00:00", "BAND": "15M", "MODE": "FT8",
        "RST_SENT": "-10", "GRIDSQUARE": "FN31PR", "STATE": "CT", **extra,
    }


QRZ = [
    _qso("K1GRID", GRIDSQUARE="CN85"), _qso("K2STATE", STATE="WI"), _qso("K3RST"), _qso("K4BAD", GRIDSQUARE="GRID"),
    _qso("K5BOTH", STATE="NE"), _qso("K6GONE"), _qso("K7SAME", NAME="Ann"),
]
WRL = [
    _qso("K1GRID"), _qso("K2STATE"), _qso("K3RST", RST_SENT="+05"), _qso("K4BAD"),
    _qso("K5BOTH", RST_SENT="+05"), _qso("K7SAME", NAME="Bob"),
]


@pytest.fixture
def service(tmp_path):
    service = ProductService(credentials=CredentialStore(root=tmp_path), snapshots=CloudSnapshotStore(root=tmp_path))
    service.snapshots.save("QRZ", QRZ, FULL)
    service.snapshots.save("WRL", WRL, FULL)
    QSOManagerWorkspace.invalidate_cache()
    yield service
    QSOManagerWorkspace.invalidate_cache()


def _calls(service, **filters):
    return sorted(item["call"] for item in service.issues(**filters)["items"])


def test_queue_is_grouped_by_cause_with_the_rare_ones_first(service):
    result = service.issues()
    assert {g["cause"]: g["total"] for g in result["groups"]} == {
        "grid_invalid": 1, "mixed": 1, "presence": 1, "rst": 1, "location:WRL": 2,
    }
    assert result["groups"][-1]["cause"] == "location:WRL"
    assert sum(g["total"] for g in result["groups"]) == result["total"] == 6
    assert _calls(service, cause="location:WRL") == ["K1GRID", "K2STATE"]
    item = service.issues(cause="location:WRL", q="K1GRID")["items"][0]
    assert item["changes"] == [{"field": "GRIDSQUARE", "qrz": "CN85", "others": {"WRL": "FN31PR"}}]


def test_keeping_a_group_leaves_the_queue_and_can_be_undone(service):
    before = {p: service.snapshots.load(p) for p in ("QRZ", "WRL")}
    kept = service.keep_issues("location:WRL", expected=2)
    assert kept["kept"] == 2
    after = service.issues()
    assert (after["total"], after["counts"]["kept"]) == (4, 2)
    assert "location:WRL" not in {g["cause"] for g in after["groups"]}
    [batch] = service._review_decisions().batches()
    assert (batch["batch"], batch["total"], sorted(batch["calls"])) == (kept["batch"], 2, ["K1GRID", "K2STATE"])

    assert service.undo_kept_issues(kept["batch"])["restored"] == 2
    assert service.issues()["total"] == 6
    assert service._review_decisions().batches() == []
    with pytest.raises(ValueError):
        service.undo_kept_issues(kept["batch"])
    assert {p: service.snapshots.load(p) for p in ("QRZ", "WRL")} == before


def test_a_kept_qso_returns_when_the_difference_changes(service):
    [item] = service.issues(q="K1GRID")["items"]
    service.keep_issues(logical_ids=[item["logical_id"]], expected=1)
    assert _calls(service, q="K1GRID") == []
    service.snapshots.save("WRL", [{**r, "GRIDSQUARE": "EM12AB"} if r["CALL"] == "K1GRID" else r for r in WRL], FULL)
    assert _calls(service, q="K1GRID") == ["K1GRID"]


def test_a_decision_made_on_an_outdated_queue_is_refused(service):
    with pytest.raises(ValueError, match="A fila mudou"):
        service.keep_issues("location:WRL", expected=3)
    with pytest.raises(ValueError):
        service.keep_issues(expected=1)
    assert service.issues()["total"] == 6


def test_integridade_and_history_follow_the_queue(service, tmp_path):
    def open_cases():
        store = IntegrityStore(root=tmp_path)
        return IntegrityService(service._workspace(), store)._cached_analysis()["summary"]["providers"]["WRL"]["open_cases"]

    before = open_cases()
    batch = service.keep_issues("location:WRL", expected=2)["batch"]
    assert open_cases() == before - 2
    service.undo_kept_issues(batch)
    assert open_cases() == before
    history = IntegrityStore(root=tmp_path).history()
    assert [(row["decision"], row["qsos"]) for row in history] == [("NEEDS_REVIEW", 2), ("ACCEPT_EXCEPTION", 2)]


def test_cached_start_shows_decisions_without_a_new_analysis(service):
    assert service.bootstrap()["issues"]["total"] == 6
    service.keep_issues("location:WRL", expected=2)
    started = service.bootstrap()
    assert started["issues"]["total"] == started["dashboard"]["issues"]["total"] == 4
    assert "decisions_revision" not in started
    assert service.bootstrap()["issues"]["total"] == 4


def test_qso_detail_brings_confirmations_review_and_master(service):
    service.snapshots.save("QRZ", [
        {**r, "LOTW_QSL_RCVD": "Y", "LOTW_QSLRDATE": "20261111"} if r["CALL"] == "K1GRID" else r for r in QRZ
    ], FULL)
    [item] = service.issues(q="K1GRID")["items"]
    detail = service.qso_detail(item["logical_id"])
    assert detail["confirmations"][0] == {"service": "LoTW", "confirmed": True, "date": "20261111"}
    assert detail["confirmations"][1]["confirmed"] is False
    assert (detail["review"]["cause"], detail["review"]["kept"]) == ("location:WRL", False)
    assert detail["master"] == {"included": True, "adjustments": None}
    service.keep_issues(logical_ids=[item["logical_id"]], expected=1)
    assert service.qso_detail(item["logical_id"])["review"]["kept"] is True
