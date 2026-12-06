from pydantic import BaseModel, Field
from typing import Optional


class PatientCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=0, le=120)
    address: str = Field(...)
    phone_number: str = Field(...)
    guardian_name: str = Field(...)
    guardian_number: str = Field(...)



from datetime import datetime
from pydantic import ConfigDict

class PatientResponse(BaseModel):
    patient_id: int
    name: str
    age: int
    address: str
    phone_number: str
    guardian_name: str
    guardian_number: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)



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


class PredictionResponse(BaseModel):
    record_id: int
    patient_id: int
    prediction: str
    confidence: Optional[float]
    visit_datetime: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionHistoryResponse(PredictionInput):
    record_id: int
    patient_id: int
    prediction: str
    confidence: Optional[float]
    actual_result: Optional[str]
    visit_datetime: datetime

    model_config = ConfigDict(from_attributes=True)