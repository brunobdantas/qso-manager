import json

import pytest

from app.adapters.cloud_logs import CloudProviderError, CloudRateLimitError, WRLCloudAdapter
from app.services.alignment_service import AlignmentService
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.online_service import OnlineService
from app.services.qso_manager_workspace import QSOManagerWorkspace

FULL = {"coverage": "API_FULL_SYNC"}


def qso(call, grid, state="", **extra):
    row = {
        "CALL": call, "QSO_DATE": "2026-11-10", "TIME_ON": "12:00:00", "BAND": "15M", "MODE": "FT8",
        "GRIDSQUARE": grid, "STATE": state, "COUNTRY": "United States", **extra,
    }
    return {k: v for k, v in row.items() if v}


# call: (QRZ, WRL, LoTW)
CASES = {
    "K1OK": (("EN94",), ("EN84",), ("EN94WJ",)),
    "K2OPEN": (("CN85",), ("FN31PR",), None),
    "K3QRZ": (("EM83",), ("EM74",), ("EM74AA",)),
    "K4DEF": (("JN62KS",), ("JN45",), None),
    "K5BAD": (("GRID",), ("FN31",), None),
    "K6STATE": (("FN31", "NY"), ("FN31", "SC"), ("FN31", "NY")),
    "K7TEXT": (("FN31", "D"), ("FN31", "NRW"), None),
    "K8SAME": (("FN31",), ("FN31",), None),
    "K9SUB": (("EM74ED",), ("EM74CE",), ("EM74CE",)),
}


class FakeWRL:
    def __init__(self, records):
        self.live = {r["APP_WRL_ID"]: dict(r) for r in records}
        self.updates = []
        self.fail = set()
        self.forget = set()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def fetch_contact(self, external_id):
        return dict(self.live[external_id])

    def update_qso(self, external_id, changes, record=None):
        if external_id in self.fail:
            raise CloudProviderError("refused")
        self.updates.append((external_id, dict(changes)))
        if external_id not in self.forget:
            self.live[external_id].update(changes)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    online = OnlineService(credentials=CredentialStore(root=tmp_path), snapshots=CloudSnapshotStore(root=tmp_path))
    wrl = [qso(c, *v[1], APP_WRL_ID="id-" + c) for c, v in CASES.items()]
    online.snapshots.save("QRZ", [qso(c, *v[0], APP_QRZLOG_LOGID=str(i)) for i, (c, v) in enumerate(CASES.items(), 1)], FULL)
    online.snapshots.save("WRL", wrl, FULL)
    online.snapshots.save("LOTW", [qso(c, *v[2], QSL_RCVD="Y") for c, v in CASES.items() if v[2]], FULL)
    QSOManagerWorkspace.invalidate_cache()
    fake = FakeWRL(wrl)
    monkeypatch.setattr(online, "_adapter", lambda provider: fake)
    monkeypatch.setattr(AlignmentService, "_job", None)
    yield AlignmentService(online, sleep=lambda _s: None), fake
    QSOManagerWorkspace.invalidate_cache()


def calls(service, group):
    return sorted(i["call"] for i in service.plan()["groups"][group])


def ids(service, group):
    return [i["item_id"] for i in service.plan()["groups"][group]]


def test_lotw_decides_which_qrz_values_may_be_copied(setup):
    service, _ = setup
    assert calls(service, "confirmed") == ["K1OK", "K6STATE"]
    assert calls(service, "unproven") == ["K2OPEN"]
    reasons = {i["call"]: i["reason"] for i in service.plan()["groups"]["review"]}
    assert reasons == {
        "K3QRZ": "lotw_disagrees", "K4DEF": "default_grid", "K5BAD": "invalid", "K9SUB": "lotw_disagrees",
    }


def test_each_qso_gets_its_own_value_and_the_batch_can_be_undone(setup):
    service, wrl = setup
    before = {k: dict(v) for k, v in wrl.live.items()}
    downloaded = service.snapshots.summary("WRL")["downloaded_at"]
    job = service.start(ids(service, "confirmed"), confirm=True, background=False)
    assert (job["status"], job["updated"]) == ("succeeded", 2)
    assert sorted(wrl.updates) == [("id-K1OK", {"GRIDSQUARE": "EN94"}), ("id-K6STATE", {"STATE": "NY"})]
    # The local copy shows it at once, without pretending to be a new download.
    assert calls(service, "confirmed") == []
    assert service.snapshots.summary("WRL")["downloaded_at"] == downloaded

    batch = service.history()[0]
    assert (batch["total"], batch["undone"]) == (2, 0)
    service.start_undo(batch["batch"], confirm=True, background=False)
    assert wrl.live == before
    assert service.history()[0]["undone"] == 2
    with pytest.raises(LookupError):
        service.start_undo(batch["batch"], confirm=True, background=False)


def test_nothing_is_written_without_confirmation_or_from_an_old_list(setup):
    service, wrl = setup
    assert service.start(ids(service, "confirmed"))["dry_run"]
    with pytest.raises(ValueError):
        service.start(ids(service, "review"), confirm=True, background=False)
    with pytest.raises(ValueError):
        service.start(["unknown"], confirm=True, background=False)
    assert wrl.updates == [] and service.history() == []


@pytest.mark.parametrize("field,value", [("GRIDSQUARE", "AA11"), ("CALL", "K0NEW")])
def test_a_qso_changed_on_wrl_since_the_download_is_left_alone(setup, field, value):
    service, wrl = setup
    wrl.live["id-K1OK"][field] = value
    job = service.start(ids(service, "confirmed"), confirm=True, background=False)
    assert job["updated"] == 1 and [s["call"] for s in job["skipped"]] == ["K1OK"]
    assert wrl.live["id-K1OK"][field] == value


def test_undo_does_not_overwrite_a_later_edit(setup):
    service, wrl = setup
    service.start(ids(service, "confirmed"), confirm=True, background=False)
    wrl.live["id-K1OK"]["GRIDSQUARE"] = "FN42"
    job = service.start_undo(service.history()[0]["batch"], confirm=True, background=False)
    assert job["updated"] == 1 and wrl.live["id-K1OK"]["GRIDSQUARE"] == "FN42"


def test_a_first_failure_stops_the_run(setup):
    service, wrl = setup
    wrl.fail = set(wrl.live)
    job = service.start(ids(service, "confirmed"), confirm=True, background=False)
    assert job["stopped"] and job["processed"] == 1 and job["updated"] == 0


def test_a_write_that_wrl_did_not_keep_is_an_error_and_stays_undoable(setup):
    service, wrl = setup
    wrl.forget = {"id-K1OK"}
    chosen = [i["item_id"] for i in service.plan()["groups"]["confirmed"] if i["call"] == "K1OK"]
    job = service.start(chosen, confirm=True, background=False)
    assert "GRIDSQUARE" in job["errors"][0]["error"] and job["updated"] == 0
    assert calls(service, "confirmed") == ["K1OK", "K6STATE"]
    assert service.history()[0]["total"] == 1


def test_the_old_value_is_on_disk_before_the_write(setup, monkeypatch):
    service, wrl = setup
    seen = []

    def crash(external_id, changes, record=None):
        journal = next(service.journals.glob("*.jsonl")).read_text(encoding="utf-8").splitlines()
        seen.append(json.loads(journal[-1]))
        raise KeyboardInterrupt

    monkeypatch.setattr(wrl, "update_qso", crash)
    with pytest.raises(KeyboardInterrupt):
        service.start(ids(service, "confirmed")[:1], confirm=True, background=False)
    assert seen[0]["event"] == "intent" and seen[0]["before"]


def test_wrl_contact_is_read_by_id():
    adapter = WRLCloudAdapter({"api_key": "x"})
    adapter._request = lambda method, path: {"data": {"id": "a", "call": "K1OK", "gridsquare": "EN84"}}
    assert adapter.fetch_contact("a")["GRIDSQUARE"] == "EN84"
    with pytest.raises(CloudProviderError):
        adapter.fetch_contact("b")


@pytest.fixture
def filling(setup):
    """The same service, with QSOs where WRL has less than QRZ."""
    service, wrl = setup
    cases = {
        # call: (QRZ, WRL)
        "K1LONG": (qso("K1LONG", "EN94WJ", "MN", IOTA="NA-067", DXCC="291"), qso("K1LONG", "EN94")),
        "K2SAME": (qso("K2SAME", "EN94", "MN"), qso("K2SAME", "EN94WJ", "MN")),
        "PY2X": (qso("PY2X", "GH49EQ", "SÃ", COUNTRY="Brazil", IOTA="AF-001", DXCC="108"), qso("PY2X", "GH49")),
        "I2X": (qso("I2X", "JN45", "IT", COUNTRY="Italy", IOTA="none"), qso("I2X", "JN45")),
        "K6BOTH": (qso("K6BOTH", "CN85", "OR"), qso("K6BOTH", "FN31")),
    }
    contacts = [{**v[1], "APP_WRL_ID": "id-" + c, "APP_WRL_DXCC": 291} for c, v in cases.items()]
    service.snapshots.save("QRZ", [{**v[0], "APP_QRZLOG_LOGID": str(i)} for i, v in enumerate(cases.values(), 1)], FULL)
    service.snapshots.save("WRL", contacts, FULL)
    service.snapshots.save("LOTW", [], FULL)
    QSOManagerWorkspace.invalidate_cache()
    wrl.live = {r["APP_WRL_ID"]: dict(r) for r in contacts}
    return service, wrl


def filled(service):
    return {i["call"]: {c["field"]: c["to"] for c in i["changes"]} for i in service.plan()["groups"]["fill"]}


def test_only_trustworthy_values_fill_what_wrl_lacks(filling):
    service, _ = filling
    assert filled(service) == {
        "K1LONG": {"GRIDSQUARE": "EN94WJ", "STATE": "MN", "IOTA": "NA-067"},
        "K6BOTH": {"STATE": "OR"},
    }


@pytest.mark.parametrize("call, dxcc, iota, kept", [
    ("T77NC", "278", "EU-155", False),  # San Marino has no islands
    ("IW4BPE", "248", "EU-155", True),
    ("EB5AG", "281", "EU-093", False),  # cleared by hand, and QRZ brings it back
    ("EA5XX", "281", "EU-093", True),
])
def test_wrong_iotas_that_qrz_still_returns_stay_out(filling, call, dxcc, iota, kept):
    service, _ = filling
    service.snapshots.save("QRZ", [{**qso(call, "", "", IOTA=iota, DXCC=dxcc), "APP_QRZLOG_LOGID": "1"}], FULL)
    service.snapshots.save("WRL", [{**qso(call, "", ""), "APP_WRL_ID": "x", "APP_WRL_DXCC": int(dxcc)}], FULL)
    QSOManagerWorkspace.invalidate_cache()
    assert filled(service) == ({call: {"IOTA": iota}} if kept else {})


def test_longer_grids_are_written_after_the_empty_fields(filling, monkeypatch):
    service, _ = filling
    service.snapshots.save("QRZ", [
        {**qso("K1GRID", "EN94WJ", "MN"), "APP_QRZLOG_LOGID": "1"}, {**qso("K2STATE", "EN94", "MN"), "APP_QRZLOG_LOGID": "2"},
    ], FULL)
    service.snapshots.save("WRL", [
        {**qso("K1GRID", "EN94", "MN"), "APP_WRL_ID": "a"}, {**qso("K2STATE", "EN94"), "APP_WRL_ID": "b"},
    ], FULL)
    QSOManagerWorkspace.invalidate_cache()
    sent = []
    monkeypatch.setattr(service, "_launch", lambda kind, batch, entries, *rest: sent.extend(e["call"] for e in entries))
    ids = {i["call"]: i["item_id"] for i in service.plan()["groups"]["fill"]}
    service.start([ids["K1GRID"], ids["K2STATE"]], confirm=True)
    assert sent == ["K2STATE", "K1GRID"]


def test_iota_waits_for_a_download_that_reads_it(filling):
    service, _ = filling
    rows = service.snapshots.load("WRL")["records"]
    service.snapshots.save("WRL", [{k: v for k, v in r.items() if k != "APP_WRL_DXCC"} for r in rows], FULL)
    QSOManagerWorkspace.invalidate_cache()
    assert "IOTA" not in filled(service)["K1LONG"]


def test_a_qso_in_two_groups_is_written_once_and_undone_whole(filling):
    service, wrl = filling
    before = {k: dict(v) for k, v in wrl.live.items()}
    chosen = ids(service, "fill") + ids(service, "unproven")
    assert len(chosen) == 3
    job = service.start(chosen, confirm=True, background=False)
    assert (job["status"], job["total"], job["updated"]) == ("succeeded", 2, 2)
    assert ("id-K6BOTH", {"STATE": "OR", "GRIDSQUARE": "CN85"}) in wrl.updates
    assert filled(service) == {}
    service.start_undo(service.history()[0]["batch"], confirm=True, background=False)
    assert {k: {f: v for f, v in r.items() if v} for k, r in wrl.live.items()} == before


@pytest.mark.parametrize("wait,updated", [(30, 2), (None, 1), (40000, 1)])
def test_the_minute_limit_is_waited_for_and_the_day_limit_ends_the_run(filling, monkeypatch, wait, updated):
    service, wrl = filling
    real, tries = wrl.update_qso, []

    def limited(external_id, changes, record=None):
        tries.append(external_id)
        if len(tries) == 2:
            raise CloudRateLimitError("limit", wait)
        real(external_id, changes)

    monkeypatch.setattr(wrl, "update_qso", limited)
    job = service.start(ids(service, "fill"), confirm=True, background=False)
    assert job["updated"] == updated and job["errors"] == []
    assert bool(job["stopped"]) == (updated == 1)
    assert len(filled(service)) == 2 - updated


def test_wrl_iota_keeps_the_other_activities():
    adapter = WRLCloudAdapter({"api_key": "x"})
    sent = []
    contact = {"id": "a", "call": "K1OK", "dxcc": 291, "theirActivities": [
        {"type": "POTA", "ref": "US-0662", "name": "Park", "isPrimary": True},
        {"type": "IOTA", "ref": "NA-001", "name": "Island", "isPrimary": False},
    ]}

    def request(method, path, json=None):
        sent.append(json)
        return {"data": contact}

    adapter._request = request
    live = adapter.fetch_contact("a")
    assert live["IOTA"] == "NA-001" and live["APP_WRL_DXCC"] == 291
    park = {"type": "POTA", "ref": "US-0662", "isPrimary": True}
    adapter.update_qso("a", {"IOTA": "NA-067"}, record=live)
    assert sent[-1] == {"theirActivities": [park, {"type": "IOTA", "ref": "NA-067"}]}
    adapter.update_qso("a", {"IOTA": ""}, record=live)
    assert sent[-1] == {"theirActivities": [park]}
    with pytest.raises(CloudProviderError):
        adapter.update_qso("a", {"IOTA": "NA-067"})
