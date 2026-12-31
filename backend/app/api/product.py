"""Unified product API for the Windows production application."""
from __future__ import annotations

from datetime import datetime, UTC
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from ..adapters.cloud_logs import CloudProviderError
from ..services.alignment_service import AlignmentService
from ..services.eqsl_auto_service import EqslAutoRoutine
from ..services.award_master_service import AwardMasterError, AwardMasterService
from ..services.award_master_session import AwardMasterSession
from ..services.parallel_sync_service import parallel_sync
from ..services.qso_manager_activity import QSOManagerActivityStore
from ..services.product_service import ProductService

router = APIRouter(prefix="/api/product", tags=["product"])


class ConnectionRequest(BaseModel):
    values: Dict[str, Any] = Field(default_factory=dict)


class ADIFRequest(BaseModel):
    content: str
    filename: str = "source.adi"


class HRDLogPushRequest(BaseModel):
    confirm: bool = False
    limit: int = Field(default=500, ge=1, le=5000)


class ConfirmRequest(BaseModel):
    confirm: bool = False


class EqslQrzApplyRequest(BaseModel):
    confirm: bool = False
    limit: int = Field(default=500, ge=1, le=500)
    # Only these reviewed pairs. Left out, the automatic list is applied.
    pair_ids: Optional[List[str]] = Field(default=None, min_length=1, max_length=500)


class EqslQrzIgnoreRequest(BaseModel):
    pair_ids: List[str] = Field(min_length=1, max_length=1000)
    ignored: bool = True


class EqslAutoRequest(BaseModel):
    enabled: bool
    interval_hours: int = Field(default=24, ge=6, le=168)


class SourceScopeRequest(BaseModel):
    scope: str


def _run(fn):
    try:
        return fn()
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (CloudProviderError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/bootstrap")
def bootstrap():
    return _run(lambda: ProductService().bootstrap())


@router.get("/status")
def status():
    return _run(lambda: ProductService().status())


@router.get("/routine")
def routine():
    """Pending work of the daily routine. Reads local snapshots only."""
    return _run(lambda: ProductService().routine())


@router.get("/diagnostics")
def diagnostics():
    return _run(lambda: ProductService().diagnostics())


@router.get("/dashboard")
def dashboard():
    return _run(lambda: ProductService().dashboard())


@router.get("/issues")
def issues(
    limit: int = Query(default=250, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    kind: str = "",
    q: str = "",
    cause: str = "",
):
    return _run(lambda: ProductService().issues(limit=limit, offset=offset, kind=kind, q=q, cause=cause))


class KeepIssuesRequest(BaseModel):
    cause: str = Field(default="", max_length=40)
    logical_ids: List[str] = Field(default_factory=list, max_length=10000)
    expected: int = Field(ge=1)


@router.post("/issues/keep")
def keep_issues(request: KeepIssuesRequest):
    """Local decision: no logbook is changed."""
    return _run(lambda: ProductService().keep_issues(request.cause, request.logical_ids, request.expected))


@router.get("/issues/kept")
def kept_issues():
    return _run(lambda: {"batches": ProductService()._review_decisions().batches()})


@router.post("/issues/kept/{batch}/undo")
def undo_kept_issues(batch: str):
    return _run(lambda: ProductService().undo_kept_issues(batch))


class CheckAcceptRequest(BaseModel):
    logical_ids: List[str] = Field(min_length=1, max_length=5000)


@router.get("/checks")
def checks(days: int = Query(default=30, ge=0, le=90)):
    """New QSOs whose place does not fit the callsign. Reads local snapshots only."""
    return _run(lambda: ProductService()._checks().report(days))


@router.post("/checks/accept")
def accept_checks(request: CheckAcceptRequest):
    """Local decision: no logbook is changed."""
    return _run(lambda: ProductService()._checks().accept(request.logical_ids))


@router.post("/checks/accepted/{batch}/undo")
def undo_accepted_checks(batch: str):
    return _run(lambda: ProductService()._checks().undo(batch))


class AlignRequest(BaseModel):
    confirm: bool = False
    item_ids: List[str] = Field(min_length=1, max_length=40000)


@router.get("/align/plan")
def align_plan():
    """QSOs where WRL can receive the QRZ value. Reads local snapshots only."""
    return _run(lambda: AlignmentService().plan())


@router.post("/align/apply")
def align_apply(request: AlignRequest):
    return _run(lambda: AlignmentService().start(request.item_ids, confirm=request.confirm))


@router.get("/align/job")
def align_job():
    return _run(lambda: {"job": AlignmentService.current()})


@router.post("/align/stop")
def align_stop():
    return _run(lambda: {"job": AlignmentService.stop()})


@router.get("/align/history")
def align_history():
    return _run(lambda: {"batches": AlignmentService().history()})


@router.post("/align/history/{batch}/undo")
def align_undo(batch: str, request: ConfirmRequest):
    return _run(lambda: AlignmentService().start_undo(batch, confirm=request.confirm))


@router.get("/qsl")
def qsl(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: str = "",
    q: str = "",
):
    return _run(lambda: ProductService().qsl_page(limit=limit, offset=offset, service=service, q=q))


@router.get("/export/reference")
def export_reference():
    result = _run(lambda: ProductService().export_reference_adif())
    QSOManagerActivityStore().append(
        "BACKUP",
        f"Backup fiel do QRZ com {result['records']} QSO(s)",
        {"provider": "QRZ", "records": result["records"], "filename": result["filename"]},
    )
    return Response(
        content=result["content"],
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{result["filename"]}"',
            "X-QSO-Records": str(result["records"]),
            "X-QSO-Source": result["provider"],
        },
    )


@router.get("/qsl/eqsl-qrz/plan")
def eqsl_qrz_plan(refresh: bool = Query(default=False)):
    return _run(lambda: ProductService().eqsl_qrz_plan(refresh=refresh))


@router.post("/qsl/eqsl-qrz/apply")
def eqsl_qrz_apply(request: EqslQrzApplyRequest):
    return _run(lambda: ProductService().eqsl_qrz_apply(
        confirm=request.confirm,
        limit=request.limit,
        pair_ids=request.pair_ids,
    ))


@router.post("/qsl/eqsl-qrz/ignore")
def eqsl_qrz_ignore(request: EqslQrzIgnoreRequest):
    return _run(lambda: ProductService().eqsl_qrz_ignore(request.pair_ids, request.ignored))


@router.get("/qsl/eqsl-qrz/auto")
def eqsl_qrz_auto():
    return _run(EqslAutoRoutine.settings)


@router.post("/qsl/eqsl-qrz/auto")
def configure_eqsl_qrz_auto(request: EqslAutoRequest):
    return _run(lambda: EqslAutoRoutine.configure(request.enabled, request.interval_hours))


@router.get("/log")
def log(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=10, le=500),
    q: str = "",
    call: str = "",
    band: str = "",
    mode: str = "",
    country: str = "",
    provider: str = "",
    missing_in: str = "",
    qrz: str = "",
    duplicate: str = "",
    differences: str = "",
    confirmed: str = "",
    date_from: str = "",
    date_to: str = "",
    sort: str = "date",
    direction: str = "desc",
):
    return _run(lambda: ProductService().log(
        page=page,
        page_size=page_size,
        q=q,
        call=call,
        band=band,
        mode=mode,
        country=country,
        provider=provider,
        missing_in=missing_in,
        qrz=qrz,
        duplicate=duplicate,
        differences=differences,
        confirmed=confirmed,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        direction=direction,
    ))


@router.get("/log/{logical_id}")
def log_detail(logical_id: str):
    return _run(lambda: ProductService().qso_detail(logical_id))


@router.put("/connections/{provider}")
def configure(provider: str, request: ConnectionRequest):
    return _run(lambda: ProductService().configure(provider, request.values))


@router.delete("/connections/{provider}")
def disconnect(provider: str):
    return _run(lambda: ProductService().disconnect(provider))


@router.post("/connections/{provider}/test")
def test(provider: str):
    return _run(lambda: ProductService().test(provider))


@router.post("/sync/{provider}")
def sync(provider: str):
    return _run(lambda: ProductService().sync(provider))


@router.post("/sync-all")
def sync_all():
    # Backward-compatible blocking endpoint. New desktop clients use the
    # observable background job endpoints below.
    return _run(lambda: ProductService().sync_all())


@router.post("/sync/{provider}/start")
def sync_one_start(provider: str):
    return _run(lambda: parallel_sync.start([provider]))


@router.post("/sync-all/start")
def sync_all_start():
    return _run(parallel_sync.start)


@router.get("/sync-all/active")
def sync_all_active():
    active = parallel_sync.active()
    return {"active": active is not None, "job": active}


@router.get("/sync-all/{job_id}")
def sync_all_status(job_id: str):
    return _run(lambda: parallel_sync.get(job_id))


@router.put("/sources/{provider}/adif")
def import_adif(provider: str, request: ADIFRequest):
    return _run(lambda: ProductService().import_local_adif(provider, request.content, request.filename))


@router.put("/sources/{provider}/scope")
def set_source_scope(provider: str, request: SourceScopeRequest):
    return _run(lambda: ProductService().set_source_scope(provider, request.scope))


@router.delete("/sources/{provider}/snapshot")
def clear_snapshot(provider: str):
    return _run(lambda: ProductService().clear_snapshot(provider))


@router.get("/hrdlog/plan")
def hrdlog_plan(limit: int = Query(default=500, ge=1, le=5000)):
    return _run(lambda: ProductService().hrdlog_plan(limit=limit))


@router.post("/hrdlog/push")
def hrdlog_push(request: HRDLogPushRequest):
    return _run(lambda: ProductService().push_hrdlog_missing(confirm=request.confirm, limit=request.limit))


MAX_AWARD_ADIF_BYTES = 80 * 1024 * 1024


async def _read_award_adif(upload: UploadFile, label: str) -> str:
    data = await upload.read(MAX_AWARD_ADIF_BYTES + 1)
    if not data:
        raise HTTPException(status_code=409, detail=f"O arquivo {label} está vazio")
    if len(data) > MAX_AWARD_ADIF_BYTES:
        raise HTTPException(status_code=413, detail=f"O arquivo {label} excede 80 MB")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return data.decode("latin-1")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=409, detail=f"Não foi possível decodificar o arquivo {label}") from exc


@router.post("/award-master/preview")
async def award_master_preview(
    qrz: UploadFile = File(...),
    lotw: UploadFile = File(...),
):
    try:
        qrz_text = await _read_award_adif(qrz, "QRZ")
        lotw_text = await _read_award_adif(lotw, "LoTW")
        result = AwardMasterService().build(qrz_text, lotw_text)
        return {
            **result["report"],
            "filenames": {
                "QRZ": (qrz.filename or "qrz.adi")[:255],
                "LOTW": (lotw.filename or "lotw.adi")[:255],
            },
        }
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/award-master/export")
async def award_master_export(
    qrz: UploadFile = File(...),
    lotw: UploadFile = File(...),
):
    try:
        qrz_text = await _read_award_adif(qrz, "QRZ")
        lotw_text = await _read_award_adif(lotw, "LoTW")
        result = AwardMasterService().certified_export(qrz_text, lotw_text)
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        filename = f"PU2BRU-UltimateAAC-MASTER-{stamp}.adi"
        return Response(
            content=result["content"],
            media_type="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-QSO-Manager-Master-SHA256": result["report"]["master_sha256"],
                "X-QSO-Manager-Certification": result["report"]["certification"],
            },
        )
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/award-master/audit")
async def award_master_audit(
    qrz: UploadFile = File(...),
    lotw: UploadFile = File(...),
):
    try:
        qrz_text = await _read_award_adif(qrz, "QRZ")
        lotw_text = await _read_award_adif(lotw, "LoTW")
        service = AwardMasterService()
        result = service.build(qrz_text, lotw_text)
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        return Response(
            content=service.audit_csv(result),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="PU2BRU-Award-Master-audit-{stamp}.csv"'},
        )
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/award-master/snapshot/preview")
def award_master_snapshot_preview():
    try:
        return AwardMasterSession().preview()
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/award-master/snapshot/items")
def award_master_snapshot_items(
    kind: str = Query(default="excluded", pattern="^(excluded|conflicts)$"),
    q: str = Query(default="", max_length=40),
    band: str = Query(default="", max_length=12),
    mode: str = Query(default="", max_length=20),
    reason: str = Query(default="", max_length=20),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    try:
        return AwardMasterSession().items(kind, q, band, mode, reason, limit, offset)
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/award-master/snapshot/export")
def award_master_snapshot_export():
    try:
        result = AwardMasterSession().certified_export()
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        filename = f"PU2BRU-UltimateAAC-MASTER-{stamp}.adi"
        return Response(
            content=result["content"],
            media_type="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-QSO-Manager-Master-SHA256": result["report"]["master_sha256"],
                "X-QSO-Manager-Certification": result["report"]["certification"],
                "X-QSO-Manager-Source-Mode": "snapshots",
            },
        )
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/award-master/snapshot/audit")
def award_master_snapshot_audit():
    try:
        content = AwardMasterSession().audit_csv()
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="PU2BRU-Award-Master-audit-{stamp}.csv"'},
        )
    except AwardMasterError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
