"""Shared pytest fixtures."""
import pytest

from app.adapters.cloud_logs import WRLCloudAdapter


@pytest.fixture(autouse=True)
def _no_wrl_pacing(monkeypatch):
    """Mock transports answer instantly; real WRL pacing is covered in test_wrl_sync_speed."""
    monkeypatch.setattr(WRLCloudAdapter, "read_interval", 0.0)
    monkeypatch.setattr(WRLCloudAdapter, "_next_read_slot", 0.0)
    monkeypatch.setattr(WRLCloudAdapter, "_rl_until", 0.0)
    monkeypatch.setattr(WRLCloudAdapter, "_header_paced", False)
