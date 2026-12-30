import re

import pytest

from app.services.award_master_service import AwardMasterError, AwardMasterService, US_STATES
from app.services.cloud_snapshot_store import CloudSnapshotStore
from app.services.us_grid6_states import _SUBSQUARES, _squares, state_reaches_grid4, states_of_grid6
from app.services.us_grid_states import STATES_BY_GRID4


def adif_record(**fields):
    parts = []
    for key, value in fields.items():
        text = str(value)
        parts.append(f"<{key}:{len(text)}>{text}")
    return "\n".join(parts) + "\n<EOR>\n"


def adif(*records):
    return "<ADIF_VER:5>3.1.4\n<EOH>\n" + "".join(records)


def test_master_preserves_qrz_enrichment_and_lotw_award_authority():
    qrz = adif(adif_record(
        CALL="AC1RI", QSO_DATE="20260329", TIME_ON="222500", BAND="12M", MODE="FT8",
        FREQ="24.9171", STATE="VT", GRIDSQUARE="FN34MQ", IOTA="NA-031",
        LOTW_QSL_RCVD="Y",
    ))
    lotw = adif(adif_record(
        CALL="AC1RI", QSO_DATE="20260329", TIME_ON="222500", BAND="12M", MODE="FT8",
        FREQ="24.91710", STATE="VT", GRIDSQUARE="FN34", DXCC="291",
        COUNTRY="UNITED STATES OF AMERICA", QSL_RCVD="Y", QSLRDATE="20260330",
    ))

    result = AwardMasterService().build(qrz, lotw)
    report = result["report"]
    output = result["content"]

    assert report["safe_to_export"] is True
    assert report["merge"]["matched_pairs"] == 1
    assert report["coverage"]["master"]["ft8_12m_states"] == 1
    assert "<STATE:2>VT" in output
    assert "<GRIDSQUARE:6>FN34MQ" in output
    assert "<IOTA:6>NA-031" in output
    assert "<DXCC:3>291" in output
    assert "<LOTW_QSL_RCVD:1>Y" in output
    assert "<LOTW_QSLRDATE:8>20260330" in output
    assert "<APP_QSOMGR_SOURCES:8>QRZ,LOTW" in output


def test_master_never_silently_merges_ambiguous_near_time_qsos():
    qrz = adif(
        adif_record(CALL="K1ABC", QSO_DATE="20260901", TIME_ON="120000", BAND="15M", MODE="FT8", FREQ="21.074"),
        adif_record(CALL="K1ABC", QSO_DATE="20260901", TIME_ON="120100", BAND="15M", MODE="FT8", FREQ="21.074"),
    )
    lotw = adif(
        adif_record(CALL="K1ABC", QSO_DATE="20260901", TIME_ON="120030", BAND="15M", MODE="FT8", FREQ="21.074"),
        adif_record(CALL="K1ABC", QSO_DATE="20260901", TIME_ON="120130", BAND="15M", MODE="FT8", FREQ="21.074"),
    )

    service = AwardMasterService()
    result = service.build(qrz, lotw)

    assert result["report"]["safe_to_export"] is False
    assert result["report"]["merge"]["ambiguous_groups"] == 1
    assert result["report"]["merge"]["master_records"] == 4
    with pytest.raises(AwardMasterError):
        service.certified_export(qrz, lotw)


def test_master_preserves_all_50_ft8_12m_states():
    states = sorted(US_STATES)
    qrz_records = []
    lotw_records = []
    for i, state in enumerate(states):
        call = f"K{i:02d}ZZ"
        minute = i % 60
        hour = 10 + (i // 60)
        time_on = f"{hour:02d}{minute:02d}00"
        grid = f"FN{i % 10}{i % 10}AA"
        qrz_records.append(adif_record(
            CALL=call, QSO_DATE="20260902", TIME_ON=time_on, BAND="12M", MODE="FT8",
            STATE=state, GRIDSQUARE=grid,
        ))
        lotw_records.append(adif_record(
            CALL=call, QSO_DATE="20260902", TIME_ON=time_on, BAND="12M", MODE="FT8",
            STATE=state, GRIDSQUARE=grid, DXCC="291", COUNTRY="UNITED STATES OF AMERICA",
            QSL_RCVD="Y",
        ))

    result = AwardMasterService().build(adif(*qrz_records), adif(*lotw_records))

    assert result["report"]["safe_to_export"] is True
    assert result["report"]["coverage"]["sources"]["QRZ"]["ft8_12m_states"] == 50
    assert result["report"]["coverage"]["sources"]["LOTW"]["ft8_12m_states"] == 50
    assert result["report"]["coverage"]["master"]["ft8_12m_states"] == 50
    assert result["report"]["coverage"]["regressions"] == []


def test_grid_conflict_for_us_qso_prefers_lotw_and_is_audited():
    qrz = adif(adif_record(
        CALL="N0MHL", QSO_DATE="20260726", TIME_ON="193000", BAND="12M", MODE="FT8",
        STATE="SD", GRIDSQUARE="DM33AA",
    ))
    lotw = adif(adif_record(
        CALL="N0MHL", QSO_DATE="20260726", TIME_ON="193000", BAND="12M", MODE="FT8",
        STATE="SD", GRIDSQUARE="EN12HV", DXCC="291", QSL_RCVD="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)
    conflicts = result["report"]["conflicts"]["items"]

    assert "<GRIDSQUARE:6>EN12HV" in result["content"]
    assert any(item["field"] == "GRIDSQUARE" for item in conflicts)


def test_ft4_mfsk_submode_is_not_a_critical_identity_conflict():
    qrz = adif(adif_record(
        CALL="N8TR", QSO_DATE="20260124", TIME_ON="120000", BAND="12M",
        MODE="FT4", FREQ="24.915",
    ))
    lotw = adif(adif_record(
        CALL="N8TR", QSO_DATE="20260124", TIME_ON="120000", BAND="12M",
        MODE="MFSK", SUBMODE="FT4", FREQ="24.915", QSL_RCVD="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert result["report"]["safe_to_export"] is True
    assert result["report"]["conflicts"]["critical"] == 0
    assert result["report"]["merge"]["matched_pairs"] == 1


def test_conflicting_grid_count_regression_is_audited_but_does_not_duplicate_qso():
    qrz = adif(
        adif_record(
            CALL="K1AAA", QSO_DATE="20260101", TIME_ON="120000", BAND="15M",
            MODE="FT8", STATE="MA", GRIDSQUARE="FN42AA",
        ),
        adif_record(
            CALL="K1BBB", QSO_DATE="20260101", TIME_ON="120100", BAND="15M",
            MODE="FT8", STATE="MA", GRIDSQUARE="FN43AA",
        ),
    )
    lotw = adif(
        adif_record(
            CALL="K1AAA", QSO_DATE="20260101", TIME_ON="120000", BAND="15M",
            MODE="FT8", STATE="MA", GRIDSQUARE="FN42BB", DXCC="291", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="K1BBB", QSO_DATE="20260101", TIME_ON="120100", BAND="15M",
            MODE="FT8", STATE="MA", GRIDSQUARE="FN42CC", DXCC="291", QSL_RCVD="Y",
        ),
    )

    service = AwardMasterService()
    result = service.build(qrz, lotw)

    assert result["report"]["safe_to_export"] is True
    assert result["report"]["certification"] == "SAFE_WITH_WARNINGS"
    assert result["report"]["merge"]["master_records"] == 2
    assert result["report"]["coverage"]["master"]["grids4"] == 1
    assert result["report"]["coverage"]["warnings"][0]["metric"] == "grids4"
    assert result["report"]["coverage"]["blocking_regressions"] == []
    assert service.certified_export(qrz, lotw)["report"]["safe_to_export"] is True


def test_audit_csv_uses_complete_conflict_trail():
    qrz = adif(adif_record(
        CALL="K1ABC", QSO_DATE="20260101", TIME_ON="120000", BAND="15M",
        MODE="FT8", STATE="MA", GRIDSQUARE="FN42AA",
    ))
    lotw = adif(adif_record(
        CALL="K1ABC", QSO_DATE="20260101", TIME_ON="120000", BAND="15M",
        MODE="FT8", STATE="MA", GRIDSQUARE="FN31AA", DXCC="291", QSL_RCVD="Y",
    ))

    service = AwardMasterService()
    result = service.build(qrz, lotw)
    csv_text = service.audit_csv(result)

    assert "GRIDSQUARE" in csv_text
    assert "FN42AA" in csv_text
    assert "FN31AA" in csv_text



def test_master_can_use_loaded_snapshots_without_manual_upload(tmp_path):
    store = CloudSnapshotStore(root=tmp_path)
    qso = {
        "CALL": "N0MHL", "QSO_DATE": "2026-07-26", "TIME_ON": "19:30:00",
        "BAND": "12M", "MODE": "FT8", "STATE": "SD", "GRIDSQUARE": "EN12HV",
        "DXCC": "291", "COUNTRY": "UNITED STATES OF AMERICA",
    }
    store.save("QRZ", [dict(qso, IOTA="NA-001")], {"coverage": "API_FULL_SYNC"})
    store.save("LOTW", [dict(qso, QSL_RCVD="Y", LOTW_QSL_RCVD="Y")], {
        "coverage": "API_FULL_SYNC",
        "source": "lotw_qso_qsl_api",
        "confirmations_only": False,
        "accepted_qsos": 1,
        "confirmed_qsos": 1,
        "lotw_last_qso_rx": "2026-09-24 12:00:00",
        "lotw_last_qsl": "2026-09-24 12:30:00",
    })

    result = AwardMasterService().build_from_snapshots(store)

    assert result["report"]["source_mode"] == "snapshots"
    assert result["report"]["snapshot_sources"]["QRZ"]["records"] == 1
    assert result["report"]["snapshot_sources"]["LOTW"]["accepted_qsos"] == 1
    assert result["report"]["safe_to_export"] is True
    assert "<CALL:5>N0MHL" in result["content"]


def test_snapshot_master_rejects_legacy_confirmation_only_lotw(tmp_path):
    store = CloudSnapshotStore(root=tmp_path)
    store.save("QRZ", [{
        "CALL": "K1ABC", "QSO_DATE": "2026-09-24", "TIME_ON": "12:00:00",
        "BAND": "15M", "MODE": "FT8",
    }], {"coverage": "API_FULL_SYNC"})
    store.save("LOTW", [{
        "CALL": "K1ABC", "QSO_DATE": "2026-09-24", "TIME_ON": "12:00:00",
        "BAND": "15M", "MODE": "FT8", "QSL_RCVD": "Y",
    }], {"coverage": "API_FULL_SYNC", "confirmations_only": True})

    with pytest.raises(AwardMasterError, match="somente QSLs"):
        AwardMasterService().build_from_snapshots(store)

def test_iota_placeholders_are_omitted_from_master_and_metrics():
    qrz = adif(adif_record(
        CALL="PY2ABC", QSO_DATE="20260927", TIME_ON="120000", BAND="10M",
        MODE="FT8", IOTA="NONE",
    ))
    lotw = adif(adif_record(
        CALL="PY2ABC", QSO_DATE="20260927", TIME_ON="120000", BAND="10M",
        MODE="FT8",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<IOTA:" not in result["content"]
    assert result["report"]["coverage"]["master"]["iota"] == 0
    assert result["report"]["data_quality"]["iota_placeholder_removed"] == 1


def test_lotw_explicit_invalid_grid_removes_bad_qrz_grid_without_guessing():
    qrz = adif(adif_record(
        CALL="KQ4YWT", QSO_DATE="20260927", TIME_ON="121000", BAND="10M",
        MODE="FT8", DXCC="6", STATE="AK", CQZ="1", GRIDSQUARE="FM06",
    ))
    lotw = adif(adif_record(
        CALL="KQ4YWT", QSO_DATE="20260927", TIME_ON="121000", BAND="10M",
        MODE="FT8", DXCC="6", STATE="AK", CQZ="1", QSL_RCVD="Y",
        APP_LOTW_GRIDSQUARE_INVALID="FM06",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<GRIDSQUARE:" not in result["content"]
    assert result["report"]["data_quality"]["lotw_explicit_invalid_grid_removed"] == 1
    assert any(
        item["field"] == "GRIDSQUARE" and item["winner"] == "lotw_invalid"
        for item in result["report"]["conflicts"]["items"]
    )


def test_lotw_native_invalid_zone_flag_allows_explicit_correction():
    qrz = adif(adif_record(
        CALL="DO9SAM", QSO_DATE="20260528", TIME_ON="174000", BAND="15M",
        MODE="FT8", DXCC="230", GRIDSQUARE="JO61", CQZ="34",
    ))
    lotw = adif(adif_record(
        CALL="DO9SAM", QSO_DATE="20260528", TIME_ON="174000", BAND="15M",
        MODE="FT8", DXCC="230", GRIDSQUARE="JO61", CQZ="14", QSL_RCVD="Y",
        APP_LOTW_CQZ_INVALID="34", APP_LOTW_CQZ_INFERRED="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<CQZ:2>14" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:14>LOTW_CORRECTED" in result["content"]
    assert result["report"]["data_quality"]["lotw_explicit_invalid_cqz"] == 1


def test_confirmed_lotw_zone_wins_over_qrz_at_same_location_and_is_audited():
    qrz = adif(adif_record(
        CALL="KE8AKW", QSO_DATE="20150228", TIME_ON="122000", BAND="12M",
        MODE="FT8", DXCC="291", GRIDSQUARE="EN80XV", CQZ="5", ITUZ="6",
    ))
    lotw = adif(adif_record(
        CALL="KE8AKW", QSO_DATE="20150228", TIME_ON="122000", BAND="12M",
        MODE="FT8", DXCC="291", GRIDSQUARE="EN80XV", CQZ="4", ITUZ="8",
        QSL_RCVD="Y",
    ))
    clublog = adif(adif_record(
        CALL="KE8AKW", QSO_DATE="20150228", TIME_ON="122000", BAND="12M",
        MODE="FT8", DXCC="291", CQZ="5",
    ))

    result = AwardMasterService().build(qrz, lotw, clublog)

    assert "<CQZ:1>4" in result["content"]
    assert "<ITUZ:1>8" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:4>LOTW" in result["content"]
    assert any(
        item["field"] == "CQZ" and item["winner"] == "lotw"
        for item in result["report"]["conflicts"]["items"]
    )


def test_confirmed_lotw_history_can_normalize_qrz_only_zone_with_two_observations():
    qrz = adif(
        adif_record(
            CALL="DL1XYZ", QSO_DATE="20260920", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="14", ITUZ="28",
        ),
        adif_record(
            CALL="DL1XYZ", QSO_DATE="20260921", TIME_ON="100000", BAND="12M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="14", ITUZ="28",
        ),
        adif_record(
            CALL="DL1XYZ", QSO_DATE="20260922", TIME_ON="100000", BAND="15M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="34", ITUZ="14",
        ),
    )
    lotw = adif(
        adif_record(
            CALL="DL1XYZ", QSO_DATE="20260920", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="14", ITUZ="28",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="DL1XYZ", QSO_DATE="20260921", TIME_ON="100000", BAND="12M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="14", ITUZ="28",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert result["content"].count("<CQZ:2>14") == 3
    assert result["content"].count("<ITUZ:2>28") == 3
    assert result["report"]["data_quality"]["cqz_normalized_by_same_call_lotw_history"] == 1
    assert result["report"]["data_quality"]["ituz_normalized_by_same_call_lotw_history"] == 1


def test_qrz_only_plausible_grid_is_never_removed_without_source_native_evidence():
    qrz = adif(adif_record(
        CALL="K2IDB", QSO_DATE="20260927", TIME_ON="123000", BAND="15M",
        MODE="FT8", DXCC="202", COUNTRY="Puerto Rico", GRIDSQUARE="FK68KJ", CQZ="8",
    ))
    lotw = adif(adif_record(
        CALL="K2IDB", QSO_DATE="20260927", TIME_ON="123000", BAND="15M",
        MODE="FT8",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<GRIDSQUARE:6>FK68KJ" in result["content"]
    assert "<CQZ:1>8" in result["content"]

def test_qrz_lotw_zone_consensus_is_never_overridden_by_other_calls_history():
    qrz = adif(
        adif_record(
            CALL="W3GLH", QSO_DATE="20150531", TIME_ON="200500", BAND="10M",
            MODE="SSB", DXCC="291", GRIDSQUARE="EN91VC", CQZ="5", ITUZ="8",
        ),
    )
    lotw = adif(
        adif_record(
            CALL="W3GLH", QSO_DATE="20150531", TIME_ON="200500", BAND="10M",
            MODE="SSB", DXCC="291", GRIDSQUARE="EN91VC", CQZ="05", ITUZ="08",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="K3AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EN91AA", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="K3BBB", QSO_DATE="20260102", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EN91BB", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert "<CQZ:1>5" in result["content"]
    assert "<ITUZ:1>8" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:9>CONSENSUS" in result["content"]
    assert result["report"]["data_quality"].get("cqz_normalized_by_same_call_lotw_history", 0) == 0


def test_cross_callsign_dxcc_grid_history_never_changes_qrz_only_zone():
    qrz = adif(adif_record(
        CALL="K8FER", QSO_DATE="20150606", TIME_ON="211900", BAND="12M",
        MODE="PSK63", DXCC="291", GRIDSQUARE="EM88VK", CQZ="5", ITUZ="8",
    ))
    lotw = adif(
        adif_record(
            CALL="K8AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="12M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EM88AA", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="K8BBB", QSO_DATE="20260102", TIME_ON="100000", BAND="12M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EM88BB", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert "<CQZ:1>5" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:3>QRZ" in result["content"]
    assert result["report"]["data_quality"].get("cqz_normalized_by_same_call_lotw_history", 0) == 0


def test_zone_leading_zero_is_equivalent_source_consensus():
    qrz = adif(adif_record(
        CALL="KF5SFJ", QSO_DATE="20150606", TIME_ON="212600", BAND="12M",
        MODE="PSK63", DXCC="291", GRIDSQUARE="EM50LJ", CQZ="4", ITUZ="7",
    ))
    lotw = adif(adif_record(
        CALL="KF5SFJ", QSO_DATE="20150606", TIME_ON="212600", BAND="12M",
        MODE="PSK63", DXCC="291", GRIDSQUARE="EM50LJ", CQZ="04", ITUZ="07",
        QSL_RCVD="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<CQZ:1>4" in result["content"]
    assert "<ITUZ:1>7" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:9>CONSENSUS" in result["content"]
    assert "<APP_QSOMGR_ITUZ_SOURCE:9>CONSENSUS" in result["content"]
    zone_conflicts = [
        item for item in result["report"]["conflicts"]["items"]
        if item.get("field") in {"CQZ", "ITUZ"}
    ]
    assert zone_conflicts == []

def test_cross_callsign_geo_consensus_corrects_only_qrz_derived_grid4_zone_with_five_confirmations():
    qrz = adif(adif_record(
        CALL="KK9AWA", QSO_DATE="20260422", TIME_ON="001000", BAND="10M",
        MODE="FT8", DXCC="291", GRIDSQUARE="EN52", CQZ="37", ITUZ="99",
    ))
    lotw_rows = []
    for i, call in enumerate(("K9A", "K9B", "K9C", "K9D", "K9E")):
        lotw_rows.append(adif_record(
            CALL=call, QSO_DATE=f"20260{1+i}01", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EN52", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ))

    result = AwardMasterService().build(qrz, adif(*lotw_rows))

    assert "<CQZ:1>4" in result["content"]
    assert "<ITUZ:1>8" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:18>LOTW_GEO_CONSENSUS" in result["content"]
    assert "<APP_QSOMGR_ITUZ_SOURCE:18>LOTW_GEO_CONSENSUS" in result["content"]
    assert result["report"]["data_quality"]["cqz_normalized_by_lotw_geo_consensus"] == 1
    assert result["report"]["data_quality"]["ituz_normalized_by_lotw_geo_consensus"] == 1


def test_cross_callsign_geo_consensus_never_overrides_qrz_lotw_consensus_even_with_five_confirmations():
    qrz = adif(adif_record(
        CALL="W3GLH", QSO_DATE="20150531", TIME_ON="200500", BAND="10M",
        MODE="SSB", DXCC="291", GRIDSQUARE="EN91VC", CQZ="5", ITUZ="8",
    ))
    lotw_rows = [
        adif_record(
            CALL="W3GLH", QSO_DATE="20150531", TIME_ON="200500", BAND="10M",
            MODE="SSB", DXCC="291", GRIDSQUARE="EN91VC", CQZ="05", ITUZ="08",
            QSL_RCVD="Y",
        )
    ]
    for i, call in enumerate(("K3A", "K3B", "K3C", "K3D", "K3E")):
        lotw_rows.append(adif_record(
            CALL=call, QSO_DATE=f"20260{1+i}02", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="291", GRIDSQUARE="EN91", CQZ="4", ITUZ="8",
            QSL_RCVD="Y",
        ))

    result = AwardMasterService().build(qrz, adif(*lotw_rows))

    assert "<CQZ:1>5" in result["content"]
    assert "<ITUZ:1>8" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:9>CONSENSUS" in result["content"]
    assert result["report"]["data_quality"].get("cqz_normalized_by_lotw_geo_consensus", 0) == 0


def test_grid6_geo_consensus_requires_only_two_unanimous_confirmations_for_qrz_derived_zone():
    qrz = adif(adif_record(
        CALL="CX2JO", QSO_DATE="20260705", TIME_ON="134400", BAND="15M",
        MODE="FT8", DXCC="144", GRIDSQUARE="GF18AO", CQZ="2", ITUZ="1",
    ))
    lotw = adif(
        adif_record(
            CALL="CX1AA", QSO_DATE="20260101", TIME_ON="100000", BAND="15M",
            MODE="FT8", DXCC="144", GRIDSQUARE="GF18AO", CQZ="13", ITUZ="14",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="CX2BB", QSO_DATE="20260102", TIME_ON="100000", BAND="15M",
            MODE="FT8", DXCC="144", GRIDSQUARE="GF18AO", CQZ="13", ITUZ="14",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert "<CQZ:2>13" in result["content"]
    assert "<ITUZ:2>14" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:18>LOTW_GEO_CONSENSUS" in result["content"]

def test_grid6_never_falls_back_to_grid4_geo_consensus():
    qrz = adif(adif_record(
        CALL="EA4HPY", QSO_DATE="20260301", TIME_ON="120000", BAND="10M",
        MODE="FT8", DXCC="281", GRIDSQUARE="IN70AA", CQZ="99", ITUZ="99",
    ))
    lotw_rows = []
    for i, (call, grid) in enumerate((
        ("EA4A", "IN70BB"), ("EA4B", "IN70CC"), ("EA4C", "IN70DD"),
        ("EA4D", "IN70EE"), ("EA4E", "IN70FF"),
    )):
        lotw_rows.append(adif_record(
            CALL=call, QSO_DATE=f"20260{1+i}02", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="281", GRIDSQUARE=grid, CQZ="14", ITUZ="37",
            QSL_RCVD="Y",
        ))

    result = AwardMasterService().build(qrz, adif(*lotw_rows))

    assert "<GRIDSQUARE:6>IN70AA" in result["content"]
    assert "<CQZ:2>99" in result["content"]
    assert "<ITUZ:2>99" in result["content"]
    assert result["report"]["data_quality"].get("cqz_normalized_by_lotw_geo_consensus", 0) == 0
    assert result["report"]["data_quality"].get("ituz_normalized_by_lotw_geo_consensus", 0) == 0


def test_grid8_never_falls_back_to_grid6_or_grid4_consensus():
    qrz = adif(adif_record(
        CALL="F1TIM", QSO_DATE="20260321", TIME_ON="175800", BAND="10M",
        MODE="FT8", DXCC="227", GRIDSQUARE="JN35AV60", CQZ="99", ITUZ="99",
    ))
    lotw = adif(
        adif_record(
            CALL="F1AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="227", GRIDSQUARE="JN35AV61", CQZ="14", ITUZ="27",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="F1BBB", QSO_DATE="20260102", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="227", GRIDSQUARE="JN35AV62", CQZ="14", ITUZ="27",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert "<GRIDSQUARE:8>JN35AV60" in result["content"]
    assert "<CQZ:2>99" in result["content"]
    assert "<ITUZ:2>99" in result["content"]


def test_malformed_grid_is_reduced_to_longest_valid_prefix_and_audited():
    qrz = adif(adif_record(
        CALL="EA4HPY", QSO_DATE="20260301", TIME_ON="120000", BAND="10M",
        MODE="FT8", DXCC="281", GRIDSQUARE="IN70X", CQZ="14", ITUZ="37",
    ))
    lotw = adif(adif_record(
        CALL="EA4HPY", QSO_DATE="20260301", TIME_ON="120000", BAND="10M",
        MODE="FT8", DXCC="281", CQZ="14", ITUZ="37", QSL_RCVD="Y",
    ))

    service = AwardMasterService()
    result = service.build(qrz, lotw)
    audit = service.audit_csv(result)

    assert "<GRIDSQUARE:4>IN70" in result["content"]
    assert "IN70X" not in result["content"]
    assert result["report"]["data_quality"]["malformed_grid_reduced_to_valid_prefix"] == 1
    assert "EA4HPY" in audit
    assert "IN70X" in audit
    assert "IN70" in audit
    assert "maior prefixo válido" in audit


def test_valid_eight_character_maidenhead_grid_is_preserved():
    qrz = adif(adif_record(
        CALL="F1TIM", QSO_DATE="20260321", TIME_ON="175800", BAND="10M",
        MODE="FT8", DXCC="227", GRIDSQUARE="JN35AV60", CQZ="14", ITUZ="27",
    ))
    lotw = adif(adif_record(
        CALL="F1TIM", QSO_DATE="20260321", TIME_ON="175800", BAND="10M",
        MODE="FT8", DXCC="227", GRIDSQUARE="JN35AV60", CQZ="14", ITUZ="27",
        QSL_RCVD="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<GRIDSQUARE:8>JN35AV60" in result["content"]
    assert result["report"]["data_quality"].get("malformed_grid_reduced_to_valid_prefix", 0) == 0
    assert result["report"]["data_quality"].get("malformed_grid_removed", 0) == 0

def test_same_call_grid4_history_may_correct_precise_qrz_only_zone():
    qrz = adif(adif_record(
        CALL="DO9SAM", QSO_DATE="20260528", TIME_ON="174000", BAND="15M",
        MODE="FT8", DXCC="230", GRIDSQUARE="JO61GI", CQZ="34", ITUZ="14",
    ))
    lotw = adif(
        adif_record(
            CALL="DO9SAM", QSO_DATE="20260110", TIME_ON="100000", BAND="10M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61AA", CQZ="14", ITUZ="28",
            QSL_RCVD="Y",
        ),
        adif_record(
            CALL="DO9SAM", QSO_DATE="20260210", TIME_ON="100000", BAND="12M",
            MODE="FT8", DXCC="230", GRIDSQUARE="JO61BB", CQZ="14", ITUZ="28",
            QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert "<GRIDSQUARE:6>JO61GI" in result["content"]
    assert "<CQZ:2>14" in result["content"]
    assert "<ITUZ:2>28" in result["content"]
    assert "<APP_QSOMGR_CQZ_SOURCE:12>LOTW_HISTORY" in result["content"]
    assert result["report"]["data_quality"]["cqz_normalized_by_same_call_lotw_history"] == 1
    assert result["report"]["data_quality"]["ituz_normalized_by_same_call_lotw_history"] == 1


def test_lotw_only_near_duplicate_collapses_into_unique_reconciled_qso():
    qrz = adif(adif_record(
        CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
        MODE="FT8", FREQ="28.0740", DXCC="291", GRIDSQUARE="FN31", CQZ="5", ITUZ="8",
    ))
    lotw = adif(
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", GRIDSQUARE="FN31",
            CQZ="5", ITUZ="8", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120130", BAND="10M",
            MODE="FT8", FREQ="28.0741", DXCC="291", GRIDSQUARE="FN31",
            CQZ="5", ITUZ="8", QSL_RCVD="Y",
        ),
    )

    service = AwardMasterService()
    result = service.build(qrz, lotw)
    audit = service.audit_csv(result)

    assert result["report"]["merge"]["master_records"] == 1
    assert result["report"]["merge"]["lotw_only"] == 0
    assert result["report"]["merge"]["lotw_near_duplicates_collapsed"] == 1
    assert result["report"]["data_quality"]["lotw_only_near_duplicate_collapsed"] == 1
    assert "<APP_QSOMGR_LOTW_DUP_COLLAPSED:1>Y" in result["content"]
    assert "QSO_DUPLICATE" in audit
    assert "COLLAPSED_INTO_RECONCILED_QSO" in audit


def test_repeated_lotw_uploads_of_a_reconciled_qso_join_it():
    qrz = adif(adif_record(
        CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
        MODE="FT8", FREQ="28.0740", DXCC="291",
    ))
    lotw = adif(
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120030", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120040", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    # Three confirmed LoTW rows 30 and 40 seconds apart are one QSO uploaded
    # three times: both extra rows join the reconciled QSO.
    assert result["report"]["merge"]["master_records"] == 1
    assert result["report"]["merge"]["lotw_near_duplicates_collapsed"] == 2
    assert result["report"]["data_quality"]["lotw_only_near_duplicate_collapsed"] == 2


def test_lotw_only_near_duplicate_is_preserved_when_it_has_two_reconciled_candidates():
    qrz = adif(
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120200", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291",
        ),
    )
    lotw = adif(
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120000", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120200", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
        adif_record(
            CALL="W1ABC", QSO_DATE="20260930", TIME_ON="120100", BAND="10M",
            MODE="FT8", FREQ="28.0740", DXCC="291", QSL_RCVD="Y",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert result["report"]["merge"]["master_records"] == 3
    assert result["report"]["merge"]["lotw_only"] == 1
    assert result["report"]["merge"]["lotw_near_duplicates_collapsed"] == 0



# --- UltimateAAC import fixes (v2.0.0 export review) ---------------------------


def test_lotw_confirmation_never_reads_as_paper_qsl():
    qrz = adif(adif_record(
        CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184300", BAND="10M", MODE="PSK31",
        FREQ="28.12", QSL_RCVD="N",
    ))
    lotw = adif(
        adif_record(
            CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184300", BAND="10M", MODE="PSK",
            SUBMODE="PSK31", FREQ="28.12", QSL_RCVD="Y", QSLRDATE="20260120",
        ),
        adif_record(
            CALL="KK4KHS", QSO_DATE="20150809", TIME_ON="131600", BAND="20M", MODE="PSK",
            SUBMODE="PSK31", FREQ="14.07", QSL_RCVD="Y", QSLRDATE="20260514",
        ),
    )

    output = AwardMasterService().build(qrz, lotw)["content"]
    records = output.split("<EOR>")

    paired = next(r for r in records if "SQ4OJD" in r)
    assert "<QSL_RCVD:1>N" in paired
    assert "<QSLRDATE:" not in paired
    assert "<LOTW_QSL_RCVD:1>Y" in paired
    assert "<LOTW_QSLRDATE:8>20260120" in paired

    lotw_only = next(r for r in records if "KK4KHS" in r)
    assert "<QSL_RCVD:" not in lotw_only
    assert "<QSLRDATE:" not in lotw_only
    assert "<LOTW_QSL_RCVD:1>Y" in lotw_only
    assert "<LOTW_QSLRDATE:8>20260514" in lotw_only


def test_repeated_lotw_upload_joins_the_strictly_nearest_reconciled_qso():
    qrz = adif(
        adif_record(CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184300", BAND="10M", MODE="PSK31", FREQ="28.12"),
        adif_record(CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184500", BAND="10M", MODE="PSK31", FREQ="28.12"),
    )
    lotw = adif(
        adif_record(CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184300", BAND="10M", MODE="PSK31", FREQ="28.12"),
        adif_record(CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184500", BAND="10M", MODE="PSK31", FREQ="28.12"),
        adif_record(CALL="SQ4OJD", QSO_DATE="20150808", TIME_ON="184332", BAND="10M", MODE="PSK31", FREQ="28.12"),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert result["report"]["merge"]["master_records"] == 2
    assert result["report"]["merge"]["lotw_near_duplicates_collapsed"] == 1
    assert "<TIME_ON:6>184332" not in result["content"]


def test_usb_in_qrz_matches_ssb_in_lotw_and_repeated_upload_is_collapsed():
    qrz = adif(adif_record(
        CALL="CX6AV", QSO_DATE="20260124", TIME_ON="170800", BAND="10m", MODE="USB", FREQ="28.487",
    ))
    lotw = adif(
        adif_record(CALL="CX6AV", QSO_DATE="20260124", TIME_ON="170800", BAND="10M", MODE="SSB", FREQ="28.487"),
        adif_record(CALL="CX6AV", QSO_DATE="20260124", TIME_ON="170858", BAND="10M", MODE="SSB", FREQ="28.487"),
    )

    result = AwardMasterService().build(qrz, lotw)

    assert result["report"]["merge"]["matched_pairs"] == 1
    assert result["report"]["merge"]["master_records"] == 1
    assert "<MODE:3>SSB" in result["content"]
    assert "<SUBMODE:3>USB" in result["content"]


def test_lotw_only_repeated_uploads_collapse_into_the_confirmed_one():
    qrz = adif(adif_record(CALL="PY2AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="15M", MODE="FT8", FREQ="21.074"))
    lotw = adif(
        adif_record(CALL="PY2AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="15M", MODE="FT8", FREQ="21.074"),
        adif_record(CALL="LU1XYZ", QSO_DATE="20260201", TIME_ON="120000", BAND="15M", MODE="FT8", FREQ="21.074"),
        adif_record(
            CALL="LU1XYZ", QSO_DATE="20260201", TIME_ON="120045", BAND="15M", MODE="FT8", FREQ="21.074",
            QSL_RCVD="Y", QSLRDATE="20260202",
        ),
    )

    result = AwardMasterService().build(qrz, lotw)
    lu = [r for r in result["content"].split("<EOR>") if "LU1XYZ" in r]

    assert len(lu) == 1
    assert "<TIME_ON:6>120045" in lu[0]
    assert "<LOTW_QSL_RCVD:1>Y" in lu[0]
    assert result["report"]["data_quality"]["lotw_only_repeated_upload_collapsed"] == 1


def test_text_is_repaired_and_written_as_ascii_and_corrupt_state_is_dropped():
    name = "LABRE Liga de Amadores Brasileiros de Rádio Emissão".encode("utf-8").decode("latin-1")
    qrz = adif(adif_record(
        CALL="ZZ80DF", QSO_DATE="20140221", TIME_ON="200000", BAND="10M", MODE="SSB", FREQ="28.5",
        NAME=name, QTH="Brasília", STATE="SÃ",
    ))
    lotw = adif(adif_record(CALL="ZZ80DF", QSO_DATE="20140221", TIME_ON="200000", BAND="10M", MODE="SSB", FREQ="28.5"))

    result = AwardMasterService().build(qrz, lotw)
    output = result["content"]

    assert output.isascii()
    assert "<NAME:51>LABRE Liga de Amadores Brasileiros de Radio Emissao" in output
    assert "<QTH:8>Brasilia" in output
    assert "<STATE:" not in output
    rows = AwardMasterService().audit_csv(result)
    assert "STATE" in rows and "omitido" in rows


def test_mojibake_cut_in_the_middle_of_a_character_is_trimmed():
    cut = "Gyõr".encode("utf-8").decode("latin-1")[:3]  # "GyÃ"
    assert AwardMasterService._repair_mojibake(cut) == "Gy"
    assert AwardMasterService._repair_mojibake("Ãngelo") == "Ãngelo"


def test_modes_are_written_as_adif_mode_and_submode():
    qrz = adif(
        adif_record(CALL="K1AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="10M", MODE="FT4", FREQ="28.180"),
        adif_record(CALL="K1BBB", QSO_DATE="20260101", TIME_ON="110000", BAND="2M", MODE="DSTAR", FREQ="145.5"),
        adif_record(CALL="K1CCC", QSO_DATE="20260101", TIME_ON="120000", BAND="10M", MODE="PSK63", FREQ="28.12"),
    )
    lotw = adif(adif_record(CALL="K1AAA", QSO_DATE="20260101", TIME_ON="100000", BAND="10M", MODE="MFSK", SUBMODE="FT4", FREQ="28.180"))

    result = AwardMasterService().build(qrz, lotw)
    records = {r.split("<CALL:5>")[1][:5]: r for r in result["content"].split("<EOR>") if "<CALL:5>" in r}

    assert "<MODE:4>MFSK" in records["K1AAA"] and "<SUBMODE:3>FT4" in records["K1AAA"]
    assert "<MODE:12>DIGITALVOICE" in records["K1BBB"] and "<SUBMODE:5>DSTAR" in records["K1BBB"]
    assert "<MODE:3>PSK" in records["K1CCC"] and "<SUBMODE:5>PSK63" in records["K1CCC"]
    assert result["report"]["coverage"]["master"]["ft4_10m_states"] == 0  # no state, but still FT4


def test_frequency_outside_the_band_is_dropped_and_audited():
    qrz = adif(adif_record(CALL="KD7CYB", QSO_DATE="20261008", TIME_ON="150000", BAND="10m", MODE="FT8", FREQ="21.074"))
    lotw = adif(adif_record(
        CALL="KD7CYB", QSO_DATE="20261008", TIME_ON="150000", BAND="10M", MODE="FT8", FREQ="21.074", QSL_RCVD="Y",
    ))

    result = AwardMasterService().build(qrz, lotw)

    assert "<FREQ:" not in result["content"]
    assert "<BAND:3>10m" in result["content"] or "<BAND:3>10M" in result["content"]
    assert result["report"]["data_quality"]["frequency_outside_band_removed"] == 1
    assert "fora da banda 10M" in AwardMasterService().audit_csv(result)


def zone_qso(call, time_on="120000", **fields):
    return adif_record(
        CALL=call, QSO_DATE="20260405", TIME_ON=time_on, BAND="10M", **{"MODE": "FT8", **fields}
    )


def test_unconfirmed_lotw_only_qsos_are_left_out_and_audited():
    qrz = adif(zone_qso("K1ABC", DXCC="291"))
    lotw = adif(
        zone_qso("K1ABC", DXCC="291", QSL_RCVD="Y"),
        zone_qso("PT2MAF", DXCC="108", QSL_RCVD="Y"),
        zone_qso("8Q0JIA", DXCC="159", QSL_RCVD="N"),
    )

    service = AwardMasterService()
    result = service.certified_export(qrz, lotw)
    report = result["report"]

    assert "8Q0JIA" not in result["content"]
    assert "PT2MAF" in result["content"]
    assert report["merge"]["lotw_only"] == 1
    assert report["merge"]["lotw_only_unconfirmed_excluded"] == 1
    # The QSO left out does not count as lost coverage.
    assert report["coverage"]["regressions"] == []
    excluded = [row for row in service.audit_csv(result).splitlines() if row.startswith("excluded,")]
    assert len(excluded) == 1 and "8Q0JIA" in excluded[0]


def test_clublog_supplies_cq_zone_only_when_lotw_has_none():
    qrz = adif(
        zone_qso("KC9ICH", MODE="PSK31", DXCC="291", CQZ="5", ITUZ="8"),
        zone_qso("F6REF", DXCC="227"),
        zone_qso("DL1ABC", DXCC="230", CQZ="14"),
        zone_qso("PY2ABC", DXCC="108", CQZ="11"),
        zone_qso("KH2TJ", DXCC="291", CQZ="3"),
    )
    lotw = adif(zone_qso("DL1ABC", DXCC="230", CQZ="14", QSL_RCVD="Y"))
    clublog = adif(
        zone_qso("KC9ICH", "120045", MODE="PSK", DXCC="291", CQZ="4"),
        zone_qso("F6REF", DXCC="227", CQZ="14"),
        zone_qso("DL1ABC", DXCC="230", CQZ="15"),
        zone_qso("PY2ABC", DXCC="108", CQZ="99"),
        zone_qso("KH2TJ", DXCC="103", CQZ="27"),
    )

    result = AwardMasterService().build(qrz, lotw, clublog)
    zones = {}
    for block in result["content"].split("<EOR>")[:-1]:
        call = block.split("<CALL:")[1].split(">")[1].split("\n")[0]
        zones[call] = block.split("<CQZ:")[1].split(">")[1].split("\n")[0]

    assert zones == {"KC9ICH": "4", "F6REF": "14", "DL1ABC": "14", "PY2ABC": "11", "KH2TJ": "3"}
    assert "<ITUZ:1>8" in result["content"]
    assert result["report"]["data_quality"]["cqz_corrected_by_clublog"] == 1
    assert result["report"]["data_quality"]["cqz_filled_by_clublog"] == 1


def test_snapshot_master_uses_loaded_clublog(tmp_path):
    store = CloudSnapshotStore(root=tmp_path)
    qso = {"CALL": "KC9ICH", "QSO_DATE": "2026-04-05", "TIME_ON": "12:00:00", "BAND": "10M", "MODE": "FT8"}
    store.save("QRZ", [dict(qso, CQZ=5)])
    store.save("LOTW", [dict(qso, QSL_RCVD="N")])
    store.save("CLUBLOG", [dict(qso, CQZ=4)])

    result = AwardMasterService().certified_export_from_snapshots(store)

    assert "<CQZ:1>4" in result["content"]
    assert result["report"]["snapshot_sources"]["CLUBLOG"]["records"] == 1


def test_clublog_zone_loses_to_the_zone_lotw_confirms_for_the_grid():
    qrz = adif(
        zone_qso("KK9AWA", DXCC="291", GRIDSQUARE="EN52", CQZ="4"),
        zone_qso("W9XYZ", DXCC="291", GRIDSQUARE="EN52XU", CQZ="4"),
        zone_qso("K9EMPTY", DXCC="291", GRIDSQUARE="EN52"),
        zone_qso("K9WRONG", DXCC="291", GRIDSQUARE="EN52XU", CQZ="5"),
    )
    lotw = adif(*(
        zone_qso(f"N9A{suffix}", DXCC="291", GRIDSQUARE="EN52", CQZ="4", QSL_RCVD="Y")
        for suffix in "ABCDE"
    ))
    clublog = adif(
        zone_qso("KK9AWA", DXCC="291", CQZ="3"),
        zone_qso("W9XYZ", DXCC="291", CQZ="3"),
        zone_qso("K9EMPTY", DXCC="291", CQZ="3"),
        zone_qso("K9WRONG", DXCC="291", CQZ="4"),
    )

    result = AwardMasterService().build(qrz, lotw, clublog)
    sources = {}
    for block in result["content"].split("<EOR>")[:-1]:
        assert "<CQZ:1>4" in block
        call = block.split("<CALL:")[1].split(">")[1].split("\n")[0]
        sources[call] = block.split("<APP_QSOMGR_CQZ_SOURCE:")[1].split(">")[1].split("\n")[0]

    assert sources["KK9AWA"] == sources["W9XYZ"] == "QRZ"
    assert sources["K9EMPTY"] == "LOTW_GEO_CONSENSUS"
    assert sources["K9WRONG"] == "CLUBLOG"


def master_fields(result):
    rows = {}
    for block in result["content"].split("<EOH>")[-1].split("<EOR>")[:-1]:
        row = dict(re.findall(r"<([A-Z_]+):\d+>([^\n<]*)", block))
        rows[row["CALL"]] = row
    return rows


def test_unconfirmed_state_that_does_not_fit_the_grid_is_omitted():
    qrz = adif(
        # Operating away from home: IL address, Kansas grid.
        zone_qso("K9IO", DXCC="291", GRIDSQUARE="EM19", STATE="IL", CNTY="IL,Lake", CQZ="5"),
        # The county fits the grid, so only the state goes.
        zone_qso("K4JCY", DXCC="291", GRIDSQUARE="EL97SO", STATE="VA", CNTY="FL,Indian River", CQZ="5"),
        # The grid spans zones 4 and 5: the wrong zone is omitted, not guessed.
        zone_qso("NT6X", DXCC="291", GRIDSQUARE="EM74", STATE="CA", CQZ="3"),
        zone_qso("N3VLF", DXCC="291", GRIDSQUARE="EM72GO", STATE="AL", CNTY="AL,Lee", CQZ="5"),
        zone_qso("KA1MXL", DXCC="291", GRIDSQUARE="FN41HS", STATE="RI", CNTY="RI,Kent", CQZ="5"),
        zone_qso("W9NOGRID", DXCC="291", STATE="WI", CQZ="4"),
        zone_qso("AH6FX", DXCC="110", GRIDSQUARE="BL01XK", STATE="VA", CQZ="31"),
        zone_qso("N7KP", DXCC="202", GRIDSQUARE="FK68", STATE="PR", CNTY="PR,Moca", CQZ="8"),
        zone_qso("KP4AA", DXCC="202", GRIDSQUARE="FK68", STATE="PR", CQZ="8"),
        zone_qso("ZV8PA", DXCC="108", GRIDSQUARE="AA00aa", CQZ="11"),
    )
    lotw = adif(zone_qso("KA1MXL", DXCC="291", QSL_RCVD="N"))

    result = AwardMasterService().certified_export(qrz, lotw)
    rows = master_fields(result)

    assert "STATE" not in rows["K9IO"] and "CNTY" not in rows["K9IO"]
    assert rows["K9IO"]["CQZ"] == "4" and rows["K9IO"]["APP_QSOMGR_CQZ_SOURCE"] == "GRID"
    assert "STATE" not in rows["K4JCY"] and rows["K4JCY"]["CNTY"] == "FL,Indian River"
    assert "STATE" not in rows["NT6X"] and "CQZ" not in rows["NT6X"]
    assert rows["N3VLF"]["STATE"] == "AL" and rows["N3VLF"]["CQZ"] == "4"
    assert rows["KA1MXL"]["STATE"] == "RI" and rows["KA1MXL"]["CQZ"] == "5"
    assert rows["W9NOGRID"]["STATE"] == "WI"
    assert "STATE" not in rows["AH6FX"]
    assert "STATE" not in rows["N7KP"] and rows["N7KP"]["CNTY"] == "PR,Moca"
    assert rows["KP4AA"]["STATE"] == "PR"
    assert "GRIDSQUARE" not in rows["ZV8PA"]
    assert "K9IO" in AwardMasterService().audit_csv(result)


def test_state_confirmed_by_lotw_is_kept_even_outside_the_grid():
    qso = zone_qso("K1SFA", DXCC="291", GRIDSQUARE="FN31LL", STATE="MA", CNTY="MA,Berkshire", CQZ="5", QSL_RCVD="Y")

    rows = master_fields(AwardMasterService().build(adif(qso), adif(qso)))

    assert rows["K1SFA"]["STATE"] == "MA" and rows["K1SFA"]["CNTY"] == "MA,Berkshire"


def test_grid_table_covers_every_state():
    states = set().union(*STATES_BY_GRID4.values())

    assert states == US_STATES | {"DC"}
    assert STATES_BY_GRID4["FN41"] == {"CT", "MA", "NY", "RI"}
    assert STATES_BY_GRID4["DM79"] == {"CO"}


def test_confirmed_state_outranks_a_grid_in_another_state():
    confirmed = {"DXCC": "291", "CQZ": "5", "QSL_RCVD": "Y"}
    log = adif(
        # Berks county, PA, but the square is in New Jersey: FN20 fits both.
        zone_qso("AA3B", GRIDSQUARE="FN20RE", STATE="PA", **confirmed),
        # No part of FN31 is in Massachusetts, and another QSO has the grid.
        zone_qso("K1SFA", GRIDSQUARE="FN31LL", STATE="MA", **confirmed),
        zone_qso("W1AA", GRIDSQUARE="FN31", STATE="CT", **confirmed),
        # The only QSO with the grid keeps it.
        zone_qso("KA0NC", GRIDSQUARE="EN20CT", STATE="NE", **{**confirmed, "CQZ": "4"}),
        # The square is shared by both states.
        zone_qso("K2DBK", GRIDSQUARE="FN21XB", STATE="NJ", **confirmed),
    )

    result = AwardMasterService().certified_export(log, log)
    rows = master_fields(result)

    assert rows["AA3B"]["STATE"] == "PA" and rows["AA3B"]["GRIDSQUARE"] == "FN20"
    assert rows["K1SFA"]["STATE"] == "MA" and "GRIDSQUARE" not in rows["K1SFA"]
    assert rows["KA0NC"]["GRIDSQUARE"] == "EN20"
    assert rows["K2DBK"]["GRIDSQUARE"] == "FN21XB"
    assert "FN20RE" in AwardMasterService().audit_csv(result)


def test_unconfirmed_state_is_checked_against_the_precise_grid():
    qrz = adif(zone_qso("W2WTF", DXCC="291", GRIDSQUARE="EM84PM", STATE="GA", CQZ="5"))
    lotw = adif(zone_qso("W2WTF", DXCC="291", QSL_RCVD="N"))

    assert "STATE" not in master_fields(AwardMasterService().certified_export(qrz, lotw))["W2WTF"]


def test_zones_the_grid_rules_out_are_omitted():
    sicily = [
        zone_qso(f"IT9{letter}AA", DXCC="248", GRIDSQUARE="JM78", CQZ="15", ITUZ="28", QSL_RCVD="Y")
        for letter in "ABCDEFGH"
    ]
    log = adif(
        *sicily,
        zone_qso("IT9LCC", DXCC="248", GRIDSQUARE="JM78SF", CQZ="33", ITUZ="37", QSL_RCVD="Y"),
        zone_qso("HA3FOK/MM", DXCC="0", GRIDSQUARE="FL71", CQZ="15", ITUZ="28", QSL_RCVD="Y"),
        zone_qso("VA2WM", DXCC="1", GRIDSQUARE="FN58UI", STATE="QC", CQZ="2", QSL_RCVD="Y"),
        zone_qso("VO2AA", DXCC="1", GRIDSQUARE="GO03", STATE="NL", CQZ="2", QSL_RCVD="Y"),
    )

    rows = master_fields(AwardMasterService().build(log, log))

    assert rows["IT9AAA"]["CQZ"] == "15" and "CQZ" not in rows["IT9LCC"] and "ITUZ" not in rows["IT9LCC"]
    assert "CQZ" not in rows["HA3FOK/MM"] and "ITUZ" not in rows["HA3FOK/MM"]
    assert "CQZ" not in rows["VA2WM"] and rows["VO2AA"]["CQZ"] == "2"


def test_calls_ultimateaac_cannot_read_stay_in_the_master():
    log = adif(
        zone_qso("W1AW/7OR", DXCC="291", STATE="OR"),
        zone_qso("KM6RM", DXCC="291", STATE="FL", GRIDSQUARE="EL87"),
        zone_qso("K2IDA", DXCC="202", GRIDSQUARE="FK68"),
    )

    result = AwardMasterService().certified_export(log, log)
    rows = master_fields(result)

    assert set(rows) == {"W1AW/7OR", "KM6RM", "K2IDA"}
    assert rows["W1AW/7OR"]["STATE"] == "OR"
    assert result["audit"]["excluded"] == []


def test_grid6_table():
    assert states_of_grid6("FN20RE") == {"NJ"}
    assert states_of_grid6("FN21XB66") == {"NJ", "NY"}
    assert states_of_grid6("DM79AA") is None and states_of_grid6("FN20") is None
    assert not state_reaches_grid4("MA", "FN31") and state_reaches_grid4("PA", "FN20")
    for grid4 in _SUBSQUARES:
        squares = _squares(grid4)
        assert len(squares) == 576
        assert set().union(*squares) <= STATES_BY_GRID4[grid4]


def iota_qso(call, dxcc, iota="", **fields):
    values = dict(CALL=call, QSO_DATE="20260315", TIME_ON="120000", BAND="15M", MODE="FT8", FREQ="21.074", **fields)
    if dxcc:
        values["DXCC"] = dxcc
    if iota:
        values["IOTA"] = iota
    return adif_record(**values)


@pytest.mark.parametrize("call, qrz, lotw, expected", [
    # LoTW confirms a Dodecanese group for a German station.
    ("DO1KRT", ("230", ""), ("230", "EU-001"), ""),
    # The QRZ group fits, the confirmed LoTW one does not.
    ("G0VUH", ("223", "EU-005"), ("223", "EU-001"), "EU-005"),
    ("PY2GM", ("108", "AF-001"), ("108", "AF-001"), ""),
    ("T77NC", ("278", "EU-155"), ("278", ""), ""),
    # The sources disagree on the country: Sardinia is valid for QRZ's.
    ("IS0UDF", ("225", "EU-024"), ("248", "EU-024"), "EU-024"),
    ("IW4BPE", ("248", "EU-155"), ("248", "EU-155"), "EU-155"),
    # Nothing to judge by: unknown group, no country, or at sea.
    ("DO1KRT", ("230", "EU-999"), ("230", "EU-999"), "EU-999"),
    ("DO1KRT", ("", "EU-001"), ("", "EU-001"), "EU-001"),
    ("DO1KRT/MM", ("230", "EU-001"), ("230", "EU-001"), "EU-001"),
])
def test_iota_group_of_another_country_is_left_out(call, qrz, lotw, expected):
    result = AwardMasterService().build(
        adif(iota_qso(call, *qrz)), adif(iota_qso(call, *lotw, QSL_RCVD="Y")),
    )

    assert re.findall(r"<IOTA:\d+>(\S+)", result["content"]) == ([expected] if expected else [])
    assert result["report"]["safe_to_export"] is True


def test_foreign_iota_is_removed_from_single_source_qsos_and_audited():
    result = AwardMasterService().build(
        adif(iota_qso("F4IVG", "227", "OC-055")), adif(iota_qso("AC0WL", "291", "AF-001", QSL_RCVD="Y")),
    )

    assert "<IOTA:" not in result["content"]
    assert result["report"]["safe_to_export"] is True
    assert result["report"]["data_quality"]["iota_outside_dxcc_removed"] == 2
    items = [c for c in result["audit"]["conflicts"] if c["field"] == "IOTA"]
    assert [(c["call"], c["qrz"], c["lotw"], c["resolution"]) for c in items] == [
        ("F4IVG", "OC-055", "", ""), ("AC0WL", "", "AF-001", ""),
    ]
