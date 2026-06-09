"""API routes for bias and explainability validation."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.validation import ValidationRunResponse, ValidationRunList
from src.services import validation_service

router = APIRouter(prefix="/systems", tags=["validation"])


@router.post("/{system_id}/validate/bias", response_model=ValidationRunResponse)
async def run_bias(
    system_id: str,
    file: UploadFile = File(...),
    protected_attributes: str = Form(""),
    executed_by: str = Form("validator"),
    db: Session = Depends(get_db),
):
    content = await file.read()
    attrs = [a.strip() for a in protected_attributes.split(",") if a.strip()]
    try:
        run = validation_service.run_bias_check(db, system_id, content, attrs, executed_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return run


@router.post("/{system_id}/validate/explainability", response_model=ValidationRunResponse)
async def run_explainability(
    system_id: str,
    file: UploadFile = File(...),
    target_column: str = Form("target"),
    executed_by: str = Form("validator"),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        run = validation_service.run_explainability_check(db, system_id, content, target_column, executed_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return run


@router.get("/{system_id}/validations", response_model=ValidationRunList)
def list_validations(system_id: str, db: Session = Depends(get_db)):
    items = validation_service.list_validations(db, system_id)
    return {"items": items, "total": len(items)}
