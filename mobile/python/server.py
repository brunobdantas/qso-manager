"""Starts the desktop backend inside the Android app.

The interface runs in the app's WebView and talks to this server on
127.0.0.1. Other apps on the phone can reach that address too, so every request
must carry the session cookie that only the WebView has.
"""
from __future__ import annotations

import hmac
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs

HOST = "127.0.0.1"
# Always the same port when it is free: the saved theme and filters belong to
# the address, port included.
PORT = 18473
COOKIE = "qso_session"
SAVE_PATH = "/android/save"
BARS_PATH = "/android/bars"
# Threads the backend names after the work they do; see busy().
WORK_THREADS = ("qso-sync", "qso-provider", "qso-bulk", "qso-edit", "wrl-align", "wrl-win")
START_TIMEOUT = 120

_gate = None


def save_to_downloads(path: str, name: str) -> str:
    from java import jclass

    return str(jclass("net.pu2bru.qsomanager.Phone").saveToDownloads(path, name))


def set_bars(color: str, light: bool) -> None:
    from java import jclass

    jclass("net.pu2bru.qsomanager.Phone").setBars(color, light)


def safe_name(name: str) -> str:
    clean = "".join("_" if c in '\\/:*?"<>|' or ord(c) < 32 else c for c in name).strip(" .")
    return clean[:120] or "QSO-Manager.txt"


class Gate:
    """Checks the session cookie, and answers what only the phone can do."""

    def __init__(self, app, token: str) -> None:
        self.app = app
        self.token = token
        self.writing = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http" or not self._allowed(scope):
            if scope["type"] == "http":
                await self._reply(send, 403, {"detail": "Acesso negado"})
            return None
        if scope["method"] == "GET":
            return await self.app(scope, receive, send)
        self.writing += 1
        try:
            if scope["method"] == "POST" and scope["path"] == SAVE_PATH:
                return await self._save(scope, receive, send)
            if scope["method"] == "POST" and scope["path"] == BARS_PATH:
                return await self._bars(scope, send)
            return await self.app(scope, receive, send)
        finally:
            self.writing -= 1

    def _allowed(self, scope) -> bool:
        for key, value in scope["headers"]:
            if key == b"cookie":
                try:
                    morsel = SimpleCookie(value.decode("latin-1")).get(COOKIE)
                except CookieError:
                    continue
                if morsel and hmac.compare_digest(morsel.value.encode(), self.token.encode()):
                    return True
        return False

    async def _save(self, scope, receive, send):
        import anyio

        query = parse_qs(scope["query_string"].decode())
        name = safe_name((query.get("name") or [""])[0])
        handle, path = tempfile.mkstemp(prefix="save-")
        try:
            with os.fdopen(handle, "wb") as out:
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    out.write(message.get("body", b""))
                    if not message.get("more_body"):
                        break
            try:
                saved = await anyio.to_thread.run_sync(save_to_downloads, path, name)
            except Exception as exc:
                await self._reply(send, 500, {"detail": f"Não foi possível salvar o arquivo: {exc}"})
                return
            await self._reply(send, 200, {"name": saved})
        finally:
            os.unlink(path)

    async def _bars(self, scope, send):
        query = parse_qs(scope["query_string"].decode())
        color = (query.get("color") or [""])[0]
        if len(color) == 7 and color[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in color[1:]):
            set_bars(color, (query.get("light") or [""])[0] == "1")
        await self._reply(send, 200, {})

    @staticmethod
    async def _reply(send, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode()
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json; charset=utf-8"),
                                (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


def busy() -> bool:
    """True while something would be lost if Android stopped the app."""
    if _gate is not None and _gate.writing:
        return True
    return any(thread.name.startswith(WORK_THREADS) for thread in threading.enumerate())


def load_app(root: Path, data: Path):
    """Imports the backend the way the Windows launcher does, on this phone's packages."""
    os.environ["QSO_MANAGER_PACKAGED"] = "1"
    os.environ["ENVIRONMENT"] = "production"
    os.environ["QSO_MANAGER_DATA_DIR"] = str(data)
    for folder in ("backend", "deps"):
        sys.path.insert(0, str(root / folder))
    import pydantic_compat

    pydantic_compat.install()
    from app.core.log_privacy import configure_file_logging
    from app.core.runtime import ensure_runtime_dirs

    ensure_runtime_dirs()
    configure_file_logging(data / "logs" / "startup.log")
    if hasattr(sys, "getandroidapilevel"):
        import keystore

        keystore.install()
    from app.main import app

    return app


def _listen() -> socket.socket:
    for port in (PORT, 0):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, port))
            return sock
        except OSError:
            sock.close()
    raise RuntimeError("Nenhuma porta local disponível")


def start(root: str, files_dir: str, token: str) -> int:
    global _gate
    data = Path(files_dir) / "qso-manager"
    data.mkdir(parents=True, exist_ok=True)
    os.chdir(data)
    temp = data / "tmp"
    shutil.rmtree(temp, ignore_errors=True)
    temp.mkdir()
    tempfile.tempdir = str(temp)

    _gate = Gate(load_app(Path(root), data), token)
    import uvicorn

    sock = _listen()
    server = uvicorn.Server(uvicorn.Config(_gate, log_level="warning", access_log=False, log_config=None))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, name="server", daemon=True)
    thread.start()
    deadline = time.monotonic() + START_TIMEOUT
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError("O servidor interno não iniciou. Feche o aplicativo e abra de novo.")
        time.sleep(0.05)
    return sock.getsockname()[1]
