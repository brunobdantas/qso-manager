"""Review list, block reads/writes and the optional routine for eQSL -> QRZ."""
from __future__ import annotations

from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode

import httpx
import pytest

from app.adapters.cloud_logs import CloudProviderError
from app.adapters.qrz_cloud import (
    QRZAuthError,
    QRZCloudAdapter,
    QRZDuplicateError,
    QRZTransportError,
    QRZVerificationError,
)
from app.services import eqsl_auto_service
from app.services.eqsl_auto_service import EqslAutoRoutine
from app.services.eqsl_qrz_sync_service import EqslQrzSyncService
from tests.test_eqsl_qrz_sync import FakeQRZAdapter, adif_record, build_service, eqsl, qrz, run_batch


@pytest.fixture(autouse=True)
def no_delay(monkeypatch):
    monkeypatch.setattr(EqslQrzSyncService, "INTER_QSO_DELAY_SECONDS", 0)


def review(tmp_path, qrz_rows, eqsl_rows):
    plan = build_service(tmp_path, qrz_rows, eqsl_rows).plan()
    return plan, [(r["call"], r["logid"], r["time_eqsl"], r["confidence"]) for r in plan["review"]]


def unmatched(plan):
    return {g["reason"]: [row["call"] for row in g["items"]] for g in plan["unmatched_groups"] if g["count"]}


def test_review_pairs_a_clock_a_few_minutes_off(tmp_path):
    plan, rows = review(
        tmp_path,
        [qrz("K1AA", "12:00:00", "1"), qrz("K1BB", "12:00:00", "2")],
        [eqsl("K1AA", "12:04:00", "20260914"), eqsl("K1BB", "12:06:00", "20260914")],
    )
    assert plan["candidates"] == []
    assert rows == [("K1AA", "1", "12:04", "UNIQUE")]
    assert unmatched(plan) == {"TIME": ["K1BB"]}


def test_review_takes_the_nearest_of_two_repeated_qsos(tmp_path):
    plan, rows = review(
        tmp_path,
        [qrz("K1AA", "12:00:00", "1"), qrz("K1AA", "12:01:00", "2")],
        [eqsl("K1AA", "12:01:00", "20260914")],
    )
    assert plan["candidates"] == []
    assert rows == [("K1AA", "2", "12:01", "NEAREST")]


def test_review_does_not_reuse_a_card_the_repeated_qso_already_has(tmp_path):
    plan, rows = review(
        tmp_path,
        [
            qrz("K1AA", "12:00:00", "1", received="Y", received_date="20260914"),
            qrz("K1AA", "12:01:00", "2"),
        ],
        [eqsl("K1AA", "12:01:00", "20260914")],
    )
    assert plan["candidates"] == [] and rows == []


def test_review_offers_both_options_on_a_tie_but_applies_only_one(tmp_path):
    rows = [qrz("K1AA", "12:00:00", "1"), qrz("K1AA", "12:02:00", "2")]
    fake = FakeQRZAdapter(rows)
    service = build_service(tmp_path, rows, [eqsl("K1AA", "12:01:00", "20260914")], lambda _c: fake)
    pairs = service.plan()["review"]
    assert {(p["logid"], p["confidence"]) for p in pairs} == {("1", "TIE"), ("2", "TIE")}
    with pytest.raises(CloudProviderError, match="só um par"):
        service.apply(confirm=True, pair_ids=[p["pair_id"] for p in pairs])
    assert fake.replace_order == []


def test_review_pairs_across_midnight(tmp_path):
    _plan, rows = review(
        tmp_path,
        [qrz("K1AA", "23:59:00", "1", date="2026-09-13")],
        [eqsl("K1AA", "00:01:00", "20260915", date="2026-09-14")],
    )
    assert rows == [("K1AA", "1", "00:01", "UNIQUE")]


def test_cards_without_a_pair_are_separated_by_reason(tmp_path):
    swl = {**eqsl("K1SW", "12:00:00", "20260914"), "APP_EQSL_SWL": "Y"}
    plan, rows = review(
        tmp_path,
        [
            qrz("K1MO", "12:00:00", "1", mode="CW"),
            qrz("K1BA", "12:00:00", "2", band="10M"),
            qrz("K1SW", "12:00:00", "3"),
            qrz("K1GE", "12:00:00", "4", mode="FT4"),
        ],
        [
            eqsl("K1MO", "12:00:00", "20260914"),
            eqsl("K1BA", "12:00:00", "20260914"),
            eqsl("K1NO", "12:00:00", "20260914"),
            eqsl("K1GE", "12:00:00", "20260914", mode="MFSK"),
            swl,
        ],
    )
    # A listener's report never confirms a contact, not even a perfect match.
    assert plan["candidates"] == []
    assert rows == [("K1GE", "4", "12:00", "MODE")]
    assert unmatched(plan) == {"SWL": ["K1SW"], "MODE": ["K1MO"], "BAND": ["K1BA"], "ABSENT": ["K1NO"]}


def test_apply_writes_only_the_approved_pairs(tmp_path):
    rows = [qrz("K1AA", "12:00:00", "1"), qrz("K1BB", "13:00:00", "2"), qrz("K1CC", "14:00:00", "3")]
    cards = [
        eqsl("K1AA", "12:04:00", "20260914"),
        eqsl("K1BB", "13:04:00", "20260914"),
        eqsl("K1CC", "14:00:00", "20260914"),
    ]
    fake = FakeQRZAdapter(rows)
    service = build_service(tmp_path, rows, cards, lambda _c: fake)
    chosen = next(p for p in service.plan()["review"] if p["call"] == "K1BB")

    preview = service.apply(pair_ids=[chosen["pair_id"]])
    assert preview["dry_run"] and preview["attempted"] == 1 and fake.replace_order == []

    result = service.apply(confirm=True, pair_ids=[chosen["pair_id"]])
    assert result["updated"] == 1 and fake.replace_order == ["2"]
    assert fake.records["2"]["EQSL_QSLRDATE"] == "20260914"
    # Approving it twice, or from an old screen, writes nothing.
    with pytest.raises(CloudProviderError, match="não está"):
        service.apply(confirm=True, pair_ids=[chosen["pair_id"]])
    assert fake.replace_order == ["2"]


def test_ignored_pairs_stay_hidden_until_restored(tmp_path):
    service = build_service(
        tmp_path, [qrz("K1AA", "12:00:00", "1")], [eqsl("K1AA", "12:04:00", "20260914")]
    )
    key = service.plan()["review"][0]["pair_id"]
    assert service.set_ignored([key, "unknown"])["changed"] == 1
    plan = service.plan()
    assert plan["review"] == [] and plan["ignored"][0]["call"] == "K1AA"
    with pytest.raises(CloudProviderError):
        service.apply(confirm=True, pair_ids=[key])
    assert service.set_ignored([key], ignored=False)["changed"] == 1
    assert service.plan()["review"][0]["pair_id"] == key


def test_writes_grow_from_canary_to_full_blocks(tmp_path, monkeypatch):
    fake, service = run_batch(tmp_path, monkeypatch, 24)
    assert service.apply(confirm=True)["updated"] == 24
    assert [len(block) for block in fake.blocks] == [1, 3, 20]


def test_a_block_never_risks_more_confirmed_qsos_than_the_limit(tmp_path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 20, status="C", drops_status=[str(800 + i) for i in range(20)]
    )
    result = service.apply(confirm=True)
    assert len(result["confirmation_lost"]) == EqslQrzSyncService.MAX_CONFIRMATIONS_LOST
    assert result["updated"] == 3 and len(result["held_confirmed"]) == 17


def test_a_doubtful_write_goes_back_to_one_at_a_time(tmp_path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 8, write_errors={"802": QRZVerificationError("read back differs")}
    )
    result = service.apply(confirm=True)
    assert result["updated"] == 7
    assert [len(block) for block in fake.blocks] == [1, 3, 1, 3]


def test_qsos_after_a_lost_connection_are_tried_again(tmp_path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 6, write_errors={"801": QRZTransportError("timeout")}
    )
    result = service.apply(confirm=True)
    assert result["updated"] == 5 and [e["logid"] for e in result["errors"]] == ["801"]
    assert fake.write_attempts.count("801") == 1


class QRZServer:
    """HTTP double of the QRZ endpoint, counting requests."""

    def __init__(self, rows, blocks=True, skip=(), copies=(), moves=False):
        self.copies, self.moves = set(copies), moves
        self.rows = {str(r["APP_QRZLOG_LOGID"]): dict(r) for r in rows}
        self.blocks, self.skip, self.calls, self.auth = blocks, set(skip), [], True

    def __call__(self, request):
        form = {k: v[-1] for k, v in parse_qs(request.content.decode()).items()}
        option = form.get("OPTION", "")
        self.calls.append((form["ACTION"], option))
        if not self.auth:
            return httpx.Response(200, text=urlencode({"RESULT": "AUTH", "REASON": "invalid key"}))
        if form["ACTION"] == "INSERT":
            from app.adif.parser import ADIFParser
            row = ADIFParser().parse(form["ADIF"])[0][0]
            if row["CALL"] in self.copies:
                new = str(900 + len(self.rows))
                self.rows[new] = {**row, "APP_QRZLOG_LOGID": new}
                if self.moves:
                    self.rows = {k: r for k, r in self.rows.items() if k == new or r["CALL"] != row["CALL"]}
                return httpx.Response(200, text=f"RESULT=OK&COUNT=1&LOGID={new}")
            old = next(r for r in self.rows.values() if r["CALL"] == row["CALL"])
            old.update(row)
            return httpx.Response(200, text=f"RESULT=REPLACE&COUNT=1&LOGID={old['APP_QRZLOG_LOGID']}")
        ids = option.split("LOGIDS:")[1].split(",")[0].split("+")
        if len(ids) > 1 and not self.blocks:
            return httpx.Response(200, text="RESULT=FAIL&REASON=no result")
        found = [self.rows[i] for i in ids if i in self.rows and not (len(ids) > 1 and i in self.skip)]
        if not found:
            return httpx.Response(200, text="RESULT=FAIL&REASON=no result")
        return httpx.Response(200, text="RESULT=OK&ADIF=" + "\n".join(adif_record(r) for r in found))

    def adapter(self):
        return QRZCloudAdapter({"api_key": "K"}, client=httpx.Client(transport=httpx.MockTransport(self)))


ROWS = [qrz(f"K{i}AA", "12:00:00", str(i)) for i in range(1, 5)]


def test_fetch_many_reads_a_block_in_one_request():
    server = QRZServer(ROWS)
    out = server.adapter().fetch_many(["1", "2", "3", "4"])
    assert [out[k]["record"]["CALL"] for k in ("1", "2", "3", "4")] == ["K1AA", "K2AA", "K3AA", "K4AA"]
    assert server.calls == [("FETCH", "LOGIDS:1+2+3+4,TYPE:ADIF")]


def test_fetch_many_reads_one_by_one_what_the_block_left_out():
    server = QRZServer(ROWS, skip={"3"})
    out = server.adapter().fetch_many(["1", "2", "3", "99"])
    assert out["3"]["record"]["CALL"] == "K3AA"
    assert isinstance(out["99"], CloudProviderError)
    assert len(server.calls) == 3


def test_fetch_many_gives_up_on_blocks_when_qrz_does_not_answer_them():
    server = QRZServer(ROWS, blocks=False)
    adapter = server.adapter()
    assert len(adapter.fetch_many(["1", "2"])) == 2 and adapter.block_reads is False
    server.calls.clear()
    adapter.fetch_many(["3", "4"])
    assert [option for _a, option in server.calls] == ["LOGIDS:3,TYPE:ADIF", "LOGIDS:4,TYPE:ADIF"]


def test_fetch_many_raises_when_the_key_is_refused():
    server = QRZServer(ROWS)
    server.auth = False
    with pytest.raises(QRZAuthError):
        server.adapter().fetch_many(["1", "2"])


def test_replace_block_checks_each_qso_and_saves_requests():
    server = QRZServer(ROWS)
    change = {"EQSL_QSL_RCVD": "Y", "EQSL_QSLRDATE": "20260914"}
    items = [{"logid": str(i), "changes": change, "expected_fields": {"CALL": f"K{i}AA"}} for i in range(1, 5)]
    items[1]["expected_fields"]["CALL"] = "OTHER"
    out = server.adapter().replace_block(items, protected_fields=("CALL", "LOTW_QSL_RCVD"))
    assert [isinstance(r, dict) for r in out] == [True, False, True, True]
    assert server.rows["1"]["EQSL_QSL_RCVD"] == "Y" and server.rows["2"]["EQSL_QSL_RCVD"] == "N"
    assert len(server.calls) == 5  # one read, three writes, one read


@pytest.mark.parametrize("single", [True, False])
def test_a_copy_created_by_qrz_is_reported_with_its_logid(single):
    """CU7CL, 28/12/2026: QRZ kept the original and stored a second record."""
    adapter = QRZServer(ROWS, copies={"K2AA"}).adapter()
    change = {"EQSL_QSL_RCVD": "Y"}
    if single:
        with pytest.raises(QRZDuplicateError) as caught:
            adapter.replace_exact_fields("2", change)
        error = caught.value
    else:
        items = [{"logid": str(i), "changes": change, "expected_fields": {}} for i in (1, 2, 3)]
        first, error, third = adapter.replace_block(items)
        assert first["ok"] and third["ok"]
    assert isinstance(error, QRZDuplicateError)
    assert (error.original, error.copy) == ("2", "904")


def test_a_new_logid_is_accepted_when_the_original_is_gone():
    adapter = QRZServer(ROWS, copies={"K2AA"}, moves=True).adapter()
    assert adapter.replace_exact_fields("2", {"EQSL_QSL_RCVD": "Y"})["logid_after"] == "904"


def test_one_copy_is_reported_and_two_stop_the_run(tmp_path, monkeypatch):
    error = {str(800 + i): QRZDuplicateError(str(800 + i), str(900 + i)) for i in (2, 6)}
    fake, service = run_batch(tmp_path, monkeypatch, 12, write_errors={"802": error["802"]})
    result = service.apply(confirm=True)
    assert result["updated"] == 11 and not result["stopped"]
    assert [(d["logid"], d["copy_logid"]) for d in result["duplicates"]] == [("802", "902")]

    fake, service = run_batch(tmp_path / "b", monkeypatch, 12, write_errors=error)
    result = service.apply(confirm=True)
    assert result["stopped"] and len(result["duplicates"]) == 2


def test_the_original_of_a_copy_is_not_offered_again(tmp_path):
    plan, rows = review(
        tmp_path,
        [
            qrz("CU7CL", "18:57:00", "1", mode="FT2", status="C"),
            qrz("CU7CL", "18:57:00", "2", mode="FT2", received="Y", received_date="20260302"),
        ],
        [
            eqsl("CU7CL", "18:57:00", "20260302", mode="FT2"),
            eqsl("CU7CL", "18:58:00", "20260302", mode="FT2"),
        ],
    )
    assert plan["candidates"] == [] and rows == []


class RoutineService:
    def __init__(self, pending=1, plan_error=None, **result):
        self.pending, self.plan_error = pending, plan_error
        self.result = {"updated": pending, "errors": [], **result}
        self.applied = 0

    def eqsl_qrz_plan(self, refresh=False):
        if self.plan_error:
            raise CloudProviderError(self.plan_error)
        return {"summary": {"safe_updates": self.pending}}

    def eqsl_qrz_apply(self, confirm=False, limit=500):
        self.applied += 1
        return self.result


@pytest.fixture
def routine(tmp_path, monkeypatch):
    monkeypatch.setenv("QSO_MANAGER_DATA_DIR", str(tmp_path))
    clock = SimpleNamespace(now=1_800_000_000.0)
    monkeypatch.setattr(eqsl_auto_service, "time", SimpleNamespace(time=lambda: clock.now))

    def run(service, hours=24):
        clock.now += hours * 3600
        return EqslAutoRoutine.tick(lambda: service)

    return run


def test_routine_is_off_by_default_and_waits_a_full_interval(routine):
    service = RoutineService()
    assert EqslAutoRoutine.settings()["enabled"] is False
    assert routine(service)["started"] is False
    EqslAutoRoutine.configure(True, 24)
    assert routine(service, hours=23)["started"] is False
    assert routine(service, hours=1)["updated"] == 1
    assert routine(service, hours=1)["started"] is False
    assert service.applied == 1


@pytest.mark.parametrize("service", [
    RoutineService(confirmation_lost=[{"call": "K1AA"}]),
    RoutineService(errors=[{"call": "K1AA"}]),
    RoutineService(stopped="Três falhas"),
    RoutineService(pending=EqslAutoRoutine.MAX_PER_RUN + 1),
    RoutineService(plan_error="401 unauthorized"),
])
def test_routine_turns_itself_off_when_something_is_unusual(routine, service):
    EqslAutoRoutine.configure(True, 24)
    assert routine(service)["turned_off"]
    assert EqslAutoRoutine.settings()["enabled"] is False
    assert routine(service)["started"] is False


def test_routine_stays_on_when_only_a_star_was_lost(routine):
    EqslAutoRoutine.configure(True, 24)
    outcome = routine(RoutineService(confirmation_lost=[{"call": "K1AA", "lotw": True}]))
    assert outcome["stars_lost"] == 1 and outcome["turned_off"] is None
    assert EqslAutoRoutine.settings()["enabled"] is True


def test_routine_retries_a_failed_download_and_then_stops(routine):
    service = RoutineService(plan_error="connection timeout")
    EqslAutoRoutine.configure(True, 24)
    assert routine(service)["will_retry"]
    assert routine(service, hours=1)["will_retry"]
    assert routine(service, hours=1)["turned_off"]
    assert service.applied == 0
