import re
from urllib.parse import quote_plus

import pytest
from fastapi.testclient import TestClient

from app.adapters.cloud_logs import CloudProviderError, record_to_adif
from app.adapters.qrz_cloud import QRZCloudAdapter
from app.adif.parser import ADIFParser
from app.main import app
from app.services.award_master_session import AwardMasterSession
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.online_service import OnlineService
from app.services.qso_edit_service import QsoEditService
from app.services.qso_manager_workspace import QSOManagerWorkspace

FULL = {"coverage": "API_FULL_SYNC"}
PARK = [{"type": "POTA", "ref": "US-0001", "isPrimary": True}]


def qso(call, time="12:00:00", **extra):
    return {
        "CALL": call, "QSO_DATE": "2026-11-10", "TIME_ON": time, "BAND": "15M", "MODE": "FT8", "FREQ": "21.074",
        "COUNTRY": "United States", "DXCC": "291", "GRIDSQUARE": "EN94", "STATE": "WI", "RST_SENT": "-07", **extra,
    }


class FakeQRZ(QRZCloudAdapter):
    """The real adapter over a QRZ log in memory."""

    def __init__(self, records):
        super().__init__({"api_key": "TEST"})
        self.log = {r["APP_QRZLOG_LOGID"]: dict(r) for r in records}
        self.star = "keep"  # keep, back (after one more read) or lost
        self.moves = self.copies = self.forgets = False
        self.writes = 0

    def _post(self, action, **fields):
        if action == "FETCH":
            logid = re.match(r"LOGIDS:(\d+)", fields["OPTION"]).group(1)
            if logid not in self.log:
                raise CloudProviderError("not found")
            record = self.log[logid]
            answer = self._parse_response("RESULT=OK&ADIF=" + quote_plus(record_to_adif(record)))
            if self.star == "back" and self.writes:
                record["APP_QRZLOG_STATUS"] = "C"
            return answer
        assert (action, fields["OPTION"]) == ("INSERT", "REPLACE")
        self.writes += 1
        sent = ADIFParser().parse(fields["ADIF"])[0][0]
        old = next(k for k, r in self.log.items() if (r["CALL"], r["TIME_ON"]) == (sent["CALL"], sent["TIME_ON"]))
        new = str(int(old) + 100) if self.moves or self.copies else old
        if self.forgets:
            sent = {**sent, "GRIDSQUARE": self.log[old]["GRIDSQUARE"]}
        if not self.copies:
            self.log.pop(old)
        if self.star != "keep":
            sent["APP_QRZLOG_STATUS"] = "N"
        self.log[new] = {**sent, "APP_QRZLOG_LOGID": new}
        return {"RESULT": "REPLACE", "COUNT": "1", "LOGID": new}


class FakeWRL:
    def __init__(self, records):
        self.live = {r["APP_WRL_ID"]: dict(r) for r in records}
        self.error = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def fetch_contact(self, external_id):
        return {k: v for k, v in self.live[external_id].items() if v}

    def update_qso(self, external_id, changes, record=None):
        assert record["CALL"]
        if self.error == "refused":
            raise CloudProviderError("refused")
        self.live[external_id].update(changes)
        if self.error == "lost answer":
            raise CloudProviderError("timeout")


class FakeHRDLog(FakeWRL):
    def __init__(self):
        self.sent = []

    def update_qso(self, external_id, changes, record=None):
        self.sent.append((record["CALL"], dict(changes)))


@pytest.fixture
def setup(tmp_path, monkeypatch):
    online = OnlineService(credentials=CredentialStore(root=tmp_path), snapshots=CloudSnapshotStore(root=tmp_path))
    qrz = [
        qso("K1OK", APP_QRZLOG_LOGID="1", APP_QRZLOG_STATUS="N"),
        qso("K2STAR", APP_QRZLOG_LOGID="2", APP_QRZLOG_STATUS="C", LOTW_QSL_RCVD="Y"),
        qso("K3TWIN", APP_QRZLOG_LOGID="3"),
        qso("K3TWIN", "12:20:00", APP_QRZLOG_LOGID="4"),
        qso("K4ONLY", APP_QRZLOG_LOGID="5", APP_QRZLOG_STATUS="S"),
    ]
    wrl = [
        qso(c, APP_WRL_ID="id-" + c, APP_WRL_OTHER_ACTIVITIES=PARK) for c in ("K1OK", "K2STAR", "K3TWIN")
    ]
    hrdlog, club = [qso("K1OK")], [qso("K1OK")]
    lotw = [qso("K1OK", QSL_RCVD="Y", GRIDSQUARE="EN53")]
    for provider, rows in (("QRZ", qrz), ("WRL", wrl), ("HRDLOG", hrdlog), ("CLUBLOG", club), ("LOTW", lotw)):
        online.snapshots.save(provider, rows, FULL)
    QSOManagerWorkspace.invalidate_cache()
    fakes = {"QRZ": FakeQRZ(qrz), "WRL": FakeWRL(wrl), "HRDLOG": FakeHRDLog()}
    monkeypatch.setattr(online, "_adapter", lambda provider: fakes[provider])
    monkeypatch.setattr(online, "_configured", lambda provider: True)
    monkeypatch.setattr(QsoEditService, "_job", None)
    service = QsoEditService(online, sleep=lambda _s: None)
    yield service, fakes
    QSOManagerWorkspace.invalidate_cache()


def row_id(service, call, time="12:00:00"):
    rows = service.online._workspace()._cached()[0]
    return next(r["logical_id"] for r in rows if (r["call"], r["time"]) == (call, time))


def look(service, call, changes, **kwargs):
    plan = service.preview(row_id(service, call, **kwargs), changes)
    return plan, {t["provider"]: t for t in plan["targets"]}


def save(service, call, changes, targets):
    plan = service.preview(row_id(service, call), changes)
    job = service.apply(plan["logical_id"], changes, targets, plan["token"], confirm=True, background=False)
    return job, {t["provider"]: t for t in job["targets"]}


def snapshot(service, provider, call):
    return next(r for r in service.snapshots.load(provider)["records"] if r["CALL"] == call)


def test_the_preview_tells_what_changes_in_each_logbook(setup):
    service, _ = setup
    plan, targets = look(service, "K1OK", {"GRIDSQUARE": "en63ab", "CNTY": "WI,Dane", "NAME": "João"})
    assert plan["changes"]["GRIDSQUARE"] == "EN63ab"
    assert [c["field"] for c in targets["QRZ"]["changes"]] == ["GRIDSQUARE", "CNTY", "NAME"]
    assert targets["QRZ"]["changes"][2]["to"] == "Joao"
    assert targets["WRL"]["changes"][1] == {"field": "NAME", "from": "", "to": "João"}
    assert [x["field"] for x in targets["WRL"]["left_out"]] == ["CNTY"]
    assert {p: t["status"] for p, t in targets.items()} == {
        "QRZ": "ready", "WRL": "ready", "HRDLOG": "ready", "CLUBLOG": "unsupported", "LOTW": "unsupported",
    }
    assert any("EN53" in note for note in plan["notes"])


def test_the_star_at_risk_is_shown_and_qrz_is_not_ticked(setup):
    service, _ = setup
    _, targets = look(service, "K2STAR", {"GRIDSQUARE": "EN63"})
    assert "estrela" in targets["QRZ"]["risk"] and not targets["QRZ"]["selected"] and targets["WRL"]["selected"]
    _, targets = look(service, "K4ONLY", {"GRIDSQUARE": "EN63"})
    assert "“S”" in targets["QRZ"]["risk"]
    assert targets["WRL"]["status"] == "absent"
    _, targets = look(service, "K1OK", {"GRIDSQUARE": "EN63"})
    assert targets["QRZ"]["risk"] is None and targets["QRZ"]["selected"]


def test_a_twin_qso_blocks_the_qrz_api_but_not_wrl(setup):
    service, _ = setup
    _, targets = look(service, "K3TWIN", {"GRIDSQUARE": "EN63"})
    assert targets["QRZ"]["status"] == "blocked" and targets["WRL"]["status"] == "ready"
    plan = service.preview(row_id(service, "K3TWIN"), {"GRIDSQUARE": "EN63"})
    with pytest.raises(ValueError):
        service.apply(plan["logical_id"], {"GRIDSQUARE": "EN63"}, ["QRZ"], plan["token"], confirm=True, background=False)


@pytest.mark.parametrize("changes", [
    {}, {"CALL": "K9X"}, {"GRIDSQUARE": "ZZ99"}, {"STATE": "Wisconsin"}, {"CNTY": "Dane"}, {"IOTA": "SA24"},
    {"CQZ": "41"}, {"NAME": "a\nb"},
])
def test_invalid_values_are_refused(setup, changes):
    service, _ = setup
    with pytest.raises(ValueError):
        look(service, "K1OK", changes)


def test_values_a_logbook_cannot_store_are_left_out(setup):
    service, _ = setup
    record = {**snapshot(service, "QRZ", "K1OK"), "COUNTRY": "Germany", "IOTA": "EU-005"}
    service.snapshots.save("QRZ", [record], FULL)
    _, targets = look(service, "K1OK", {"STATE": "Bayern", "IOTA": ""})
    assert [x["field"] for x in targets["QRZ"]["left_out"]] == ["IOTA"]
    assert [x["field"] for x in targets["WRL"]["left_out"]] == ["STATE"]


def test_it_writes_everywhere_updates_the_copies_and_can_be_undone(setup):
    service, fakes = setup
    changes = {"GRIDSQUARE": "EN63", "IOTA": "NA-001"}
    built = AwardMasterSession(service.snapshots).signature()
    job, targets = save(service, "K1OK", changes, ["QRZ", "WRL", "HRDLOG"])
    assert job["status"] == "succeeded" and {t["state"] for t in targets.values()} == {"written"}
    assert fakes["QRZ"].log["1"]["GRIDSQUARE"] == "EN63" and fakes["QRZ"].log["1"]["STATE"] == "WI"
    assert fakes["WRL"].live["id-K1OK"]["IOTA"] == "NA-001"
    assert fakes["HRDLOG"].sent == [("K1OK", {"GRIDSQUARE": "EN63"})]
    for provider in ("QRZ", "WRL", "HRDLOG"):
        assert snapshot(service, provider, "K1OK")["GRIDSQUARE"] == "EN63"
    # The Master must be built again from the corrected copy.
    assert AwardMasterSession(service.snapshots).signature() != built

    batch = service.history()[0]
    assert batch["call"] == "K1OK" and not batch["undone"] and len(batch["targets"]) == 3
    assert service.undo(batch["batch"])["dry_run"]
    service.undo(batch["batch"], confirm=True, background=False)
    assert fakes["QRZ"].log["1"]["GRIDSQUARE"] == "EN94" and fakes["WRL"].live["id-K1OK"]["GRIDSQUARE"] == "EN94"
    assert snapshot(service, "HRDLOG", "K1OK")["GRIDSQUARE"] == "EN94"
    assert service.history()[0]["undone"]
    with pytest.raises(LookupError):
        service.undo(batch["batch"], confirm=True, background=False)


def test_nothing_is_written_without_confirmation_or_from_an_old_preview(setup):
    service, fakes = setup
    plan, _ = look(service, "K1OK", {"GRIDSQUARE": "EN63"})
    args = (plan["logical_id"], {"GRIDSQUARE": "EN63"})
    assert service.apply(*args, ["QRZ"], plan["token"])["dry_run"]
    for targets, token in ((["QRZ"], "old"), ([], plan["token"]), (["CLUBLOG"], plan["token"])):
        with pytest.raises(ValueError):
            service.apply(*args, targets, token, confirm=True, background=False)
    assert fakes["QRZ"].writes == 0 and service.history() == []


def test_a_value_changed_online_since_the_download_is_left_alone(setup):
    service, fakes = setup
    fakes["WRL"].live["id-K1OK"]["GRIDSQUARE"] = "EN10"
    fakes["QRZ"].log["1"]["APP_QRZLOG_STATUS"] = "C"
    job, targets = save(service, "K1OK", {"GRIDSQUARE": "EN63"}, ["QRZ", "WRL"])
    assert job["status"] == "completed_with_errors"
    assert {t["state"] for t in targets.values()} == {"skipped"} and "estrela" in targets["QRZ"]["message"]
    assert fakes["QRZ"].writes == 0 and fakes["WRL"].live["id-K1OK"]["GRIDSQUARE"] == "EN10"


@pytest.mark.parametrize("star,warned,status", [("back", False, "C"), ("lost", True, "N")])
def test_it_waits_to_tell_whether_the_star_survived(setup, star, warned, status):
    service, fakes = setup
    fakes["QRZ"].star = star
    _, targets = save(service, "K2STAR", {"GRIDSQUARE": "EN63"}, ["QRZ"])
    assert targets["QRZ"]["state"] == "written"
    assert any("não voltou" in w for w in targets["QRZ"]["warnings"]) == warned
    assert snapshot(service, "QRZ", "K2STAR")["APP_QRZLOG_STATUS"] == status


def test_the_undo_follows_a_qso_that_got_a_new_number(setup):
    service, fakes = setup
    fakes["QRZ"].moves = True
    save(service, "K1OK", {"GRIDSQUARE": "EN63"}, ["QRZ"])
    assert snapshot(service, "QRZ", "K1OK")["APP_QRZLOG_LOGID"] == "101"
    service.undo(service.history()[0]["batch"], confirm=True, background=False)
    assert [r["GRIDSQUARE"] for r in fakes["QRZ"].log.values() if r["CALL"] == "K1OK"] == ["EN94"]


def test_a_copy_made_by_qrz_is_reported(setup):
    service, fakes = setup
    fakes["QRZ"].copies = True
    _, targets = save(service, "K1OK", {"GRIDSQUARE": "EN63"}, ["QRZ"])
    assert targets["QRZ"]["state"] == "error" and "101" in targets["QRZ"]["message"]
    assert snapshot(service, "QRZ", "K1OK")["GRIDSQUARE"] == "EN94"


def test_a_value_the_logbook_did_not_store_is_an_error(setup):
    service, fakes = setup
    fakes["QRZ"].forgets = True
    _, targets = save(service, "K1OK", {"GRIDSQUARE": "EN63", "NAME": "Ana"}, ["QRZ"])
    assert targets["QRZ"]["state"] == "error" and "grid ficou EN94" in targets["QRZ"]["message"]
    # The name was stored, so the undo stays available.
    assert not service.history()[0]["undone"]


def test_a_failure_in_one_logbook_does_not_stop_the_others(setup):
    service, fakes = setup
    fakes["WRL"].error = "refused"
    _, targets = save(service, "K1OK", {"GRIDSQUARE": "EN63"}, ["QRZ", "WRL"])
    assert (targets["QRZ"]["state"], targets["WRL"]["state"]) == ("written", "error")
    assert [t["provider"] for t in service.history()[0]["targets"]] == ["QRZ"]


def test_a_write_whose_answer_was_lost_is_checked_on_the_logbook(setup):
    service, fakes = setup
    fakes["WRL"].error = "lost answer"
    _, targets = save(service, "K1OK", {"GRIDSQUARE": "EN63"}, ["WRL"])
    assert targets["WRL"]["state"] == "written"


def test_the_form_shows_every_logbook_and_what_lotw_confirms(setup):
    service, _ = setup
    form = service.form(row_id(service, "K1OK"))
    grid = next(f for f in form["fields"] if f["field"] == "GRIDSQUARE")
    assert (grid["value"], grid["lotw"], grid["differs"]) == ("EN94", "EN53", False)
    assert set(grid["values"]) == {"QRZ", "WRL", "HRDLOG", "CLUBLOG"}


def test_the_api_answers(setup, monkeypatch):
    service, _ = setup
    monkeypatch.setattr("app.api.qso_edit.QsoEditService", lambda: service)
    client = TestClient(app)
    logical_id = row_id(service, "K1OK")
    assert client.get(f"/api/product/edit/form/{logical_id}").status_code == 200
    body = {"logical_id": logical_id, "changes": {"GRIDSQUARE": "EN63"}}
    plan = client.post("/api/product/edit/preview", json=body).json()
    answer = client.post("/api/product/edit/apply", json={**body, "targets": ["WRL"], "token": plan["token"]})
    assert answer.json()["dry_run"]
    assert client.post("/api/product/edit/preview", json={**body, "changes": {"GRIDSQUARE": "X"}}).status_code == 409
    assert client.post("/api/product/edit/history/zz/undo", json={}).status_code == 404
