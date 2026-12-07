from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime,
    TIMESTAMP, DECIMAL, Boolean, ForeignKey, Enum
)
from sqlalchemy.sql import func
from database import Base


class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(Integer, primary_key=True, autoincrement=False)
    name = Column(String(100), nullable=False)
    age = Column(Integer)
    address = Column(Text)
    phone_number = Column(String(15))
    guardian_name = Column(String(100))
    guardian_number = Column(String(15))
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())


class Admin(Base):
    __tablename__ = "admins"

    admin_id = Column(Integer, primary_key=True, autoincrement=True)
    admin_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone_number = Column(String(15))
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="admin")
    date_of_joining = Column(Date)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())


class PredictionRecord(Base):
    __tablename__ = "prediction_records"

    record_id = Column(Integer, primary_key=True, autoincrement=False)
    patient_id = Column(
        Integer,
        ForeignKey("patients.patient_id"),
        nullable=False
    )

    age = Column(Integer)
    bp = Column(DECIMAL(6, 2))
    sg = Column(DECIMAL(4, 3))
    al = Column(Integer)
    su = Column(Integer)
    bgr = Column(DECIMAL(8, 2))
    bu = Column(DECIMAL(8, 2))
    sc = Column(DECIMAL(8, 2))
    sod = Column(DECIMAL(8, 2))
    pot = Column(DECIMAL(8, 2))
    hemo = Column(DECIMAL(5, 2))
    pcv = Column(DECIMAL(6, 2))
    wbcc = Column(DECIMAL(10, 2))
    rbcc = Column(DECIMAL(6, 2))

    rbc = Column(String(20))
    pc = Column(String(20))
    pcc = Column(String(20))
    ba = Column(String(20))
    htn = Column(String(20))
    dm = Column(String(20))
    cad = Column(String(20))
    appet = Column(String(20))
    pe = Column(String(20))
    ane = Column(String(20))

    prediction = Column(String(20), nullable=False)
    confidence = Column(DECIMAL(5, 2))
    actual_result = Column(Enum("CKD", "Not CKD"), nullable=True)

    visit_datetime = Column(
        DateTime,
        server_default=func.current_timestamp()
    )
    verified_by = Column(
        Integer,
        ForeignKey("admins.admin_id", ondelete="RESTRICT")
    )
    verified_at = Column(DateTime)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())


class AdminLoginLog(Base):
    __tablename__ = "admin_login_logs"

    log_id = Column(Integer, primary_key=True, autoincrement=False)
    admin_id = Column(
        Integer,
        ForeignKey("admins.admin_id", ondelete="RESTRICT")
    )
    login_time = Column(TIMESTAMP, server_default=func.current_timestamp())
    login_status = Column(String(20), nullable=False)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    activity_id = Column(Integer, primary_key=True, autoincrement=False)
    admin_id = Column(
        Integer,
        ForeignKey("admins.admin_id", ondelete="RESTRICT"),
        nullable=False
    )
    action_type = Column(String(50), nullable=False)
    target_record_id = Column(Integer)
    action_time = Column(TIMESTAMP, server_default=func.current_timestamp())
    details = Column(Text)