from datetime import UTC, datetime, timedelta

import pytest

from app.services.callsign_service import entity_of_call, state_of_call, us_state_suffix
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.product_service import ProductService
from app.services.qso_check_service import Evidence, check_record
from app.services.qso_manager_workspace import QSOManagerWorkspace

FULL = {"coverage": "API_FULL_SYNC"}
TODAY = datetime.now(UTC).date()
USA = {"DXCC": "291", "COUNTRY": "United States"}


def _qso(call, days_ago=0, **extra):
    return {
        "CALL": call, "QSO_DATE": (TODAY - timedelta(days=days_ago)).isoformat(), "TIME_ON": "12:00:00",
        "BAND": "15M", "MODE": "FT8", **extra,
    }


def _check(record, lotw=()):
    row = {"call": record["CALL"], "date": record["QSO_DATE"], "time": record["TIME_ON"], "band": record["BAND"]}
    return {f["field"]: f for f in check_record(record, row, Evidence(list(lotw)))}


@pytest.mark.parametrize("call, dxcc", [
    ("W1AW/9WI", "291"), ("W1AW/8OH", "291"), ("W1AW/7ID", "291"), ("W1AW/4", "291"), ("W1AW/KH6", "110"),
    ("KH6/ND0B", "110"), ("XJ1M", "1"), ("PU2BRU", "108"), ("LU7CC/E", "100"), ("A60PC/5", "391"),
    ("DL1ABC/P", "230"), ("EA8/DL1ABC", "29"), ("KG4AB", "105"), ("KG4ABC", "291"), ("9W2ABC", "299"),
    ("RA0LQ/MM", ""), ("", ""), ("???", ""),
])
def test_entity_of_call(call, dxcc):
    assert entity_of_call(call) == dxcc


def test_state_of_call():
    assert us_state_suffix("W1AW/0MN") == "MN"
    # Ohio is not in the ninth area, and 9W is a prefix of Malaysia for a call that is not American.
    assert us_state_suffix("W1AW/9OH") == us_state_suffix("G3ABC/9WI") == ""
    assert [state_of_call(c) for c in ("VE2KTF", "VA3SF", "PY2MTG", "PU2BRU", "VE1RSM")] == ["QC", "ON", "SP", "", ""]


# The mistakes that were found by hand between 24 and 31/12/2026.
@pytest.mark.parametrize("call, wrong, state", [
    ("W1AW/9WI", {"DXCC": "299", "COUNTRY": "West Malaysia", "CQZ": "28", "ITUZ": "54"}, "WI"),
    ("W1AW/8OH", {"DXCC": "402", "COUNTRY": "Botswana", "CQZ": "38", "ITUZ": "57"}, "OH"),
    ("W1AW/7ID", {"DXCC": "327", "COUNTRY": "Indonesia", "CQZ": "28", "ITUZ": "54"}, "ID"),
])
def test_portable_american_read_as_another_country(call, wrong, state):
    found = _check(_qso(call, **wrong))
    assert (found["COUNTRY"]["value"], found["COUNTRY"]["suggestion"]) == (wrong["COUNTRY"], "United States")
    assert (found["STATE"]["kind"], found["STATE"]["suggestion"]) == ("empty", state)
    assert found["CQZ"]["suggestion"] == {"WI": "4", "OH": "4", "ID": "3"}[state]
    assert found["ITUZ"]["suggestion"] == {"WI": "8", "OH": "8", "ID": "6"}[state]


@pytest.mark.parametrize("call, extra, state", [
    ("W1AW/0MN", USA, "MN"), ("W1AW/4GA", USA, "GA"), ("W1AW/4NC", USA, "NC"), ("W1AW/1VT", USA, "VT"),
    ("W1AW/2NJ", USA, "NJ"), ("W1AW/5NM", USA, "NM"), ("KH6/ND0B", {"DXCC": "110"}, "HI"),
    ("VE2KTF", {"DXCC": "1"}, "QC"), ("VA3SF", {"DXCC": "1"}, "ON"), ("XJ1M", {"DXCC": "1"}, ""),
])
def test_empty_state(call, extra, state):
    found = _check(_qso(call, **extra))
    assert list(found) == ["STATE"]
    assert (found["STATE"]["kind"], found["STATE"]["suggestion"]) == ("empty", state)


def test_grid_and_state_of_another_place():
    # FN31PR is the ARRL headquarters, filled in for every W1AW.
    assert "GRIDSQUARE" in _check(_qso("W1AW/8OH", STATE="OH", GRIDSQUARE="FN31PR", **USA))
    assert _check(_qso("W1AW/4GA", STATE="CT", **USA))["STATE"]["suggestion"] == "GA"
    found = _check(_qso("AF8P", STATE="MI", GRIDSQUARE="DM42", CQZ="3", **USA))
    # The zone agrees with the grid, so only the state is in doubt.
    assert list(found) == ["STATE"] and found["STATE"]["suggestion"] == "AZ"
    assert _check(_qso("LU5HH", DXCC="100", GRIDSQUARE="FF75QQ"))["GRIDSQUARE"]["kind"] == "wrong"
    assert "GRIDSQUARE" in _check(_qso("K1ABC", STATE="MA", GRIDSQUARE="AA00", **USA))
    assert _check(_qso("K1ABC", STATE="MA", GRIDSQUARE="JN18", **USA))["GRIDSQUARE"]["kind"] == "wrong"


def test_iota_of_another_country():
    assert "IOTA" in _check(_qso("EA5JJK", DXCC="281", IOTA="AF-113"))
    assert not _check(_qso("KH6/ND0B", DXCC="110", STATE="HI", IOTA="OC-019", GRIDSQUARE="BK29MN", CQZ="31", ITUZ="61"))
    assert not _check(_qso("EA5JJK", DXCC="281", IOTA="none"))


def test_correct_qsos_are_silent():
    for record in (
        _qso("W1AW/9WI", STATE="WI", GRIDSQUARE="EN63", CQZ="4", ITUZ="8", **USA),
        _qso("N0OGS", STATE="WV", GRIDSQUARE="EM99", CQZ="5", ITUZ="8", **USA),
        _qso("KL7LK", DXCC="6", STATE="AK", GRIDSQUARE="BP64EV", CQZ="1", ITUZ="2"),
        _qso("M5SUB", DXCC="294", GRIDSQUARE="IO82KP", CQZ="14", ITUZ="27"),
        _qso("EA4FQO", DXCC="281", GRIDSQUARE="IN80", CQZ="14", ITUZ="37"),
        _qso("UR7FM/MM", DXCC="288", GRIDSQUARE="FF75QQ"),
        _qso("PU2BRU", DXCC="108"),
    ):
        assert _check(record) == {}, record["CALL"]


def test_lotw_silences_what_it_confirms():
    record = _qso("K0PLT", STATE="NH", GRIDSQUARE="FN31", **USA)
    assert "STATE" in _check(record)
    lotw = {**record, "QSL_RCVD": "Y"}
    assert _check(record, [lotw]) == {}
    # A state that differs from LoTW may be deliberate, for the QRZ awards.
    assert _check(record, [{**lotw, "STATE": "FL", "GRIDSQUARE": ""}]) == {}


def test_grid_far_from_the_ones_confirmed_in_the_country():
    known = [
        _qso(f"PY{n}AA", DXCC="108", GRIDSQUARE=grid, QSL_RCVD="Y")
        for n, grid in enumerate(("GG66", "GG67", "GG54", "GF49", "GH64", "HI21"), 1)
    ]
    assert "GRIDSQUARE" in _check(_qso("PU2XYZ", DXCC="108", GRIDSQUARE="JN18"), known)
    assert not _check(_qso("PU2XYZ", DXCC="108", GRIDSQUARE="GG68"), known)
    # With little evidence it says nothing.
    assert not _check(_qso("PU2XYZ", DXCC="108", GRIDSQUARE="JN18"), known[:4])


@pytest.fixture
def service(tmp_path):
    service = ProductService(credentials=CredentialStore(root=tmp_path), snapshots=CloudSnapshotStore(root=tmp_path))
    service.snapshots.save("QRZ", [
        _qso("W1AW/9WI", DXCC="299", COUNTRY="West Malaysia"),
        _qso("K0PLT", 2, STATE="NH", GRIDSQUARE="FN31", **USA),
        _qso("VE2KTF", 3, DXCC="1"),
        _qso("K1OK", 1, STATE="MA", GRIDSQUARE="FN42", CQZ="5", ITUZ="8", **USA),
        _qso("K9OLD", 60, STATE="IN", GRIDSQUARE="CN85", **USA),
    ], FULL)
    QSOManagerWorkspace.invalidate_cache()
    yield service
    QSOManagerWorkspace.invalidate_cache()


def _calls(service, days=30):
    return [item["call"] for item in service._checks().report(days)["items"]]


def test_report_covers_the_chosen_period(service):
    report = service._checks().report(30)
    assert [report[k] for k in ("checked", "wrong", "empty")] == [4, 2, 1]
    assert _calls(service) == ["W1AW/9WI", "K0PLT", "VE2KTF"]
    assert "K9OLD" in _calls(service, 90) and "K9OLD" in _calls(service, 0)
    with pytest.raises(ValueError):
        service._checks().report(12)
    assert service.bootstrap()["checks"]["wrong"] == 2


def test_accepting_is_local_lasts_for_the_station_and_can_be_undone(service):
    before = service.snapshots.load("QRZ")
    remote = next(i for i in service._checks().report()["items"] if i["call"] == "K0PLT")
    accepted = service._checks().accept([remote["logical_id"]])
    assert _calls(service) == ["W1AW/9WI", "VE2KTF"]
    assert service.bootstrap()["checks"]["wrong"] == 1
    assert service.snapshots.load("QRZ") == before
    assert [c["accepted"] for c in service.qso_detail(remote["logical_id"])["checks"]] == [True]
    # The decision does not take the QSO out of the reconciliation queue.
    assert service._review_decisions().batches() == []
    with pytest.raises(ValueError):
        service._checks().accept([remote["logical_id"]])

    # Another QSO of the station with the same values is silent; with another state it is not.
    service.snapshots.save("QRZ", before["records"] + [
        _qso("K0PLT", STATE="NH", GRIDSQUARE="FN31", **USA), _qso("K0PLT", 1, STATE="OH", GRIDSQUARE="FN31", **USA),
    ], FULL)
    QSOManagerWorkspace.invalidate_cache()
    assert _calls(service).count("K0PLT") == 1

    assert service._checks().undo(accepted["batch"])["restored"] == 1
    assert _calls(service).count("K0PLT") == 3
    with pytest.raises(ValueError):
        service._checks().undo(accepted["batch"])
