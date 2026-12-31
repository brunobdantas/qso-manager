"""Correct one QSO in every logbook, with preview and undo."""
from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..services.qso_edit_service import QsoEditService
from .product import ConfirmRequest, _run

router = APIRouter(prefix="/api/product/edit", tags=["product"])


class EditPreviewRequest(BaseModel):
    logical_id: str
    changes: Dict[str, str] = Field(min_length=1, max_length=20)


class EditApplyRequest(EditPreviewRequest):
    targets: List[str] = Field(min_length=1, max_length=10)
    token: str
    confirm: bool = False


@router.get("/form/{logical_id}")
def edit_form(logical_id: str):
    return _run(lambda: QsoEditService().form(logical_id))


@router.post("/preview")
def edit_preview(request: EditPreviewRequest):
    """What would change in each logbook. Reads local snapshots only."""
    return _run(lambda: QsoEditService().preview(request.logical_id, request.changes))


@router.post("/apply")
def edit_apply(request: EditApplyRequest):
    return _run(lambda: QsoEditService().apply(
        request.logical_id, request.changes, request.targets, request.token, confirm=request.confirm,
    ))


@router.get("/job")
def edit_job():
    return _run(lambda: {"job": QsoEditService.current()})


@router.get("/history")
def edit_history():
    return _run(lambda: {"batches": QsoEditService().history()})


@router.post("/history/{batch}/undo")
def edit_undo(batch: str, request: ConfirmRequest):
    return _run(lambda: QsoEditService().undo(batch, confirm=request.confirm))
