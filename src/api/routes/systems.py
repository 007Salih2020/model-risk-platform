"""API routes for AI System CRUD."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.system import (
    AISystemCreate, AISystemUpdate, AISystemResponse, AISystemList,
    BusinessKPICreate, BusinessKPIResponse,
)
from src.services import system_service

router = APIRouter(prefix="/systems", tags=["systems"])


@router.post("", response_model=AISystemResponse, status_code=201)
def create_system(data: AISystemCreate, db: Session = Depends(get_db)):
    return system_service.create_system(db, data)


@router.get("", response_model=AISystemList)
def list_systems(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    items, total = system_service.list_systems(db, skip, limit)
    return {"items": items, "total": total}


@router.get("/{system_id}", response_model=AISystemResponse)
def get_system(system_id: str, db: Session = Depends(get_db)):
    system = system_service.get_system(db, system_id)
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    return system


@router.put("/{system_id}", response_model=AISystemResponse)
def update_system(system_id: str, data: AISystemUpdate, db: Session = Depends(get_db)):
    system = system_service.update_system(db, system_id, data)
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    return system


@router.delete("/{system_id}", status_code=204)
def delete_system(system_id: str, db: Session = Depends(get_db)):
    if not system_service.delete_system(db, system_id):
        raise HTTPException(status_code=404, detail="System not found")


@router.post("/{system_id}/kpis", response_model=BusinessKPIResponse, status_code=201)
def add_kpi(system_id: str, data: BusinessKPICreate, db: Session = Depends(get_db)):
    kpi = system_service.add_kpi(db, system_id, data)
    if not kpi:
        raise HTTPException(status_code=404, detail="System not found")
    return kpi


@router.get("/{system_id}/kpis", response_model=list[BusinessKPIResponse])
def list_kpis(system_id: str, db: Session = Depends(get_db)):
    return system_service.list_kpis(db, system_id)
