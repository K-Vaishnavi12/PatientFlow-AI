"""Reference-data endpoints: doctors + appointment types."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AppointmentType, Doctor
from ..schemas import AppointmentTypeOut, DoctorOut

router = APIRouter(tags=["reference"])


@router.get("/doctors", response_model=list[DoctorOut])
def list_doctors(db: Session = Depends(get_db)) -> list[Doctor]:
    return db.query(Doctor).order_by(Doctor.id).all()


@router.get("/appointment-types", response_model=list[AppointmentTypeOut])
def list_appt_types(db: Session = Depends(get_db)) -> list[AppointmentType]:
    return db.query(AppointmentType).order_by(AppointmentType.id).all()
