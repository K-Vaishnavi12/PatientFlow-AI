"""Seed reference tables from the ML-side constants."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml" / "src"))

from generate_data import APPT_TYPES, DOCTORS  # noqa: E402

from .db import Base, engine, ensure_database_exists  # noqa: E402
from .models import AppointmentType, Doctor  # noqa: E402


def init_db() -> None:
    """Create database + tables if they don't exist, then seed reference data."""
    ensure_database_exists()
    Base.metadata.create_all(bind=engine)
    from .db import SessionLocal

    with SessionLocal() as db:
        seed_reference(db)


def seed_reference(db: Session) -> None:
    changed = False
    for did, meta in DOCTORS.items():
        if not db.get(Doctor, did):
            db.add(
                Doctor(
                    id=did,
                    specialty=meta["specialty"],
                    mean_service_min=float(meta["mean_service_min"]),
                )
            )
            changed = True
    for tid, meta in APPT_TYPES.items():
        if not db.get(AppointmentType, tid):
            db.add(
                AppointmentType(
                    id=tid,
                    no_show_base=float(meta["no_show_base"]),
                )
            )
            changed = True
    if changed:
        db.commit()
