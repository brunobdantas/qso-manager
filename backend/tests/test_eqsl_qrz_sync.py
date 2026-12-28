from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from urllib.parse import parse_qs, urlencode

import httpx
import pytest

from app.adapters.cloud_logs import CloudProviderError
from app.adapters.qrz_cloud import (
    QRZAuthError,
    QRZCloudAdapter,
    QRZTransportError,
    QRZVerificationError,
)
from app.services import eqsl_qrz_sync_service
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.eqsl_qrz_sync_service import EqslQrzSyncService


def qrz(
    call: str,
    time_on: str,
    logid: str,
    *,
    date: str = "2026-09-13",
    band: str = "15M",
    mode: str = "FT8",
    received: str = "N",
    received_date: str = "",
    status: str = "N",
    lotw_received: str = "N",
    lotw_date: str = "",
    contest: str = "",
):
    row = {
        "CALL": call,
        "QSO_DATE": date,
        "TIME_ON": time_on,
        "BAND": band,
        "MODE": mode,
        "APP_QRZLOG_LOGID": logid,
        "EQSL_QSL_RCVD": received,
        "APP_QRZLOG_STATUS": status,
        "LOTW_QSL_RCVD": lotw_received,
    }
    if received_date:
        row["EQSL_QSLRDATE"] = received_date
    if lotw_date:
        row["LOTW_QSLRDATE"] = lotw_date
    if contest:
        row["CONTEST_ID"] = contest
    return row


def eqsl(
    call: str,
    time_on: str,
    received_date: str | None,
    *,
    date: str = "2026-09-13",
    band: str = "15M",
    mode: str = "FT8",
):
    row = {
        "CALL": call,
        "QSO_DATE": date,
        "TIME_ON": time_on,
        "BAND": band,
        "MODE": mode,
        "EQSL_QSL_RCVD": "Y",
    }
    if received_date:
        row["EQSL_QSLRDATE"] = received_date
    return row


def adif_record(record):
    parts = []
    for key, value in record.items():
        if value in (None, ""):
            continue
        text = str(value).replace("-", "") if key == "QSO_DATE" else str(value).replace(":", "") if key == "TIME_ON" else str(value)
        parts.append(f"<{key}:{len(text)}>{text}")
    return "".join(parts) + "<EOR>"


def build_service(tmp_path: Path, qrz_rows, eqsl_rows, adapter_factory=None):
    credentials = CredentialStore(root=tmp_path / "credentials")
    credentials.set("QRZ", {"api_key": "test-key"})
    snapshots = CloudSnapshotStore(root=tmp_path / "snapshots")
    snapshots.save("QRZ", qrz_rows, {"coverage": "API_FULL_SYNC"})
    snapshots.save("EQSL_INBOX", eqsl_rows, {"coverage": "API_FULL_SYNC", "confirmations_only": True})
    return EqslQrzSyncService(
        credentials=credentials,
        snapshots=snapshots,
        adapter_factory=adapter_factory,
    )


def test_plan_is_strict_one_to_one_and_separates_manual_cases(tmp_path: Path):
    qrz_rows = [
        qrz("K1NEW", "12:00:00", "101"),
        qrz("K1DATE", "13:00:00", "102", received="Y", received_date="20260101"),
        qrz("K1OK", "13:30:00", "103", received="Y", received_date="20260913"),
        qrz("K1COL", "14:00:00", "104"),
        qrz("K1COL", "14:01:00", "105"),
        qrz("K1REVIEW", "15:00:00", "106"),
        qrz("K1NODATE", "16:00:00", "107"),
    ]
    eqsl_rows = [
        eqsl("K1NEW", "12:01:00", "20260913"),
        eqsl("K1DATE", "13:00:00", "20260913"),
        eqsl("K1OK", "13:30:00", "20260913"),
        eqsl("K1COL", "14:00:30", "20260913"),
        eqsl("K1REVIEW", "15:03:00", "20260913"),
        eqsl("K1NODATE", "16:00:00", None),
    ]
    service = build_service(tmp_path, qrz_rows, eqsl_rows)

    plan = service.plan()

    assert plan["summary"]["safe_updates"] == 2
    assert plan["summary"]["new_confirmations"] == 1
    assert plan["summary"]["date_alignments"] == 1
    assert plan["summary"]["already_aligned"] == 1
    assert plan["summary"]["collisions"] >= 1
    assert plan["summary"]["manual_review"] == 1
    assert plan["summary"]["missing_explicit_date"] == 1

    by_call = {row["call"]: row for row in plan["candidates"]}
    assert by_call["K1NEW"]["kind"] == "NEW_CONFIRMATION"
    assert by_call["K1NEW"]["delta_seconds"] == 60
    assert by_call["K1NEW"]["target_date"] == "20260913"
    assert by_call["K1DATE"]["kind"] == "ALIGN_DATE"
    assert by_call["K1DATE"]["current_date"] == "20260101"

    assert {row["call"] for row in plan["manual_review"]} == {"K1REVIEW"}
    assert all(row["call"] != "K1COL" for row in plan["candidates"])
    assert all(row["call"] != "K1NODATE" for row in plan["candidates"])


def test_manual_review_excludes_near_match_already_aligned(tmp_path: Path):
    qrz_rows = [
        qrz("K1DONE", "12:00:00", "150", received="Y", received_date="20260913"),
        qrz("K1TODO", "13:00:00", "151", received="N"),
    ]
    eqsl_rows = [
        eqsl("K1DONE", "12:03:00", "20260913"),
        eqsl("K1TODO", "13:03:00", "20260913"),
    ]
    service = build_service(tmp_path, qrz_rows, eqsl_rows)

    plan = service.plan()

    assert {row["call"] for row in plan["manual_review"]} == {"K1TODO"}
    assert plan["manual_review"][0]["current_received"] == "N"
    assert plan["manual_review"][0]["target_date"] == "20260913"

def test_plan_collapses_exact_duplicate_cards_with_same_receive_date(tmp_path: Path):
    qrz_rows = [qrz("K2DUP", "12:00:00", "201")]
    eqsl_rows = [
        eqsl("K2DUP", "12:00:30", "20260913"),
        eqsl("K2DUP", "12:00:30", "20260913"),
    ]
    service = build_service(tmp_path, qrz_rows, eqsl_rows)

    plan = service.plan()

    assert plan["summary"]["safe_updates"] == 1
    assert plan["candidates"][0]["evidence_duplicates_collapsed"] == 2
    assert plan["summary"]["date_conflicts"] == 0


def test_plan_blocks_duplicate_card_identity_with_conflicting_receive_dates(tmp_path: Path):
    qrz_rows = [qrz("K3DATE", "12:00:00", "301")]
    eqsl_rows = [
        eqsl("K3DATE", "12:00:00", "20260912"),
        eqsl("K3DATE", "12:00:00", "20260913"),
    ]
    service = build_service(tmp_path, qrz_rows, eqsl_rows)

    plan = service.plan()

    assert plan["summary"]["safe_updates"] == 0
    assert plan["summary"]["date_conflicts"] == 1


def test_qrz_response_parser_preserves_literal_plus_inside_raw_adif():
    raw = (
        "RESULT=OK&COUNT=1&ADIF="
        "<CALL:5>K1ABC<RST_SENT:3>+06<COMMENT:7>A+B C D<EOR>"
    )
    parsed = QRZCloudAdapter._parse_response(raw)
    assert "<RST_SENT:3>+06" in parsed["ADIF"]
    assert "<COMMENT:7>A+B C D" in parsed["ADIF"]


def test_qrz_exact_replace_preserves_raw_protected_fields_and_uses_proven_fetch_option():
    initial = (
        "<CALL:5>K1ABC<QSO_DATE:8>20260913<TIME_ON:6>120000"
        "<BAND:3>15M<FREQ:6>21.074<MODE:3>FT8<RST_SENT:3>+06"
        "<CONTEST_ID:7>WW-DIGI<LOTW_QSL_RCVD:1>Y<LOTW_QSLRDATE:8>20260912"
        "<EQSL_QSL_RCVD:1>N<COMMENT:11>keep me 123"
        "<APP_QRZLOG_LOGID:3>123<EOR>"
    )
    current = {"adif": initial}
    seen_fetch_options = []
    seen_insert_payloads = []

    def handler(request):
        form = parse_qs(request.content.decode(), keep_blank_values=True)
        action = form["ACTION"][0]
        if action == "FETCH":
            option = form.get("OPTION", [""])[0]
            seen_fetch_options.append(option)
            assert option == "LOGIDS:123,TYPE:ADIF"
            return httpx.Response(200, text=urlencode({"RESULT": "OK", "COUNT": "1", "ADIF": current["adif"]}))
        if action == "INSERT":
            assert form.get("OPTION") == ["REPLACE"]
            payload = form["ADIF"][0]
            seen_insert_payloads.append(payload)
            assert "APP_QRZLOG_LOGID" not in payload
            assert "<CONTEST_ID:7>WW-DIGI" in payload
            assert "<LOTW_QSL_RCVD:1>Y" in payload
            assert "<LOTW_QSLRDATE:8>20260912" in payload
            assert "<COMMENT:11>keep me 123" in payload
            assert "<RST_SENT:3>+06" in payload
            assert "<EQSL_QSL_RCVD:1>Y" in payload
            assert "<EQSL_QSLRDATE:8>20260913" in payload
            current["adif"] = payload.replace(
                "<EOR>",
                "<APP_QRZLOG_LOGID:3>123<EOR>",
            )
            return httpx.Response(200, text="RESULT=OK&COUNT=1&LOGID=123")
        raise AssertionError(action)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = QRZCloudAdapter({"api_key": "test"}, client=client)

    result = adapter.replace_exact_fields(
        "123",
        {"EQSL_QSL_RCVD": "Y", "EQSL_QSLRDATE": "20260913"},
        protected_fields=("CONTEST_ID", "LOTW_QSL_RCVD", "LOTW_QSLRDATE", "COMMENT"),
        expected_fields={
            "EQSL_QSL_RCVD": "N",
            "EQSL_QSLRDATE": None,
            "CONTEST_ID": "WW-DIGI",
            "LOTW_QSL_RCVD": "Y",
        },
    )

    assert result["ok"] is True
    assert len(seen_fetch_options) == 2
    assert len(seen_insert_payloads) == 1
    assert result["after"]["CONTEST_ID"] == "WW-DIGI"
    assert result["after"]["LOTW_QSL_RCVD"] == "Y"
    assert result["after"]["EQSL_QSL_RCVD"] == "Y"
    assert result["after"]["EQSL_QSLRDATE"] == "20260913"


def test_qrz_exact_replace_fails_closed_if_live_precondition_changed():
    raw = (
        "<CALL:5>K1ABC<QSO_DATE:8>20260913<TIME_ON:6>120000"
        "<BAND:3>15M<MODE:3>FT8<EQSL_QSL_RCVD:1>Y"
        "<APP_QRZLOG_LOGID:3>123<EOR>"
    )
    inserts = []

    def handler(request):
        form = parse_qs(request.content.decode(), keep_blank_values=True)
        if form["ACTION"][0] == "FETCH":
            return httpx.Response(200, text=urlencode({"RESULT": "OK", "COUNT": "1", "ADIF": raw}))
        inserts.append(form)
        return httpx.Response(200, text="RESULT=OK&LOGID=123")

    adapter = QRZCloudAdapter(
        {"api_key": "test"},
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(CloudProviderError, match="changed before REPLACE"):
        adapter.replace_exact_fields(
            "123",
            {"EQSL_QSL_RCVD": "Y", "EQSL_QSLRDATE": "20260913"},
            expected_fields={"EQSL_QSL_RCVD": "N"},
        )

    assert inserts == []


def test_qrz_exact_replace_detects_protected_field_regression():
    initial = (
        "<CALL:5>K1ABC<QSO_DATE:8>20260913<TIME_ON:6>120000"
        "<BAND:3>15M<MODE:3>FT8<CONTEST_ID:7>WW-DIGI"
        "<EQSL_QSL_RCVD:1>N<APP_QRZLOG_LOGID:3>123<EOR>"
    )
    current = {"adif": initial}

    def handler(request):
        form = parse_qs(request.content.decode(), keep_blank_values=True)
        if form["ACTION"][0] == "FETCH":
            return httpx.Response(200, text=urlencode({"RESULT": "OK", "COUNT": "1", "ADIF": current["adif"]}))
        payload = form["ADIF"][0]
        # Simulate a remote-side regression: CONTEST_ID disappears after REPLACE.
        payload = payload.replace("<CONTEST_ID:7>WW-DIGI", "")
        current["adif"] = payload.replace("<EOR>", "<APP_QRZLOG_LOGID:3>123<EOR>")
        return httpx.Response(200, text="RESULT=OK&COUNT=1&LOGID=123")

    adapter = QRZCloudAdapter(
        {"api_key": "test"},
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(CloudProviderError, match="protected fields"):
        adapter.replace_exact_fields(
            "123",
            {"EQSL_QSL_RCVD": "Y", "EQSL_QSLRDATE": "20260913"},
            protected_fields=("CONTEST_ID",),
        )


class FakeQRZAdapter:
    def __init__(self, records):
        self.records = {str(row["APP_QRZLOG_LOGID"]): deepcopy(row) for row in records}
        self.replace_order = []
        self.blocks = []
        self.closed = False

    def _raw(self, record):
        return adif_record(record)

    def fetch_exact(self, logid):
        record = deepcopy(self.records[str(logid)])
        return {"logid": str(logid), "record": record, "raw_adif": self._raw(record)}

    def replace_exact_fields(self, logid, changes, protected_fields=(), expected_fields=None):
        key = str(logid)
        before = deepcopy(self.records[key])
        for name, expected in dict(expected_fields or {}).items():
            actual = before.get(name)
            if str(actual or "").strip().upper() != str(expected or "").strip().upper():
                raise CloudProviderError(f"precondition changed: {name}")
        protected_before = {name: before.get(name) for name in protected_fields}
        after = deepcopy(before)
        after.update(changes)
        assert {name: after.get(name) for name in protected_fields} == protected_before
        self.records[key] = after
        self.replace_order.append(key)
        return {
            "ok": True,
            "logid_before": key,
            "logid_after": key,
            "before": before,
            "after": deepcopy(after),
            "changes": dict(changes),
        }

    def fetch_many(self, logids, delay=0.0):
        out = {}
        for logid in logids:
            try:
                out[logid] = self.fetch_exact(logid)
            except (QRZAuthError, QRZTransportError):
                raise
            except CloudProviderError as exc:
                out[logid] = exc
        return out

    def replace_block(self, items, protected_fields=(), delay=0.0):
        self.blocks.append([str(row["logid"]) for row in items])
        out = [None] * len(items)
        for i, row in enumerate(items):
            try:
                out[i] = self.replace_exact_fields(
                    row["logid"], row["changes"], protected_fields, row["expected_fields"]
                )
            except (QRZAuthError, QRZTransportError) as exc:
                out[i] = exc
                break
            except CloudProviderError as exc:
                out[i] = exc
        return out

    def fetch_all(self):
        return {
            "records": [deepcopy(row) for row in self.records.values()],
            "metadata": {"coverage": "API_FULL_SYNC", "strategy": "FAKE_FULL"},
        }

    def close(self):
        self.closed = True


def test_apply_preflights_backs_up_uses_canary_and_resyncs_snapshot(tmp_path: Path):
    qrz_rows = [
        qrz(
            "K1CONF",
            "12:00:00",
            "501",
            status="C",
            lotw_received="Y",
            lotw_date="20260912",
            contest="WW-DIGI",
        ),
        qrz("K1CAN", "13:00:00", "502", status="N", lotw_received="N"),
    ]
    eqsl_rows = [
        eqsl("K1CONF", "12:00:30", "20260913"),
        eqsl("K1CAN", "13:00:30", "20260913"),
    ]
    fake = FakeQRZAdapter(qrz_rows)
    service = build_service(tmp_path, qrz_rows, eqsl_rows, adapter_factory=lambda _creds: fake)

    result = service.apply(confirm=True)

    assert result["ok"] is True
    assert result["updated"] == 2
    assert result["skipped"] == 0
    assert result["full_resync"] is True
    assert Path(result["backup"]).exists()
    assert Path(result["live_backup"]).exists()

    # Canary is deliberately the status N / non-LoTW QSO even though it was second in the plan.
    assert fake.replace_order[0] == "502"
    assert fake.records["501"]["CONTEST_ID"] == "WW-DIGI"
    assert fake.records["501"]["LOTW_QSL_RCVD"] == "Y"
    assert fake.records["501"]["LOTW_QSLRDATE"] == "20260912"
    assert fake.records["501"]["EQSL_QSL_RCVD"] == "Y"
    assert fake.records["501"]["EQSL_QSLRDATE"] == "20260913"

    saved = service.snapshots.load("QRZ")["records"]
    saved_by_id = {str(row["APP_QRZLOG_LOGID"]): row for row in saved}
    assert saved_by_id["501"]["CONTEST_ID"] == "WW-DIGI"
    assert saved_by_id["502"]["EQSL_QSLRDATE"] == "20260913"
    assert fake.closed is True


def test_verified_snapshot_fallback_replaces_old_logid_without_duplicate(tmp_path: Path):
    before = [qrz("K9MOVE", "12:00:00", "701")]
    service = build_service(tmp_path, before, [eqsl("K9MOVE", "12:00:00", "20260913")])
    after = deepcopy(before[0])
    after["APP_QRZLOG_LOGID"] = "799"
    after["EQSL_QSL_RCVD"] = "Y"
    after["EQSL_QSLRDATE"] = "20260913"

    service._merge_verified_snapshot(
        before,
        [{"logid_before": "701", "logid_after": "799", "after": after}],
        {"coverage": "API_FULL_SYNC"},
    )

    saved = service.snapshots.load("QRZ")["records"]
    assert len(saved) == 1
    assert saved[0]["APP_QRZLOG_LOGID"] == "799"
    assert saved[0]["EQSL_QSLRDATE"] == "20260913"


def test_apply_is_dry_run_by_default(tmp_path: Path):
    qrz_rows = [qrz("K1DRY", "12:00:00", "601")]
    eqsl_rows = [eqsl("K1DRY", "12:00:30", "20260913")]
    fake = FakeQRZAdapter(qrz_rows)
    service = build_service(tmp_path, qrz_rows, eqsl_rows, adapter_factory=lambda _creds: fake)

    result = service.apply()

    assert result["dry_run"] is True
    assert result["attempted"] == 1
    assert fake.replace_order == []


class FakeClock:
    """Time that only passes when the service waits."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class ScriptedQRZAdapter(FakeQRZAdapter):
    """Fake QRZ that fails, or drops the confirmed status, for chosen LOGIDs."""

    def __init__(self, records, fetch_errors=None, write_errors=None, drops_status=(),
                 settles_after=None, clock=None):
        super().__init__(records)
        self.settles_after, self.clock, self.settling = settles_after, clock, {}
        self.fetch_errors = dict(fetch_errors or {})
        self.write_errors = dict(write_errors or {})
        self.drops_status = set(drops_status)
        self.write_attempts = []

    def fetch_exact(self, logid):
        if str(logid) in self.fetch_errors:
            raise self.fetch_errors[str(logid)]
        self._settle()
        return super().fetch_exact(logid)

    def replace_exact_fields(self, logid, changes, protected_fields=(), expected_fields=None):
        self.write_attempts.append(str(logid))
        if str(logid) in self.write_errors:
            raise self.write_errors[str(logid)]
        result = super().replace_exact_fields(logid, changes, protected_fields, expected_fields)
        if str(logid) in self.drops_status:
            self.records[str(logid)]["APP_QRZLOG_STATUS"] = "N"
            result["after"]["APP_QRZLOG_STATUS"] = "N"
            if self.settles_after is not None:
                self.settling[str(logid)] = self.clock.now + self.settles_after
        return result

    def _settle(self):
        for logid, at in list(self.settling.items()):
            if self.clock.now >= at:
                self.records[logid]["APP_QRZLOG_STATUS"] = "C"
                del self.settling[logid]

    def fetch_all(self):
        self._settle()
        return super().fetch_all()


def run_batch(tmp_path, monkeypatch, count, *, status="N", lotw="N", **script):
    monkeypatch.setattr(EqslQrzSyncService, "INTER_QSO_DELAY_SECONDS", 0)
    clock = FakeClock()
    monkeypatch.setattr(eqsl_qrz_sync_service, "time", clock)
    rows = [qrz(f"K{i}AA", f"{i % 24:02d}:00:00", str(800 + i), status=status, lotw_received=lotw) for i in range(count)]
    cards = [eqsl(f"K{i}AA", f"{i % 24:02d}:00:30", "20260913") for i in range(count)]
    fake = ScriptedQRZAdapter(rows, clock=clock, **script)
    return fake, build_service(tmp_path, rows, cards, adapter_factory=lambda _creds: fake)


def test_apply_skips_a_refused_qso_and_continues(tmp_path: Path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 5,
        fetch_errors={"801": CloudProviderError("not found")},
        write_errors={"803": CloudProviderError("QRZ INSERT falhou: record locked")},
    )

    result = service.apply(confirm=True)

    assert result["ok"] is False
    assert result["updated"] == 3
    assert result["stopped"] is None
    assert {(e["logid"], e["stage"]) for e in result["errors"]} == {("801", "preflight"), ("803", "write")}
    assert "record locked" in result["errors"][1]["error"]
    assert fake.replace_order == ["800", "802", "804"]


def test_apply_stops_when_the_first_write_does_not_verify(tmp_path: Path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 4, write_errors={"800": QRZVerificationError("changed protected fields")},
    )

    with pytest.raises(CloudProviderError, match="primeira gravação"):
        service.apply(confirm=True)

    assert fake.write_attempts == ["800"]


def test_apply_stops_after_three_unverified_writes_in_a_row(tmp_path: Path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 8,
        write_errors={str(n): QRZVerificationError("mismatch") for n in (802, 803, 804)},
    )

    result = service.apply(confirm=True)

    assert result["updated"] == 2
    assert "Três falhas" in result["stopped"]
    assert fake.write_attempts == ["800", "801", "802", "803", "804"]
    assert result["full_resync"] is True


def test_apply_writes_nothing_when_the_key_is_refused_in_preflight(tmp_path: Path, monkeypatch):
    fake, service = run_batch(tmp_path, monkeypatch, 4, fetch_errors={"802": QRZAuthError("invalid key")})

    with pytest.raises(CloudProviderError, match="antes de gravar"):
        service.apply(confirm=True)

    assert fake.write_attempts == []


def test_apply_reports_lost_confirmations_and_holds_remaining_confirmed(tmp_path: Path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 6, status="C", drops_status=("800", "801", "802"),
    )

    result = service.apply(confirm=True)

    assert [row["logid"] for row in result["confirmation_lost"]] == ["800", "801", "802"]
    assert [row["logid"] for row in result["held_confirmed"]] == ["803", "804", "805"]
    assert fake.write_attempts == ["800", "801", "802"]


def test_a_status_that_comes_back_does_not_hold_the_run(tmp_path: Path, monkeypatch):
    """Bruno's first 2.0.8 run: QRZ needs about a minute to show C again."""
    every = [str(800 + i) for i in range(22)]
    fake, service = run_batch(
        tmp_path, monkeypatch, 22, status="C", drops_status=every, settles_after=60,
    )
    result = service.apply(confirm=True)
    assert result["updated"] == 22
    assert result["held_confirmed"] == [] and result["confirmation_lost"] == []
    assert [len(block) for block in fake.blocks] == [1, 3, 17, 1]


def test_lotw_confirmed_qsos_are_always_written(tmp_path: Path, monkeypatch):
    """The LoTW mark stays, so a lost QRZ star is reported and never blocks."""
    every = [str(800 + i) for i in range(30)]
    fake, service = run_batch(tmp_path, monkeypatch, 30, status="C", lotw="Y", drops_status=every)
    result = service.apply(confirm=True)
    assert result["updated"] == 30 and result["held_confirmed"] == []
    assert len(result["confirmation_lost"]) == 30
    assert all(row["lotw"] for row in result["confirmation_lost"])
    assert [len(block) for block in fake.blocks] == [1, 3, 20, 6]


def test_real_losses_still_hold_the_run_after_others_recovered(tmp_path: Path, monkeypatch):
    fake, service = run_batch(
        tmp_path, monkeypatch, 60, status="C",
        drops_status=[str(800 + i) for i in range(1, 60)],
    )
    result = service.apply(confirm=True)
    assert len(result["confirmation_lost"]) == result["updated"] - 1 == 3
    assert len(result["held_confirmed"]) == 56


def test_qrz_replace_reports_lost_confirmation():
    lost = QRZCloudAdapter.confirmation_lost
    assert lost({"APP_QRZLOG_STATUS": "C"}, {"APP_QRZLOG_STATUS": "N"})
    assert lost({"APP_QRZLOG_STATUS": "C"}, {})
    assert not lost({"APP_QRZLOG_STATUS": "C"}, {"APP_QRZLOG_STATUS": "C"})
    assert not lost({"APP_QRZLOG_STATUS": "2"}, {"APP_QRZLOG_STATUS": "N"})
