"""Regression coverage for v1.1.2 sanitation and safety semantics."""
from pathlib import Path

from app.services.cloud_hub_fast_service import CloudHubService
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.credential_store import CredentialStore
from app.services.integrity_service import IntegrityService, IntegrityStore
from app.services.qso_manager_workspace import QSOManagerWorkspace
from app.services.product_service import ProductService


def _qso(call="K1ABC", time="12:00:00", mode="FT8", **extra):
    return {
        "CALL": call,
        "QSO_DATE": "2026-11-10",
        "TIME_ON": time,
        "BAND": "15M",
        "MODE": mode,
        **extra,
    }


def _service(tmp_path: Path) -> ProductService:
    return ProductService(
        credentials=CredentialStore(root=tmp_path),
        snapshots=CloudSnapshotStore(root=tmp_path),
    )


def test_reference_count_is_not_inflated_by_external_observation(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso()], {"coverage": "API_FULL_SYNC"})
    service.snapshots.save("WRL", [_qso(), _qso("K9EXTRA", "13:00:00")], {"coverage": "API_FULL_SYNC"})
    QSOManagerWorkspace.invalidate_cache()
    summary = service._workspace().options()["summary"]
    assert summary["reference_qsos"] == 1
    assert summary["observed_logical_qsos"] == 2
    assert summary["external_observations"] == 1


def test_metadata_normalization_removes_accent_punctuation_noise(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso(NAME="José da Silva", QTH="São Paulo-SP")])
    service.snapshots.save("WRL", [_qso(NAME="JOSE DA SILVA", QTH="SAO PAULO SP")])
    QSOManagerWorkspace.invalidate_cache()
    row = service.log(page=1, page_size=10)["items"][0]
    assert row["difference_fields"] == []


def test_issues_group_types_and_do_not_count_qsl_as_pending(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso(RST_SENT="-10", QSL_RCVD="Y")], {"coverage": "API_FULL_SYNC"})
    service.snapshots.save("WRL", [_qso(RST_SENT="599")], {"coverage": "API_FULL_SYNC"})
    service.snapshots.save("CLUBLOG", [], {"coverage": "API_FULL_SYNC"})
    QSOManagerWorkspace.invalidate_cache()
    result = service.issues(limit=50)
    assert result["total"] == 1
    assert result["counts"]["qsl"] == 1
    assert "QSL" not in result["items"][0]["types"]
    assert set(result["items"][0]["types"]) == {"MISSING", "DIFFERENCE"}
    assert result["items"][0]["severity"] == "HIGH"


def test_hrdlog_plan_allows_safe_missing_records_with_managed_adif_snapshot(tmp_path):
    root = tmp_path / "user"
    snapshots = CloudSnapshotStore(root=root)
    snapshots.save("QRZ", [_qso(), _qso("K1XYZ", "13:00:00")], {"coverage": "API_FULL_SYNC"})
    snapshots.save("HRDLOG", [], {"coverage": "FULL_EXPORT"})
    QSOManagerWorkspace.invalidate_cache()
    workspace = QSOManagerWorkspace(hub=CloudHubService(
        credentials=CredentialStore(root=root), snapshots=snapshots,
    ))
    plan = IntegrityService(workspace=workspace, store=IntegrityStore(root=root)).reconcile_plan("HRDLOG")
    assert plan["missing_total"] == 2
    assert plan["blocked"] == 0
    assert plan["selected"] == 2
    assert len(plan["logical_ids"]) == 2
    assert plan["ready"] is True


def test_reference_export_contains_only_qrz(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso()])
    service.snapshots.save("WRL", [_qso("K9EXTRA")])
    exported = service.export_reference_adif()
    assert exported["records"] == 1
    assert "K1ABC" in exported["content"]
    assert "K9EXTRA" not in exported["content"]


def test_spa_index_is_not_cached_across_upgrades(tmp_path):
    from app.main import _spa_index_response

    index = tmp_path / "index.html"
    index.write_text("<html></html>", encoding="utf-8")
    response = _spa_index_response(index)
    assert response.headers["cache-control"] == "no-store, max-age=0"


def test_swl_detection_matches_swl_without_false_positives():
    from app.adif.parser import is_swl_record

    assert is_swl_record({"CALL": "PY6091SWL"}) is True
    assert is_swl_record({"CALL": "PY2BRU/SWL"}) is True
    assert is_swl_record({"CALL": "SWL1234"}) is True
    assert is_swl_record({"CALL": "F-12345"}) is True
    assert is_swl_record({"CALL": "OK1-31415"}) is True
    assert is_swl_record({"CALL": "PY2XYZ", "SWL": "Y"}) is True
    assert is_swl_record({"CALL": "PY2XYZ", "APP_EQSL_SWL": "Y"}) is True

    # Regular 1-digit amateur callsigns must never be ignored as SWL
    assert is_swl_record({"CALL": "K1SWL"}) is False
    assert is_swl_record({"CALL": "PY2SWL"}) is False
    assert is_swl_record({"CALL": "PY2BRU"}) is False
    assert is_swl_record({"CALL": "LU7EAT"}) is False


def test_eqsl_outbox_swl_is_excluded_from_issues_and_integrity(tmp_path):
    from app.services.integrity_service import IntegrityService, IntegrityStore
    from app.services.qso_manager_workspace import QSOManagerWorkspace

    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso("K1ABC")], {"coverage": "API_FULL_SYNC"})
    service.snapshots.save(
        "EQSL",
        [_qso("K1ABC"), _qso("PY6091SWL", "14:00:00"), _qso("F-12345", "15:00:00")],
        {"coverage": "API_FULL_SYNC", "download_strategy": "OUTBOX_ADIF_FILE"},
    )

    issues = service.issues(limit=50)
    calls_in_issues = {item["call"] for item in issues["items"]}
    assert "PY6091SWL" not in calls_in_issues
    assert "F-12345" not in calls_in_issues

    log_calls = {row["call"] for row in service.log(page=1, page_size=50)["items"]}
    assert log_calls == {"K1ABC"}

    workspace = QSOManagerWorkspace(hub=service.hub)

    engine = IntegrityService(workspace=workspace, store=IntegrityStore(tmp_path))
    report = engine.report(page_size=50)
    eqsl_metrics = report["summary"]["providers"]["EQSL"]
    assert eqsl_metrics["extra"] == 0
    assert all(item["call"] not in {"PY6091SWL", "F-12345"} for item in report["items"])



def test_eqsl_flagged_outbox_presence_preserves_snapshot_indexes_and_no_false_qsl(tmp_path):
    service = _service(tmp_path)
    qr = [_qso("EA4IQ", "10:57:00", FREQ="21.076"),
          _qso("EA5GMC", "18:31:00", FREQ="21.074")]
    eq = [_qso("PY6091SWL", "14:00:00", APP_EQSL_SWL="Y"),
          _qso("EA4IQ", "1057", FREQ="21.0760", APP_EQSL_SWL="Y", QSL_RCVD="Y"),
          _qso("K9EXTRA", "16:00:00"),
          _qso("K9SWL", "17:00:00", APP_EQSL_SWL="Y")]
    service.snapshots.save("QRZ", qr, {"coverage": "API_FULL_SYNC"})
    service.snapshots.save("EQSL", eq, {"coverage": "API_FULL_SYNC", "download_strategy": "OUTBOX_ADIF_FILE"})
    QSOManagerWorkspace.invalidate_cache()
    workspace = QSOManagerWorkspace(hub=service.hub)
    rows, _ = workspace._cached()
    by_call = {row["call"]: row for row in rows}
    assert set(by_call) == {"EA4IQ", "EA5GMC", "K9EXTRA"}
    assert by_call["EA4IQ"]["refs"]["EQSL"] == 1
    assert by_call["EA4IQ"]["source_records"]["EQSL"]["record"]["APP_EQSL_SWL"] == "Y"
    assert "EQSL" not in by_call["EA4IQ"]["missing_in"]
    assert "EQSL" not in by_call["EA4IQ"]["confirmation_sources"]
    assert by_call["K9EXTRA"]["refs"]["EQSL"] == 2
    assert "EQSL" in by_call["EA5GMC"]["missing_in"]
    assert service.snapshots.load("EQSL")["records"] == eq
    comparison = service.hub.analysis()
    pair = comparison["pairwise"]["EQSL"]
    assert pair["summary"]["matched"] == 1
    assert pair["summary"]["missing_in_b"] == 1
    assert pair["summary"]["missing_in_a"] == 1
    assert pair["missing_in_a"][0]["index"] == 2
    assert comparison["qrz_stale_candidates"][0]["source_indexes"]["EQSL"] == 2
    engine = IntegrityService(workspace=workspace, store=IntegrityStore(tmp_path))
    report = engine.report(page_size=50)
    counts = report["summary"]["providers"]["EQSL"]
    assert (counts["matched"], counts["missing"], counts["extra"]) == (1, 1, 1)
    assert not any(item["call"] == "EA4IQ" and item["kind"] == "MISSING" for item in report["items"])


def test_eqsl_flagged_presence_never_consumes_an_ordinary_or_ambiguous_match():
    from app.services.adif_comparison_service import ADIFComparisonService

    cmp = ADIFComparisonService()
    qr = cmp._normalize([_qso("EA4IQ", "10:57:00"), _qso("EA4IQ", "10:57:30")], "QRZ")
    eq = cmp._normalize([_qso("EA4IQ", "10:57:00", APP_EQSL_SWL="Y")], "EQSL")
    matched, missing, extra, _ = cmp._match_logbooks(qr, eq)
    assert not matched and len(missing) == 2
    assert not cmp._regular_logbook_rows(extra, set())
    ordinary = cmp._normalize([_qso("EA4IQ", "10:57:00", APP_EQSL_SWL="Y"),
                               _qso("EA4IQ", "10:57:30")], "EQSL")
    matched, _, _, _ = cmp._match_logbooks(qr[:1], ordinary)
    assert len(matched) == 1 and matched[0][1].index == 1


def test_source_counters_account_for_swl_without_inflating_presence(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso("EA4IQ"), _qso("EA5GMC")], {"coverage": "API_FULL_SYNC"})
    eq = [_qso("EA4IQ", APP_EQSL_SWL="Y"), _qso("EA5GMC"),
          _qso("PY6091SWL", APP_EQSL_SWL="Y")]
    service.snapshots.save("EQSL", eq, {"coverage": "API_FULL_SYNC", "download_strategy": "OUTBOX_ADIF_FILE"})
    QSOManagerWorkspace.invalidate_cache()
    workspace = service._workspace()
    boot = service.bootstrap()
    counts = boot["workspace"]["source_counts"]["EQSL"]
    assert counts == {"raw_records": 3, "comparable_records": 2, "excluded_swl": 1,
                      "unclassified_records": 0, "matched": 2, "missing": 0, "extra": 0,
                      "presence_rate": 100.0}
    assert service.bootstrap()["workspace"]["source_counts"]["EQSL"] == counts
    assert workspace.query(provider="EQSL", missing_in="QRZ")["total"] == 0
    assert workspace.query(provider="QRZ", missing_in="EQSL")["total"] == 0
    engine = IntegrityService(workspace=workspace, store=IntegrityStore(tmp_path))
    metrics = engine.report()["summary"]["providers"]["EQSL"]
    for key in ("raw_records", "comparable_records", "excluded_swl", "unclassified_records",
                "matched", "missing", "extra", "presence_rate"):
        assert metrics[key] == counts[key]
    assert service.snapshots.load("EQSL")["records"] == eq


def test_source_counters_explain_real_missing_extra_and_unclassifiable_records(tmp_path):
    service = _service(tmp_path)
    service.snapshots.save("QRZ", [_qso("EA4IQ"), _qso("EA5GMC")], {"coverage": "API_FULL_SYNC"})
    service.snapshots.save("EQSL", [_qso("EA4IQ"), _qso("K9EXTRA"),
                                    _qso("PY6091SWL"), {"COMMENT": "invalid"}],
                           {"coverage": "API_FULL_SYNC", "download_strategy": "OUTBOX_ADIF_FILE"})
    QSOManagerWorkspace.invalidate_cache()
    workspace = service._workspace()
    c = workspace.options()["source_counts"]["EQSL"]
    assert (c["raw_records"], c["comparable_records"], c["excluded_swl"], c["unclassified_records"]) == (4, 2, 1, 1)
    assert (c["matched"], c["missing"], c["extra"]) == (1, 1, 1)
    assert workspace.query(provider="EQSL", missing_in="QRZ")["total"] == c["extra"]
    assert workspace.query(provider="QRZ", missing_in="EQSL")["total"] == c["missing"]
    service.set_source_scope("EQSL", "OUT_OF_SCOPE")
    assert "EQSL" not in workspace.options()["source_counts"]


def test_differences_are_measured_against_qrz(tmp_path):
    service = _service(tmp_path)
    full = {"coverage": "API_FULL_SYNC"}
    # QRZ has no grid: WRL and Club Log disagreeing with each other is not
    # something to fix against the reference.
    service.snapshots.save("QRZ", [_qso(), _qso("K2ABC", STATE="WI")], full)
    service.snapshots.save("WRL", [_qso(GRIDSQUARE="FN31"), _qso("K2ABC", STATE="CT")], full)
    service.snapshots.save("CLUBLOG", [_qso(GRIDSQUARE="EN10"), _qso("K2ABC")], full)
    QSOManagerWorkspace.invalidate_cache()
    issues = service.issues()
    assert [(x["call"], x["difference_fields"]) for x in issues["items"]] == [("K2ABC", ["STATE"])]
    report = IntegrityService(
        workspace=QSOManagerWorkspace(hub=service.hub), store=IntegrityStore(tmp_path),
    ).report()
    assert {x["call"] for x in report["items"]} == {"K2ABC"}


def test_same_signal_report_written_differently_is_not_a_difference(tmp_path):
    service = _service(tmp_path)
    full = {"coverage": "API_FULL_SYNC"}
    service.snapshots.save("QRZ", [_qso(RST_SENT="07"), _qso("K2ABC", RST_SENT="07")], full)
    service.snapshots.save("WRL", [_qso(RST_SENT="+07"), _qso("K2ABC", RST_SENT="-07")], full)
    QSOManagerWorkspace.invalidate_cache()
    assert [x["call"] for x in service.issues()["items"]] == ["K2ABC"]
    report = IntegrityService(
        workspace=QSOManagerWorkspace(hub=service.hub), store=IntegrityStore(tmp_path),
    ).report()
    assert [(x["reference_value"], x["provider_value"]) for x in report["items"]] == [("07", "-07")]


def test_issue_filters_apply_before_paging(tmp_path):
    service = _service(tmp_path)
    full = {"coverage": "API_FULL_SYNC"}
    recent = [_qso(f"K{i}NEW", f"1{i}:00:00", STATE="WI") for i in range(5)]
    service.snapshots.save("QRZ", recent + [_qso("K9OLD", "01:00:00")], full)
    service.snapshots.save("WRL", [{**x, "STATE": "CT"} for x in recent], full)
    QSOManagerWorkspace.invalidate_cache()
    missing = service.issues(limit=2, kind="MISSING")
    assert [x["call"] for x in missing["items"]] == ["K9OLD"]
    assert missing["filtered_total"] == 1 and missing["truncated"] is False
    assert missing["total"] == 6 and missing["counts"]["missing"] == 1
    page = service.issues(limit=2, offset=4, kind="DIFFERENCE")
    assert len(page["items"]) == 1 and page["filtered_total"] == 5
    assert [x["call"] for x in service.issues(q="k3")["items"]] == ["K3NEW"]


def test_qsl_page_is_light_and_follows_the_snapshots(tmp_path):
    service = _service(tmp_path)
    log = [_qso(f"K{i}ABC", f"1{i}:00:00") for i in range(3)]
    service.snapshots.save("QRZ", log)
    service.snapshots.save("LOTW", [{**x, "QSL_RCVD": "Y"} for x in log])
    page = service.qsl_page(limit=2)
    assert page["proposals_total"] == 3 and len(page["proposals"]) == 2
    assert "confirmation_matrix" not in page and "matches" not in page["proposals"][0]
    assert len(service.qsl_page(limit=2, offset=2)["proposals"]) == 1
    assert service.qsl_page(service="EQSL")["proposals_total"] == 0
    service.snapshots.save("LOTW", [{**log[0], "QSL_RCVD": "Y"}])
    assert service.qsl_page()["proposals_total"] == 1
