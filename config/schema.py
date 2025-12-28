from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import date

# =====================================================
# CANONICAL SCHEMA - IMMUTABLE
# =====================================================

class PersonalInformation(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None  # ISO format YYYY-MM-DD
    age: Optional[int] = None
    sex: Optional[str] = None
    ssn: Optional[str] = None
    hospital_id: Optional[str] = None

class MedicalSummary(BaseModel):
    primary_diagnosis: List[str] = Field(default_factory=list)
    current_status: Optional[str] = None
    management_plan: List[str] = Field(default_factory=list)

class Lifestyle(BaseModel):
    smoking_status: Optional[str] = None
    alcohol_consumption: Optional[str] = None
    diet_preference: Optional[str] = None
    exercise_level: Optional[str] = None

class Vitals(BaseModel):
    heart_rate_bpm: Optional[int] = None
    respiratory_rate_bpm: Optional[int] = None
    temperature_celsius: Optional[float] = None
    oxygen_saturation_percent: Optional[int] = None
    blood_pressure_mmHg: Optional[str] = None
    recorded_date: Optional[str] = None

class Hospital(BaseModel):
    name: Optional[str] = None
    contact_number: Optional[str] = None

class Doctor(BaseModel):
    name: Optional[str] = None
    doctor_id: Optional[str] = None
    hospital: Hospital = Field(default_factory=Hospital)
    last_consultation_date: Optional[str] = None

class FollowUp(BaseModel):
    timeline: Optional[str] = None
    tests_planned: List[str] = Field(default_factory=list)
    early_return_conditions: List[str] = Field(default_factory=list)

class ClinicalNotes(BaseModel):
    subjective_observations: List[str] = Field(default_factory=list)
    assessment: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    follow_up: FollowUp = Field(default_factory=FollowUp)

class HospitalVisit(BaseModel):
    date: Optional[str] = None
    reason: Optional[str] = None

class Medication(BaseModel):
    name: Optional[str] = None
    dosage: Optional[str] = None
    frequency: Optional[str] = None

class MedicalTest(BaseModel):
    test_name: Optional[str] = None
    status: Optional[str] = None
    date: Optional[str] = None

class Patient(BaseModel):
    personal_information: PersonalInformation = Field(default_factory=PersonalInformation)
    medical_summary: MedicalSummary = Field(default_factory=MedicalSummary)
    lifestyle: Lifestyle = Field(default_factory=Lifestyle)
    vitals: Vitals = Field(default_factory=Vitals)
    doctor: Doctor = Field(default_factory=Doctor)
    clinical_notes: ClinicalNotes = Field(default_factory=ClinicalNotes)
    hospital_visits: List[HospitalVisit] = Field(default_factory=list)
    current_medications: List[Medication] = Field(default_factory=list)
    medical_tests: List[MedicalTest] = Field(default_factory=list)

class MedicalRecord(BaseModel):
    """Root schema - this is what gets stored"""
    patient: Patient = Field(default_factory=Patient)
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient": {
                    "personal_information": {
                        "full_name": "John Doe",
                        "date_of_birth": "1980-01-01",
                        "age": 44,
                        "sex": "Male",
                        "ssn": "123-45-6789",
                        "hospital_id": "HOSP12345"
                    }
                }
            }
        }

# Schema version for migrations
SCHEMA_VERSION = "1.0.0"