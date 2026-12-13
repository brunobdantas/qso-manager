"""One adapter class per provider, whatever module is imported first."""
import subprocess
import sys
from pathlib import Path

from app.adapters.eqsl_cloud import EQSLCloudAdapter
from app.adapters.hrdlog import HRDLogCloudAdapter
from app.adapters.providers import PROVIDERS, adapter_for
from app.adapters.qrz_cloud import QRZCloudAdapter

BACKEND = Path(__file__).resolve().parents[1]


def test_registry_uses_the_hardened_adapters():
    assert PROVIDERS["QRZ"] is QRZCloudAdapter
    assert PROVIDERS["EQSL"] is EQSLCloudAdapter
    assert PROVIDERS["HRDLOG"] is HRDLogCloudAdapter
    # The hardened QRZ adapter supports exact update/delete; the old base class did not.
    assert QRZCloudAdapter.capabilities["update"] is True
    assert hasattr(QRZCloudAdapter, "fetch_logids") and hasattr(QRZCloudAdapter, "add_qso")
    assert hasattr(EQSLCloudAdapter, "test_connection") and hasattr(EQSLCloudAdapter, "add_qso")


def test_adapter_for_returns_the_same_classes():
    assert isinstance(adapter_for("qrz", {"api_key": "x"}), QRZCloudAdapter)
    assert isinstance(adapter_for("EQSL", {"username": "PU2BRU", "password": "x"}), EQSLCloudAdapter)


def test_import_order_does_not_change_the_registry():
    # Before 2.0 the hardened QRZ/eQSL adapters were patched into a shared
    # registry only when cloud_hub_fast_service was imported.
    code = (
        "from app.services.cloud_hub_service import PROVIDERS;"
        "print(PROVIDERS['QRZ'].__module__, PROVIDERS['EQSL'].__module__)"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, check=True)
    assert out.stdout.split() == ["app.adapters.qrz_cloud", "app.adapters.eqsl_cloud"]
