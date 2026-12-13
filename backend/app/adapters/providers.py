"""Registry of the cloud logbook adapters, one class per provider."""
from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from .cloud_logs import ClubLogCloudAdapter, CloudLogAdapter, CloudProviderError, WRLCloudAdapter
from .eqsl_cloud import EQSLCloudAdapter
from .hrdlog import HRDLogCloudAdapter
from .qrz_cloud import QRZCloudAdapter

PROVIDERS: Dict[str, type[CloudLogAdapter]] = {
    "QRZ": QRZCloudAdapter,
    "WRL": WRLCloudAdapter,
    "CLUBLOG": ClubLogCloudAdapter,
    "EQSL": EQSLCloudAdapter,
    "HRDLOG": HRDLogCloudAdapter,
}


def adapter_for(provider: str, credentials: Dict[str, Any], client: Optional[httpx.Client] = None) -> CloudLogAdapter:
    name = provider.strip().upper()
    cls = PROVIDERS.get(name)
    if not cls:
        raise CloudProviderError(f"Unsupported provider: {provider}")
    return cls(credentials, client=client)
