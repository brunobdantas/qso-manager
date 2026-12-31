"""FastAPI application main entry point."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .core.config import settings
from .core.version import APP_NAME, __version__
from .core.runtime import frontend_dist_dir
from .db.database import engine
from .db.migrate import upgrade_database
from .api import (
    health,
    qsos,
    imports,
    reconciliation,
    backups,
    audit,
    integrations,
    comparisons,
    cloud,
    sync_jobs,
    qso_manager,
    advanced,
    online,
    product,
    qso_edit,
    integrity,
)

# Creates or migrates the local SQLite schema (Alembic, app/db/migrations).
upgrade_database(engine)

from contextlib import asynccontextmanager
from .services.eqsl_auto_service import EqslAutoRoutine
from .services.integrity_monitor import IntegrityMonitor


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # The monitor is opt-in and never performs a remote write.
    IntegrityMonitor.start()
    # Also opt-in. Once on, it writes the strict eQSL -> QRZ updates.
    EqslAutoRoutine.start()
    yield


app = FastAPI(
    title=f"{APP_NAME} API",
    description="Local-first QSO management, ADIF reconciliation, QSL evidence and audited logbook synchronization",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(qsos.router)
app.include_router(imports.router)
app.include_router(reconciliation.router)
app.include_router(backups.router)
app.include_router(audit.router)
app.include_router(integrations.router)
app.include_router(comparisons.router)
app.include_router(cloud.router)
app.include_router(sync_jobs.router)
app.include_router(qso_manager.router)
app.include_router(advanced.router)
app.include_router(online.router)
app.include_router(product.router)
app.include_router(qso_edit.router)
app.include_router(integrity.router)


FRONTEND_DIST = frontend_dist_dir()
ASSETS_DIR = FRONTEND_DIST / "assets"

if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


def _spa_index_response(index):
    # The JS/CSS filenames are content-hashed, but index.html must never keep
    # pointing a just-upgraded installation at the previous release assets.
    return FileResponse(index, headers={
        "Cache-Control": "no-store, max-age=0",
        "Pragma": "no-cache",
    })


@app.get("/", include_in_schema=False)
def root():
    index = FRONTEND_DIST / "index.html"
    if index.exists():
        return _spa_index_response(index)
    return {
        "name": f"{APP_NAME} API",
        "version": __version__,
        "docs": "/docs",
        "health": "/api/health",
        "frontend": "not-built",
    }


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found")
    index = FRONTEND_DIST / "index.html"
    if index.exists():
        return _spa_index_response(index)
    raise HTTPException(status_code=404, detail="Frontend not built.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.environment == "development",
    )
