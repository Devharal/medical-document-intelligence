from pydantic import ValidationError
from config.schema import MedicalRecord, SCHEMA_VERSION
from typing import Dict, Any
import json

class MedicalRecordValidator:
    """Validates and normalizes extracted JSON against canonical schema"""
    
    def validate_and_normalize(self, raw_data: Dict[str, Any]) -> MedicalRecord:
        """
        Validate raw JSON and return normalized MedicalRecord
        
        Raises:
            ValidationError: if data doesn't conform to schema
        """
        try:
            # Pydantic will auto-normalize missing fields to defaults
            record = MedicalRecord(**raw_data)
            return record
        
        except ValidationError as e:
            # Re-raise with detailed error information
            raise ValueError(f"Schema validation failed: {e.json()}")
    
    def create_empty_record(self) -> MedicalRecord:
        """Create empty record with all null/empty values"""
        return MedicalRecord()
    
    def detect_hallucinations(self, record: MedicalRecord, context: str) -> Dict[str, Any]:
        """
        Basic hallucination detection
        Checks if extracted values appear in source context
        
        Returns dict of potentially hallucinated fields
        """
        suspicious_fields = {}
        
        # Check personal information
        if record.patient.personal_information.full_name:
            if record.patient.personal_information.full_name.lower() not in context.lower():
                suspicious_fields["personal_information.full_name"] = record.patient.personal_information.full_name
        
        # Check medications
        for med in record.patient.current_medications:
            if med.name and med.name.lower() not in context.lower():
                suspicious_fields[f"medication.{med.name}"] = "possibly hallucinated"
        
        return suspicious_fields