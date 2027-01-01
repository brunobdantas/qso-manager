"""Packs the backend, its Python packages and the built interface for the app.

Writes app/src/main/assets/server.zip, which the app unpacks on first start.
Needs Python 3.13 (the version inside the app, so the compiled files match) and
frontend/dist, made by ``npm run build`` in frontend/.
"""
from __future__ import annotations

import compileall
import hashlib
import py_compile
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build" / "server"
ASSETS = HERE / "app" / "src" / "main" / "assets"
PYTHON = (3, 13)
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "tests")


def install_packages(target: Path) -> None:
    """Only pure Python wheels: a compiled package would not load on the phone."""
    subprocess.run([
        sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
        "--target", str(target), "--no-deps", "--no-compile", "--only-binary", ":all:",
        "--platform", "any", "--abi", "none", "--implementation", "py",
        "--python-version", ".".join(map(str, PYTHON)),
        "-r", str(HERE / "requirements.txt"),
    ], check=True)
    shutil.rmtree(target / "bin", ignore_errors=True)


def main() -> int:
    if sys.version_info[:2] != PYTHON:
        raise SystemExit(f"Use Python {PYTHON[0]}.{PYTHON[1]}, the version inside the app.")
    dist = ROOT / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the interface first: npm run build in frontend/.")
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir(parents=True)
    install_packages(BUILD / "deps")
    shutil.copytree(ROOT / "backend" / "app", BUILD / "backend" / "app", ignore=SKIP)
    shutil.copytree(HERE / "python", BUILD / "mobile" / "python", ignore=SKIP)
    shutil.copytree(dist, BUILD / "frontend" / "dist")
    compileall.compile_dir(BUILD, quiet=1, workers=0, stripdir=str(BUILD),
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)

    ASSETS.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with zipfile.ZipFile(ASSETS / "server.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in sorted(p for p in BUILD.rglob("*") if p.is_file()):
            name = path.relative_to(BUILD).as_posix()
            data = path.read_bytes()
            digest.update(name.encode() + b"\0" + data)
            bundle.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
    (ASSETS / "server.id").write_text(digest.hexdigest()[:16] + "\n", encoding="utf-8")
    print(f"server.zip: {(ASSETS / 'server.zip').stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
