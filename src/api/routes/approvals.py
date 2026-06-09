"""API routes for approval workflow."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.approval import ApprovalRequest, ApprovalRecordResponse, ApprovalRecordList
from src.services import approval_service

router = APIRouter(prefix="/systems", tags=["approvals"])


@router.post("/{system_id}/approve", response_model=ApprovalRecordResponse, status_code=201)
def approve_system(system_id: str, request: ApprovalRequest, db: Session = Depends(get_db)):
    try:
        record = approval_service.submit_approval(db, system_id, request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return record


@router.get("/{system_id}/approvals", response_model=ApprovalRecordList)
def list_approvals(system_id: str, db: Session = Depends(get_db)):
    items = approval_service.list_approvals(db, system_id)
    return {"items": items, "total": len(items)}
