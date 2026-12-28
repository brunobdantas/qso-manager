from __future__ import annotations

import logging

import httpx
import pytest

from app.adapters.cloud_logs import CloudProviderError
from app.adapters.eqsl_cloud import EQSLCloudAdapter
from app.adapters.online_providers import EQSLInboxAdapter
from app.core.log_privacy import configure_file_logging, redact, scrub_log_file
from app.services.cloud_hub_service import CloudHubService
from app.services.cloud_snapshot_store import CloudSnapshotStore

EQSL_LINE = (
    'INFO HTTP Request: GET https://www.eqsl.cc/qslcard/DownloadInbox.cfm'
    '?Username=PY0TEST&Password=s3cr%26et&RcvdSince=19000101 "HTTP/1.1 200 OK"'
)
LOTW_LINE = "INFO GET https://lotw.arrl.org/lotwuser/lotwreport.adi?login=py0test&password=hunter2&qso_query=1"


@pytest.fixture
def restore_logging():
    root = logging.getLogger()
    saved, level = root.handlers[:], root.level
    names = {name: logging.getLogger(name).level for name in ("httpx", "httpcore")}
    yield
    for handler in root.handlers[:]:
        if handler not in saved:
            root.removeHandler(handler)
            handler.close()
    root.handlers[:] = saved
    root.setLevel(level)
    for name, value in names.items():
        logging.getLogger(name).setLevel(value)


def test_redact_masks_credentials_and_keeps_the_rest():
    text = redact(EQSL_LINE + "\n" + LOTW_LINE)
    for secret in ("PY0TEST", "s3cr", "26et", "py0test", "hunter2"):
        assert secret not in text
    assert "RcvdSince=19000101" in text
    assert "qso_query=1" in text
    assert '"HTTP/1.1 200 OK"' in text


def test_scrub_rewrites_only_when_needed_and_keeps_the_recent_part(tmp_path):
    path = tmp_path / "startup.log"
    path.write_text("".join(f"line {n}\n" for n in range(500)) + EQSL_LINE + "\n", encoding="utf-8")

    assert scrub_log_file(path, max_bytes=400) is True
    text = path.read_text(encoding="utf-8")
    assert "s3cr" not in text
    assert "line 499" in text and "line 1\n" not in text
    assert text.startswith("line ")
    assert scrub_log_file(path, max_bytes=400) is False


def test_file_logging_never_stores_credentials(tmp_path, restore_logging):
    path = tmp_path / "startup.log"
    path.write_text(LOTW_LINE + "\n", encoding="utf-8")

    configure_file_logging(path)
    logging.info(EQSL_LINE)
    try:
        raise RuntimeError(LOTW_LINE)
    except RuntimeError:
        logging.exception("sync failed")
    logging.getLogger("httpx").info("request noise")

    text = path.read_text(encoding="utf-8")
    assert "sync failed" in text
    for secret in ("s3cr", "hunter2", "request noise"):
        assert secret not in text


@pytest.mark.parametrize("adapter_class", [EQSLCloudAdapter, EQSLInboxAdapter])
def test_eqsl_http_error_does_not_expose_the_password(adapter_class):
    client = httpx.Client(transport=httpx.MockTransport(lambda _request: httpx.Response(503)))
    adapter = adapter_class({"username": "PY0TEST", "password": "hunter2"}, client=client)
    with pytest.raises(CloudProviderError) as caught:
        adapter.fetch_all()
    assert "503" in str(caught.value)
    assert "hunter2" not in str(caught.value)


def test_old_backups_keep_recent_and_one_per_month(tmp_path):
    store = CloudSnapshotStore(root=tmp_path)
    folder = store.root / "backups"
    folder.mkdir()
    old = [f"qrz-2026{month:02d}{day:02d}T000000Z.json" for month in (1, 2) for day in (1, 15, 28)]
    recent = [f"qrz-202603{day:02d}T000000Z.json" for day in range(1, 11)]
    kept_always = ["qrz-eqsl-live-20260101T000000Z.adi", "notes.json", "hrdlog-20260101T000000Z.json"]
    for name in (*old, *recent, *kept_always):
        (folder / name).write_text("{}", encoding="utf-8")

    assert store.prune_backups() == 4

    names = {item.name for item in folder.iterdir()}
    assert names == {"qrz-20260128T000000Z.json", "qrz-20260228T000000Z.json", *recent, *kept_always}


def test_batch_copies_the_snapshot_once(tmp_path, monkeypatch):
    store = CloudSnapshotStore(root=tmp_path)
    store.save("WRL", [{"CALL": "K1ABC"}])
    copies = []
    monkeypatch.setattr(store, "backup", lambda provider: copies.append(provider) or tmp_path)
    hub = CloudHubService(credentials=object(), snapshots=store)

    for _ in range(3):
        hub._backup("WRL", True)
    assert copies == ["WRL"]
    hub._backup("WRL", False)
    assert copies == ["WRL", "WRL"]
