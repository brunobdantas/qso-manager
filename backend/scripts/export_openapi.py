"""Write the FastAPI OpenAPI schema used to generate the frontend API types.

Usage (from the repository root):
    python backend/scripts/export_openapi.py frontend/src/api/openapi.json
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
# Importing the app creates its local database: use a throwaway data folder.
os.environ.setdefault("QSO_MANAGER_DATA_DIR", tempfile.mkdtemp(prefix="qso-openapi-"))

from app.main import app  # noqa: E402


def main() -> int:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "openapi.json")
    schema = app.openapi()
    target.write_text(json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(f"OpenAPI {schema['info']['version']}: {len(schema['paths'])} paths -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
