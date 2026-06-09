"""API routes for reporting and incidents."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.reporting import GovernanceReport, IncidentLogResponse, IncidentCreate
from src.services import reporting_service
from src.db.models import IncidentLog, IncidentSeverity
from src.utils.time import utcnow

router = APIRouter(prefix="/systems", tags=["reporting"])


@router.get("/{system_id}/report", response_model=GovernanceReport)
def get_report(
    system_id: str,
    report_type: str = Query("governance_summary"),
    db: Session = Depends(get_db),
):
    try:
        report = reporting_service.generate_report(db, system_id, report_type)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return report


@router.post("/{system_id}/incidents", response_model=IncidentLogResponse, status_code=201)
def log_incident(system_id: str, data: IncidentCreate, db: Session = Depends(get_db)):
    try:
        severity = IncidentSeverity(data.severity)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid severity: {data.severity}")

    incident = IncidentLog(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        incident_type=data.incident_type,
        severity=severity,
        description=data.description,
        remediation=data.remediation,
        opened_at=utcnow(),
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/{system_id}/incidents", response_model=list[IncidentLogResponse])
def list_incidents(system_id: str, db: Session = Depends(get_db)):
    return db.query(IncidentLog).filter(IncidentLog.ai_system_id == system_id).all()
