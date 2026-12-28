"""Optional routine: the automatic eQSL -> QRZ update, without the clicks.

Off until the operator turns it on. It does exactly what the button does for
the automatic (strict 1:1, two minutes) list, only while the app is open, and
never touches the review list. A failed download is tried again an hour later,
three times at most. Anything unusual while writing turns the routine off and
leaves the reason on screen, instead of trying again by itself.
"""
from __future__ import annotations

from datetime import datetime, UTC
import logging
import threading
import time
from typing import Any, Dict, Optional

from ..core.log_privacy import redact
from .integrity_service import IntegrityStore, _failure_type
from .product_service import ProductService

logger = logging.getLogger(__name__)


class EqslAutoRoutine:
    CHECK_SECONDS = 90
    MIN_HOURS, MAX_HOURS, DEFAULT_HOURS = 6, 168, 24
    # Far above a normal day. More than this deserves a person looking first.
    MAX_PER_RUN = 100
    RETRY_SECONDS = 3600
    MAX_READ_FAILURES = 3

    _guard = threading.RLock()
    _running = threading.Lock()
    _thread: Optional[threading.Thread] = None
    _stop = threading.Event()

    @classmethod
    def settings(cls) -> Dict[str, Any]:
        store = IntegrityStore()
        enabled = bool(store.setting("eqsl_auto_enabled", False))
        hours = cls._hours(store.setting("eqsl_auto_interval_hours", cls.DEFAULT_HOURS))
        last = float(store.setting("eqsl_auto_last_started", 0) or 0)
        return {
            "enabled": enabled,
            "interval_hours": hours,
            "last_started": datetime.fromtimestamp(last, UTC).isoformat() if last else None,
            "next_due_seconds": round(max(0, hours * 3600 - (time.time() - last))) if enabled else None,
            "last_result": store.setting("eqsl_auto_last_result"),
            "max_per_run": cls.MAX_PER_RUN,
        }

    @classmethod
    def _hours(cls, value: Any) -> int:
        return max(cls.MIN_HOURS, min(cls.MAX_HOURS, int(value)))

    @classmethod
    def configure(cls, enabled: bool, interval_hours: int = DEFAULT_HOURS) -> Dict[str, Any]:
        store = IntegrityStore()
        was_enabled = bool(store.setting("eqsl_auto_enabled", False))
        store.set_setting("eqsl_auto_interval_hours", cls._hours(interval_hours))
        store.set_setting("eqsl_auto_enabled", bool(enabled))
        if enabled and not was_enabled:
            store.set_setting("eqsl_auto_read_failures", 0)
            # The first run waits a whole interval: turning it on writes nothing.
            store.set_setting("eqsl_auto_last_started", time.time())
        return cls.settings()

    @classmethod
    def start(cls) -> None:
        with cls._guard:
            if cls._thread is not None and cls._thread.is_alive():
                return
            cls._stop.clear()
            cls._thread = threading.Thread(target=cls._loop, daemon=True, name="eqsl-qrz-routine")
            cls._thread.start()

    @classmethod
    def _loop(cls) -> None:
        while not cls._stop.wait(cls.CHECK_SECONDS):
            try:
                cls.tick()
            except Exception:
                # The routine must never bring down the local API.
                logger.exception("eQSL -> QRZ routine failed")

    @classmethod
    def tick(cls, service_factory=ProductService) -> Dict[str, Any]:
        settings = cls.settings()
        if not settings["enabled"] or settings["next_due_seconds"] > 0:
            return {"started": False, "reason": "not_due_or_disabled"}
        from .parallel_sync_service import parallel_sync
        if parallel_sync.active():
            return {"started": False, "reason": "sync_in_progress"}
        if not cls._running.acquire(blocking=False):
            return {"started": False, "reason": "already_running"}
        try:
            return cls._run(service_factory())
        finally:
            cls._running.release()

    @classmethod
    def _run(cls, service: ProductService) -> Dict[str, Any]:
        store = IntegrityStore()
        store.set_setting("eqsl_auto_last_started", time.time())
        updated, stars, turn_off = 0, 0, None
        try:
            pending = service.eqsl_qrz_plan(refresh=True)["summary"]["safe_updates"]
        except Exception as exc:
            return cls._read_failed(store, redact(str(exc)))
        store.set_setting("eqsl_auto_read_failures", 0)
        try:
            if pending > cls.MAX_PER_RUN:
                turn_off = f"Há {pending} atualizações de uma vez, acima do limite de {cls.MAX_PER_RUN}. Confira e aplique na tela."
            elif pending and cls.settings()["enabled"]:
                result = service.eqsl_qrz_apply(confirm=True, limit=cls.MAX_PER_RUN)
                updated = int(result.get("updated") or 0)
                lost = result.get("confirmation_lost") or []
                stars = sum(1 for row in lost if row.get("lotw"))
                if len(lost) > stars:
                    turn_off = "Um QSO confirmado só pelo QRZ deixou de aparecer como confirmado."
                elif result.get("stopped"):
                    turn_off = str(result["stopped"])
                elif result.get("errors"):
                    turn_off = f"{len(result['errors'])} QSO(s) com erro."
        except Exception as exc:
            turn_off = redact(str(exc))
        return cls._finish(store, updated, turn_off, stars=stars)

    @classmethod
    def _read_failed(cls, store: IntegrityStore, error: str) -> Dict[str, Any]:
        """Nothing was written: usually just the connection."""
        failures = int(store.setting("eqsl_auto_read_failures", 0) or 0) + 1
        if failures >= cls.MAX_READ_FAILURES or _failure_type(error) == "AUTH":
            store.set_setting("eqsl_auto_read_failures", 0)
            return cls._finish(store, 0, error)
        store.set_setting("eqsl_auto_read_failures", failures)
        wait = cls.settings()["interval_hours"] * 3600 - cls.RETRY_SECONDS
        store.set_setting("eqsl_auto_last_started", time.time() - wait)
        return cls._finish(store, 0, None, error)

    @staticmethod
    def _finish(
        store: IntegrityStore,
        updated: int,
        turn_off: Optional[str],
        retry: Optional[str] = None,
        stars: int = 0,
    ) -> Dict[str, Any]:
        if turn_off:
            store.set_setting("eqsl_auto_enabled", False)
        outcome = {
            "at": datetime.now(UTC).isoformat(),
            "updated": updated,
            "turned_off": turn_off,
            "will_retry": retry,
            "stars_lost": stars,
        }
        store.set_setting("eqsl_auto_last_result", outcome)
        return {"started": True, **outcome}
