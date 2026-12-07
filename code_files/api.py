
import os
import hmac
import hashlib
import secrets
import base64
import json
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from database import SessionLocal
from models import (
    Patient, Admin, PredictionRecord,
    AdminLoginLog, ActivityLog
)

app = FastAPI(
    title="CKD Patient Management API",
    description="Patient registration, CKD prediction, admin verification and PDF reports",
    version="2.0.0"
)

# =========================================================
# CONFIGURATION
# =========================================================

SECRET_KEY = os.getenv("CKD_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "Set the CKD_SECRET_KEY environment variable before starting the API."
    )

BOOTSTRAP_KEY = os.getenv("CKD_BOOTSTRAP_KEY")
TOKEN_EXPIRE_HOURS = 8

MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "ckd_median_mode_svm_pipeline.joblib"
)

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

model = joblib.load(MODEL_PATH)
security = HTTPBearer(auto_error=False)


# =========================================================
# REQUEST SCHEMAS
# =========================================================

class LoginRequest(BaseModel):
    email: str
    password: str


class BootstrapAdminRequest(BaseModel):
    admin_name: str = Field(..., min_length=2, max_length=100)
    email: str
    phone_number: Optional[str] = None
    password: str = Field(..., min_length=8)


class AdminCreateRequest(BaseModel):
    admin_name: str = Field(..., min_length=2, max_length=100)
    email: str
    phone_number: Optional[str] = None
    password: str = Field(..., min_length=8)
    role: str = "admin"
    date_of_joining: Optional[date] = None


class AdminStatusUpdate(BaseModel):
    is_active: bool


class VerificationRequest(BaseModel):
    actual_result: str


class PatientCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=0, le=120)
    address: str
    phone_number: str
    guardian_name: str
    guardian_number: str


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(None, ge=0, le=120)
    address: Optional[str] = None
    phone_number: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_number: Optional[str] = None


class PredictionInput(BaseModel):
    age: int
    bp: float
    sg: float
    al: int
    su: int
    bgr: float
    bu: float
    sc: float
    sod: float
    pot: float
    hemo: float
    pcv: float
    wbcc: float
    rbcc: float
    rbc: str
    pc: str
    pcc: str
    ba: str
    htn: str
    dm: str
    cad: str
    appet: str
    pe: str
    ane: str


class PredictionCreate(PredictionInput):
    patient_id: int


# =========================================================
# DATABASE SESSION
# =========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()
    return f"pbkdf2_sha256${salt}${password_hash}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, salt, expected_hash = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            600000
        ).hex()

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, AttributeError):
        return False


# =========================================================
# TOKEN CREATION AND VERIFICATION
# =========================================================

def encode_token(data: dict) -> str:
    payload = json.dumps(data, separators=(",", ":")).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(payload).decode().rstrip("=")

    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256
    ).digest()

    encoded_signature = (
        base64.urlsafe_b64encode(signature).decode().rstrip("=")
    )

    return f"{encoded_payload}.{encoded_signature}"


def decode_token(token: str) -> dict:
    try:
        encoded_payload, encoded_signature = token.split(".")

        expected_signature = hmac.new(
            SECRET_KEY.encode("utf-8"),
            encoded_payload.encode("utf-8"),
            hashlib.sha256
        ).digest()

        supplied_signature = base64.urlsafe_b64decode(
            encoded_signature + "=" * (-len(encoded_signature) % 4)
        )

        if not hmac.compare_digest(expected_signature, supplied_signature):
            raise ValueError("Invalid token signature")

        payload = base64.urlsafe_b64decode(
            encoded_payload + "=" * (-len(encoded_payload) % 4)
        )

        data = json.loads(payload)

        if not isinstance(data, dict):
            raise ValueError("Invalid token payload")

        admin_id = data.get("admin_id")
        expiry = data.get("exp")

        if not isinstance(admin_id, int) or not isinstance(expiry, (int, float)):
            raise ValueError("Invalid token fields")

        if expiry <= int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("Token expired")

        return data

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login session."
        )


def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in to continue."
        )

    token_data = decode_token(credentials.credentials)

    admin = db.query(Admin).filter(
        Admin.admin_id == token_data["admin_id"],
        Admin.is_active == True
    ).first()

    if not admin:
        raise HTTPException(
            status_code=401,
            detail="Admin account is inactive or does not exist."
        )

    return admin


def require_super_admin(
    admin: Admin = Depends(get_current_admin)
):
    if admin.role != "super_admin":
        raise HTTPException(
            status_code=403,
            detail="Super Admin permission is required."
        )
    return admin


# =========================================================
# SEQUENTIAL ID GENERATION
# =========================================================

def get_next_id(db: Session, counter_name: str) -> int:
    """
    Allocate the next ID while holding a row lock.
    The counter update and the corresponding INSERT must be committed
    in the same transaction so a rollback does not consume an ID.
    """
    result = db.execute(
        text("""
            SELECT last_id
            FROM id_counters
            WHERE counter_name = :counter_name
            FOR UPDATE
        """),
        {"counter_name": counter_name}
    )

    last_id = result.scalar_one_or_none()

    if last_id is None:
        raise HTTPException(
            status_code=500,
            detail=f"ID counter '{counter_name}' is missing."
        )

    next_id = int(last_id) + 1

    db.execute(
        text("""
            UPDATE id_counters
            SET last_id = :next_id
            WHERE counter_name = :counter_name
        """),
        {
            "next_id": next_id,
            "counter_name": counter_name
        }
    )

    return next_id


# =========================================================
# ACTIVITY LOGGING
# =========================================================

def log_activity(
    db: Session,
    admin_id: int,
    action_type: str,
    target_record_id: Optional[int] = None,
    details: Optional[str] = None
):
    activity = ActivityLog(
        activity_id=get_next_id(db, "activity_logs"),
        admin_id=admin_id,
        action_type=action_type,
        target_record_id=target_record_id,
        details=details
    )
    db.add(activity)
    db.commit()


# =========================================================
# FIRST ADMIN SETUP
# =========================================================

@app.post("/auth/bootstrap")
def bootstrap_first_admin(
    data: BootstrapAdminRequest,
    x_bootstrap_key: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    if not BOOTSTRAP_KEY:
        raise HTTPException(
            status_code=403,
            detail="Admin bootstrap is disabled."
        )

    if not x_bootstrap_key or not hmac.compare_digest(
        x_bootstrap_key, BOOTSTRAP_KEY
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid bootstrap key."
        )

    if db.query(Admin).count() > 0:
        raise HTTPException(
            status_code=403,
            detail="An admin account already exists."
        )

    existing = db.query(Admin).filter(
        Admin.email == data.email
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="This email is already registered."
        )

    admin = Admin(
        admin_name=data.admin_name,
        email=data.email,
        phone_number=data.phone_number,
        password_hash=hash_password(data.password),
        role="super_admin",
        date_of_joining=date.today(),
        is_active=True
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {
        "message": "First Super Admin created successfully.",
        "admin_id": admin.admin_id,
        "email": admin.email,
        "role": admin.role
    }


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.post("/auth/login")
def admin_login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    admin = db.query(Admin).filter(
        Admin.email == login_data.email
    ).first()

    if (
        not admin
        or not verify_password(login_data.password, admin.password_hash)
        or not admin.is_active
    ):
        db.add(AdminLoginLog(
            log_id=get_next_id(db, "admin_login_logs"),
            admin_id=admin.admin_id if admin else None,
            login_status="failed"
        ))
        db.commit()

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    db.add(AdminLoginLog(
        log_id=get_next_id(db, "admin_login_logs"),
        admin_id=admin.admin_id,
        login_status="success"
    ))
    db.commit()

    expiry = datetime.now(timezone.utc) + timedelta(
        hours=TOKEN_EXPIRE_HOURS
    )

    token = encode_token({
        "admin_id": admin.admin_id,
        "exp": int(expiry.timestamp())
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expiry.isoformat(),
        "admin": {
            "admin_id": admin.admin_id,
            "admin_name": admin.admin_name,
            "email": admin.email,
            "role": admin.role
        }
    }


@app.get("/auth/me")
def get_logged_in_admin(
    admin: Admin = Depends(get_current_admin)
):
    return {
        "admin_id": admin.admin_id,
        "admin_name": admin.admin_name,
        "email": admin.email,
        "role": admin.role
    }


# =========================================================
# ADMIN MANAGEMENT
# =========================================================

@app.post("/admins/", status_code=201)
def create_admin(
    data: AdminCreateRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(require_super_admin)
):
    if data.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=400,
            detail="Role must be admin or super_admin."
        )

    existing = db.query(Admin).filter(
        Admin.email == data.email
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="An admin with this email already exists."
        )

    admin = Admin(
        admin_name=data.admin_name,
        email=data.email,
        phone_number=data.phone_number,
        password_hash=hash_password(data.password),
        role=data.role,
        date_of_joining=data.date_of_joining or date.today(),
        is_active=True
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    log_activity(
        db,
        current_admin.admin_id,
        "CREATE_ADMIN",
        admin.admin_id,
        f"Created admin account for {admin.email}"
    )

    return {
        "message": "Admin created successfully.",
        "admin_id": admin.admin_id,
        "email": admin.email,
        "role": admin.role
    }


@app.get("/admins/")
def get_admins(
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_super_admin)
):
    records = db.query(Admin).order_by(Admin.admin_id).all()

    return [
        {
            "admin_id": item.admin_id,
            "admin_name": item.admin_name,
            "email": item.email,
            "phone_number": item.phone_number,
            "role": item.role,
            "date_of_joining": item.date_of_joining,
            "is_active": item.is_active
        }
        for item in records
    ]


@app.put("/admins/{admin_id}/status")
def update_admin_status(
    admin_id: int,
    data: AdminStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(require_super_admin)
):
    target_admin = db.query(Admin).filter(
        Admin.admin_id == admin_id
    ).first()

    if not target_admin:
        raise HTTPException(
            status_code=404,
            detail="Admin account not found."
        )

    if target_admin.admin_id == current_admin.admin_id and not data.is_active:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account."
        )

    if target_admin.role == "super_admin" and not data.is_active:
        active_super_admins = db.query(Admin).filter(
            Admin.role == "super_admin",
            Admin.is_active == True
        ).count()

        if active_super_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="The last active Super Admin cannot be deactivated."
            )

    target_admin.is_active = data.is_active
    db.commit()
    db.refresh(target_admin)

    log_activity(
        db,
        current_admin.admin_id,
        "ACTIVATE_ADMIN" if data.is_active else "DEACTIVATE_ADMIN",
        target_admin.admin_id,
        f"{'Activated' if data.is_active else 'Deactivated'} admin account: {target_admin.email}"
    )

    return {
        "message": (
            "Admin account activated successfully."
            if data.is_active
            else "Admin account deactivated successfully."
        ),
        "admin_id": target_admin.admin_id,
        "email": target_admin.email,
        "is_active": target_admin.is_active
    }


# =========================================================
# PATIENT REGISTRATION
# =========================================================

@app.post("/patients/", status_code=201)
def create_patient(
    patient_data: PatientCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = Patient(
        patient_id=get_next_id(db, "patients"),
        **patient_data.model_dump()
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    log_activity(
        db,
        admin.admin_id,
        "REGISTER_PATIENT",
        patient.patient_id,
        f"Registered patient {patient.name}"
    )

    return {
        "message": "Patient registered successfully",
        "patient_id": patient.patient_id,
        "name": patient.name,
        "age": patient.age,
        "address": patient.address,
        "phone_number": patient.phone_number,
        "guardian_name": patient.guardian_name,
        "guardian_number": patient.guardian_number,
        "created_at": patient.created_at.isoformat() if patient.created_at else None
    }


@app.get("/patients/")
def get_all_patients(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patients = db.query(Patient).order_by(
        Patient.patient_id.desc()
    ).all()

    return [
        {
            "patient_id": patient.patient_id,
            "name": patient.name,
            "age": patient.age,
            "address": patient.address,
            "phone_number": patient.phone_number,
            "guardian_name": patient.guardian_name,
            "guardian_number": patient.guardian_number,
            "created_at": patient.created_at.isoformat() if patient.created_at else None
        }
        for patient in patients
    ]


@app.get("/patients/{patient_id}")
def get_patient_by_id(
    patient_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    return {
        "patient_id": patient.patient_id,
        "name": patient.name,
        "age": patient.age,
        "address": patient.address,
        "phone_number": patient.phone_number,
        "guardian_name": patient.guardian_name,
        "guardian_number": patient.guardian_number,
        "created_at": patient.created_at.isoformat() if patient.created_at else None
    }


@app.put("/patients/{patient_id}")
def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    for key, value in patient_data.model_dump(exclude_unset=True).items():
        setattr(patient, key, value)

    db.commit()
    db.refresh(patient)

    log_activity(
        db,
        admin.admin_id,
        "UPDATE_PATIENT",
        patient_id,
        "Updated patient details"
    )

    return {
        "message": "Patient details updated successfully",
        "patient_id": patient.patient_id,
        "name": patient.name,
        "age": patient.age,
        "address": patient.address,
        "phone_number": patient.phone_number,
        "guardian_name": patient.guardian_name,
        "guardian_number": patient.guardian_number,
        "created_at": patient.created_at.isoformat() if patient.created_at else None
    }


@app.delete("/patients/{patient_id}")
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    prediction = db.query(PredictionRecord).filter(
        PredictionRecord.patient_id == patient_id
    ).first()

    if prediction:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete a patient with prediction history."
        )

    db.delete(patient)
    db.commit()

    log_activity(
        db,
        admin.admin_id,
        "DELETE_PATIENT",
        patient_id,
        "Deleted patient record"
    )

    return {"message": "Patient deleted successfully."}


# =========================================================
# CKD PREDICTION
# =========================================================

@app.post("/predictions/", status_code=201)
def create_prediction(
    prediction_data: PredictionCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == prediction_data.patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    input_data = prediction_data.model_dump(exclude={"patient_id"})
    input_df = pd.DataFrame([input_data])

    result = int(model.predict(input_df)[0])
    probabilities = model.predict_proba(input_df)[0]
    confidence = float(max(probabilities)) * 100

    prediction_label = "CKD" if result == 0 else "Not CKD"

    record = PredictionRecord(
        record_id=get_next_id(db, "prediction_records"),
        patient_id=prediction_data.patient_id,
        **input_data,
        prediction=prediction_label,
        confidence=confidence
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    log_activity(
        db,
        admin.admin_id,
        "CREATE_PREDICTION",
        record.record_id,
        f"Generated prediction: {prediction_label}"
    )

    return {
        "message": "Prediction generated and saved successfully",
        "record_id": record.record_id,
        "patient_id": record.patient_id,
        "prediction": record.prediction,
        "confidence": round(record.confidence, 2),
        "actual_result": record.actual_result,
        "visit_datetime": record.visit_datetime.isoformat() if record.visit_datetime else None,
        "created_at": record.created_at.isoformat() if record.created_at else None
    }


# =========================================================
# PATIENT PREDICTION HISTORY
# =========================================================

@app.get("/patients/{patient_id}/predictions/")
def get_patient_predictions(
    patient_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    records = db.query(PredictionRecord).filter(
        PredictionRecord.patient_id == patient_id
    ).order_by(
        PredictionRecord.visit_datetime.asc(),
        PredictionRecord.record_id.asc()
    ).all()

    return [
        {
            "record_id": record.record_id,
            "patient_id": record.patient_id,
            "prediction": record.prediction,
            "confidence": round(record.confidence, 2) if record.confidence is not None else None,
            "actual_result": record.actual_result,
            "visit_datetime": record.visit_datetime.isoformat() if record.visit_datetime else None,
            "verified_by": record.verified_by,
            "verified_at": record.verified_at.isoformat() if record.verified_at else None,
            "created_at": record.created_at.isoformat() if record.created_at else None
        }
        for record in records
    ]


# =========================================================
# ALL PREDICTION RECORDS
# =========================================================

@app.get("/predictions/")
def get_all_predictions(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    records = db.query(PredictionRecord).order_by(
        PredictionRecord.visit_datetime.desc()
    ).all()

    return [
        {
            "record_id": record.record_id,
            "patient_id": record.patient_id,
            "age": record.age,
            "bp": record.bp,
            "sg": record.sg,
            "al": record.al,
            "su": record.su,
            "bgr": record.bgr,
            "bu": record.bu,
            "sc": record.sc,
            "sod": record.sod,
            "pot": record.pot,
            "hemo": record.hemo,
            "pcv": record.pcv,
            "wbcc": record.wbcc,
            "rbcc": record.rbcc,
            "rbc": record.rbc,
            "pc": record.pc,
            "pcc": record.pcc,
            "ba": record.ba,
            "htn": record.htn,
            "dm": record.dm,
            "cad": record.cad,
            "appet": record.appet,
            "pe": record.pe,
            "ane": record.ane,
            "prediction": record.prediction,
            "confidence": round(record.confidence, 2) if record.confidence is not None else None,
            "actual_result": record.actual_result,
            "visit_datetime": record.visit_datetime.isoformat() if record.visit_datetime else None,
            "verified_by": record.verified_by,
            "verified_at": record.verified_at.isoformat() if record.verified_at else None,
            "created_at": record.created_at.isoformat() if record.created_at else None
        }
        for record in records
    ]


# =========================================================
# VERIFY PREDICTION RESULT
# =========================================================

@app.put("/predictions/{record_id}/verify")
def verify_prediction(
    record_id: int,
    verification: VerificationRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    if verification.actual_result not in ["CKD", "Not CKD"]:
        raise HTTPException(
            status_code=400,
            detail="Actual result must be CKD or Not CKD."
        )

    record = db.query(PredictionRecord).filter(
        PredictionRecord.record_id == record_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Prediction record not found."
        )

    record.actual_result = verification.actual_result
    record.verified_by = admin.admin_id
    record.verified_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.commit()
    db.refresh(record)

    log_activity(
        db,
        admin.admin_id,
        "VERIFY_PREDICTION",
        record_id,
        f"Verified result: {verification.actual_result}"
    )

    return {
        "message": "Prediction result verified successfully.",
        "record_id": record.record_id,
        "patient_id": record.patient_id,
        "prediction": record.prediction,
        "confidence": round(record.confidence, 2) if record.confidence is not None else None,
        "actual_result": record.actual_result,
        "verified_by": admin.admin_name,
        "verified_at": record.verified_at.isoformat() if record.verified_at else None
    }


# =========================================================
# VERIFIED RESULTS
# =========================================================

@app.get("/verified-results/")
def get_verified_results(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    records = db.query(PredictionRecord).filter(
        PredictionRecord.actual_result.isnot(None)
    ).order_by(
        PredictionRecord.verified_at.desc()
    ).all()

    return [
        {
            "record_id": record.record_id,
            "patient_id": record.patient_id,
            "prediction": record.prediction,
            "confidence": round(record.confidence, 2) if record.confidence is not None else None,
            "actual_result": record.actual_result,
            "verified_by": record.verified_by,
            "verified_at": record.verified_at.isoformat() if record.verified_at else None,
            "visit_datetime": record.visit_datetime.isoformat() if record.visit_datetime else None,
            "created_at": record.created_at.isoformat() if record.created_at else None
        }
        for record in records
    ]


# =========================================================
# ACTIVITY LOGS
# =========================================================

@app.get("/activity-logs/")
def get_activity_logs(
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_super_admin)
):
    logs = db.query(ActivityLog).order_by(
        ActivityLog.action_time.desc()
    ).all()

    return [
        {
            "activity_id": log.activity_id,
            "admin_id": log.admin_id,
            "action_type": log.action_type,
            "target_record_id": log.target_record_id,
            "action_time": log.action_time.isoformat() if log.action_time else None,
            "details": log.details
        }
        for log in logs
    ]


# =========================================================
# ADMIN LOGIN LOGS
# =========================================================

@app.get("/admin-login-logs/")
def get_admin_login_logs(
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_super_admin)
):
    logs = db.query(AdminLoginLog).order_by(
        AdminLoginLog.login_time.desc()
    ).all()

    return [
        {
            "log_id": log.log_id,
            "admin_id": log.admin_id,
            "login_time": log.login_time.isoformat() if log.login_time else None,
            "login_status": log.login_status
        }
        for log in logs
    ]


# =========================================================
# PDF HELPERS
# =========================================================

def create_pdf(title: str, content: list) -> BytesIO:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#12345A"),
        fontSize=19,
        leading=24,
        spaceAfter=8
    ))

    story = [
        Paragraph(title, styles["ReportTitle"]),
        Paragraph("CKD Patient Management System", styles["Normal"]),
        Spacer(1, 12)
    ]

    story.extend(content)
    document.build(story)
    buffer.seek(0)

    return buffer


def make_table(rows):
    styles = getSampleStyleSheet()

    header_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        textColor=colors.white,
        fontName="Helvetica-Bold",
        fontSize=9
    )

    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        textColor=colors.HexColor("#172B4D"),
        fontSize=9,
        leading=12,
        wordWrap="CJK"
    )

    formatted_rows = []

    for row_index, row in enumerate(rows):
        formatted_row = []

        for value in row:
            text = (
                str(value)
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )

            style = header_style if row_index == 0 else cell_style
            formatted_row.append(Paragraph(text, style))

        formatted_rows.append(formatted_row)

    table = Table(
        formatted_rows,
        colWidths=[55 * mm, 110 * mm],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12345A")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F2F6FA")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCD6E0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
    ]))

    return table


def display_value(value):
    if value is None:
        return "Not provided"

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y %I:%M %p")

    return str(value)


# =========================================================
# PATIENT REGISTRATION SLIP PDF
# =========================================================

@app.get("/patients/{patient_id}/registration-slip")
def download_registration_slip(
    patient_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    rows = [
        ["Field", "Patient Information"],
        ["Patient ID", patient.patient_id],
        ["Patient Name", patient.name],
        ["Age", display_value(patient.age)],
        ["Phone Number", display_value(patient.phone_number)],
        ["Address", display_value(patient.address)],
        ["Guardian Name", display_value(patient.guardian_name)],
        ["Guardian Number", display_value(patient.guardian_number)],
        ["Registration Date", display_value(patient.created_at)]
    ]

    content = [
        Paragraph(
            "PATIENT REGISTRATION SLIP",
            getSampleStyleSheet()["Heading2"]
        ),
        Spacer(1, 8),
        make_table(rows),
        Spacer(1, 18),
        Paragraph(
            "Please retain this slip for future hospital visits. "
            "Use the Patient ID when requesting patient records.",
            getSampleStyleSheet()["Normal"]
        ),
        Spacer(1, 20),
        Paragraph(
            "This slip confirms registration only; it is not a medical report.",
            getSampleStyleSheet()["Italic"]
        )
    ]

    pdf = create_pdf("Patient Registration Slip", content)

    log_activity(
        db,
        admin.admin_id,
        "DOWNLOAD_REGISTRATION_SLIP",
        patient_id,
        "Generated patient registration slip"
    )

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="patient_{patient_id}_registration_slip.pdf"'
        }
    )


# =========================================================
# COMPLETE PATIENT MEDICAL REPORT PDF
# =========================================================

@app.get("/patients/{patient_id}/report")
def download_patient_report(
    patient_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    records = db.query(PredictionRecord).filter(
        PredictionRecord.patient_id == patient_id
    ).order_by(
        PredictionRecord.visit_datetime.asc(),
        PredictionRecord.record_id.asc()
    ).all()

    styles = getSampleStyleSheet()
    content = [
        Paragraph("PATIENT DETAILS", styles["Heading2"])
    ]

    patient_rows = [
        ["Field", "Information"],
        ["Patient ID", patient.patient_id],
        ["Patient Name", patient.name],
        ["Age", display_value(patient.age)],
        ["Phone Number", display_value(patient.phone_number)],
        ["Address", display_value(patient.address)],
        ["Guardian Name", display_value(patient.guardian_name)],
        ["Guardian Number", display_value(patient.guardian_number)],
        ["Registration Date", display_value(patient.created_at)]
    ]

    content.extend([make_table(patient_rows), Spacer(1, 14)])

    content.append(Paragraph(
        f"PREDICTION HISTORY ({len(records)} records)",
        styles["Heading2"]
    ))

    if not records:
        content.append(Paragraph(
            "No prediction records are available.",
            styles["Normal"]
        ))

    clinical_fields = [
        "age", "bp", "sg", "al", "su", "bgr", "bu",
        "sc", "sod", "pot", "hemo", "pcv", "wbcc",
        "rbcc", "rbc", "pc", "pcc", "ba", "htn",
        "dm", "cad", "appet", "pe", "ane"
    ]

    for index, record in enumerate(records, start=1):
        content.append(Paragraph(
            f"Prediction Record {index} — ID: {record.record_id}",
            styles["Heading3"]
        ))

        prediction_rows = [
            ["Field", "Recorded Value"],
            ["Visit Date", display_value(record.visit_datetime)],
            ["Predicted Result", display_value(record.prediction)],
            ["Confidence", f"{display_value(record.confidence)}%"],
            ["Verified Result", display_value(record.actual_result)],
            ["Verified By Admin ID", display_value(record.verified_by)],
            ["Verified Date", display_value(record.verified_at)]
        ]

        for field in clinical_fields:
            prediction_rows.append([
                field.upper(),
                display_value(getattr(record, field))
            ])

        content.extend([make_table(prediction_rows), Spacer(1, 12)])

    content.extend([
        Spacer(1, 12),
        Paragraph("IMPORTANT MEDICAL DISCLAIMER", styles["Heading2"]),
        Paragraph(
            "Machine-learning predictions are decision-support outputs "
            "and are not medical diagnoses. A verified result represents "
            "the result entered by an authorized administrator and should "
            "be interpreted alongside the relevant clinical records and "
            "assessment by a qualified healthcare professional.",
            styles["Normal"]
        ),
        Spacer(1, 12),
        Paragraph(
            f"Report generated: "
            f"{datetime.now(timezone.utc).strftime('%d-%m-%Y %I:%M %p')} UTC",
            styles["Normal"]
        )
    ])

    pdf = create_pdf("Complete Patient Medical Report", content)

    log_activity(
        db,
        admin.admin_id,
        "DOWNLOAD_PATIENT_REPORT",
        patient_id,
        "Generated complete patient medical report"
    )

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="patient_{patient_id}_medical_report.pdf"'
        }
    )


# =========================================================
# API HOME
# =========================================================

@app.get("/")
def api_home():
    return {
        "message": "CKD Patient Management API is running.",
        "documentation": "/docs",
        "authentication": "/auth/login",
        "patient_registration": "/patients/",
        "predictions": "/predictions/",
        "verified_results": "/verified-results/"
    }
