"""
SQLAlchemy ORM models for PatientFlow AI.

Schema:
    doctors              - clinicians (seeded from ml/src/generate_data.py DOCTORS)
    appointment_types    - service catalog (seeded from APPT_TYPES)
    patients             - persisted patient records (name + demographics + priors)
    appointments         - scheduled visits, FK to patient / doctor / type
    predictions          - one row per /predict call (or per appointment save)
    recommendation_runs  - one row per /recommend request
    recommended_slots    - child rows of recommendation_runs
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    specialty: Mapped[str] = mapped_column(String(64), nullable=False)
    mean_service_min: Mapped[float] = mapped_column(Float, nullable=False)

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="doctor")


class AppointmentType(Base):
    __tablename__ = "appointment_types"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    no_show_base: Mapped[float] = mapped_column(Float, nullable=False)

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="appt_type")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(1), nullable=False)
    has_insurance: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    prior_visits: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prior_no_shows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sms_reminder: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    appointments: Mapped[list["Appointment"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[str] = mapped_column(
        ForeignKey("doctors.id"), nullable=False, index=True
    )
    appointment_type_id: Mapped[str] = mapped_column(
        ForeignKey("appointment_types.id"), nullable=False
    )
    appointment_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="scheduled", nullable=False
    )  # scheduled | completed | cancelled | no_show
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    patient: Mapped[Patient] = relationship(back_populates="appointments")
    doctor: Mapped[Doctor] = relationship(back_populates="appointments")
    appt_type: Mapped[AppointmentType] = relationship(back_populates="appointments")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="appointment", cascade="all, delete-orphan"
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id", ondelete="CASCADE"), nullable=True, index=True
    )
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Snapshot of the raw request so we can reproduce
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    cancellation_prob: Mapped[float] = mapped_column(Float, nullable=False)
    cancellation_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    cancellation_flag: Mapped[bool] = mapped_column(Boolean, nullable=False)
    wait_p10: Mapped[float] = mapped_column(Float, nullable=False)
    wait_p50: Mapped[float] = mapped_column(Float, nullable=False)
    wait_p90: Mapped[float] = mapped_column(Float, nullable=False)
    interpretation: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    appointment: Mapped[Appointment | None] = relationship(back_populates="predictions")


class RecommendationRun(Base):
    __tablename__ = "recommendation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    step_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    top_k: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    slots: Mapped[list["RecommendedSlot"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class RecommendedSlot(Base):
    __tablename__ = "recommended_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("recommendation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    doctor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    appointment_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancellation_prob: Mapped[float] = mapped_column(Float, nullable=False)
    wait_p10: Mapped[float] = mapped_column(Float, nullable=False)
    wait_p50: Mapped[float] = mapped_column(Float, nullable=False)
    wait_p90: Mapped[float] = mapped_column(Float, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    rationale: Mapped[str] = mapped_column(String(255), nullable=False)

    run: Mapped[RecommendationRun] = relationship(back_populates="slots")
