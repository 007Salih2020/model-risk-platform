"""Service layer for AI System CRUD operations."""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from src.db.models import AISystem, AISystemDetails, AuditEvent, BusinessKPI
from src.schemas.system import AISystemCreate, AISystemUpdate, BusinessKPICreate
from src.utils.time import utcnow
import uuid


def _audit(db: Session, entity_id: str, action: str, actor: str, details: dict = {}):
    db.add(AuditEvent(
        id=str(uuid.uuid4()),
        entity_type="AISystem",
        entity_id=entity_id,
        action=action,
        actor=actor,
        details_json=details,
        created_at=utcnow(),
    ))


def create_system(db: Session, data: AISystemCreate, actor: str = "api") -> AISystem:
    system = AISystem(
        id=str(uuid.uuid4()),
        name=data.name,
        system_type=data.system_type,
        version=data.version,
        description=data.description,
        business_owner=data.business_owner,
        technical_owner=data.technical_owner,
        purpose=data.purpose,
        business_unit=data.business_unit,
        model_provider=data.model_provider,
        model_name=data.model_name,
        deployment_pattern=data.deployment_pattern,
        revalidation_due_date=data.revalidation_due_date,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    db.add(system)

    if data.details:
        det = data.details
        db.add(AISystemDetails(
            ai_system_id=system.id,
            system_prompt=det.system_prompt,
            retrieval_sources=det.retrieval_sources,
            training_data_summary=det.training_data_summary,
            inference_data_summary=det.inference_data_summary,
            human_oversight_method=det.human_oversight_method,
            fallback_procedure=det.fallback_procedure,
            fairness_notes=det.fairness_notes,
            privacy_notes=det.privacy_notes,
            security_notes=det.security_notes,
            monitoring_notes=det.monitoring_notes,
            geographic_scope=det.geographic_scope,
        ))

    _audit(db, system.id, "create", actor, {"name": system.name})
    db.commit()
    db.refresh(system)
    return system


def get_system(db: Session, system_id: str) -> Optional[AISystem]:
    return db.query(AISystem).filter(AISystem.id == system_id).first()


def list_systems(db: Session, skip: int = 0, limit: int = 100) -> tuple[list[AISystem], int]:
    q = db.query(AISystem)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return items, total


def update_system(db: Session, system_id: str, data: AISystemUpdate, actor: str = "api") -> Optional[AISystem]:
    system = get_system(db, system_id)
    if not system:
        return None
    for field, value in data.model_dump(exclude_none=True, exclude={"details"}).items():
        setattr(system, field, value)
    system.updated_at = utcnow()

    if data.details:
        det = data.details
        if system.details:
            for field, value in det.model_dump(exclude_none=True).items():
                setattr(system.details, field, value)
        else:
            db.add(AISystemDetails(ai_system_id=system.id, **det.model_dump(exclude_none=True)))

    _audit(db, system_id, "update", actor)
    db.commit()
    db.refresh(system)
    return system


def delete_system(db: Session, system_id: str, actor: str = "api") -> bool:
    system = get_system(db, system_id)
    if not system:
        return False
    _audit(db, system_id, "delete", actor, {"name": system.name})
    db.delete(system)
    db.commit()
    return True


def add_kpi(db: Session, system_id: str, data: BusinessKPICreate) -> Optional[BusinessKPI]:
    system = get_system(db, system_id)
    if not system:
        return None
    kpi = BusinessKPI(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        kpi_name=data.kpi_name,
        kpi_value=data.kpi_value,
        kpi_unit=data.kpi_unit,
        period=data.period,
        recorded_by=data.recorded_by,
        recorded_at=utcnow(),
    )
    db.add(kpi)
    _audit(db, system_id, "add_kpi", data.recorded_by, {"kpi_name": data.kpi_name})
    db.commit()
    db.refresh(kpi)
    return kpi


def list_kpis(db: Session, system_id: str) -> list[BusinessKPI]:
    return (
        db.query(BusinessKPI)
        .filter(BusinessKPI.ai_system_id == system_id)
        .order_by(BusinessKPI.recorded_at.desc())
        .all()
    )
