"""Runs the backend's test suite on the package set the Android app ships.

Usage: python run_backend_tests.py <build/server/deps> [pytest args]
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[1] / "backend"


def main() -> int:
    deps = Path(sys.argv[1]).resolve()
    # Some tests start another Python, which needs the same preparation.
    hook = Path(tempfile.mkdtemp(prefix="qso-tests-"))
    (hook / "sitecustomize.py").write_text("import pydantic_compat\npydantic_compat.install()\n")
    paths = [str(deps), str(HERE), str(BACKEND), str(hook)]
    sys.path[:0] = paths
    os.environ["PYTHONPATH"] = os.pathsep.join(paths)
    import pydantic_compat

    pydantic_compat.install()
    import pytest

    os.chdir(BACKEND)
    return pytest.main(["-q", *sys.argv[2:]])


if __name__ == "__main__":
    raise SystemExit(main())
