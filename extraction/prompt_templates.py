from string import Template
import json
# =====================================================
# SYSTEM PROMPT - ESTABLISHES RULES
# =====================================================

SYSTEM_PROMPT = """You are a medical information extraction specialist. Your task is to extract structured patient data from medical documents.

CRITICAL RULES:
1. Output ONLY valid JSON matching the exact schema provided
2. NEVER add keys not in the schema
3. NEVER remove keys from the schema
4. For missing information, use null for single values or [] for lists
5. NEVER hallucinate or invent information not in the document
6. If uncertain, use null rather than guessing
7. Extract dates in ISO format (YYYY-MM-DD)
8. Be precise with medical terminology
9. Do not include any explanatory text, only JSON

Your output will be validated against a strict schema. Any deviation will cause errors."""

# =====================================================
# EXTRACTION PROMPT TEMPLATE
# =====================================================

EXTRACTION_PROMPT_TEMPLATE = Template("""Extract patient information from the following medical document context and output it as JSON following this EXACT schema:

$schema

DOCUMENT CONTEXT:
$context

EXTRACTION INSTRUCTIONS:
- Extract ALL available information that matches schema fields
- Use exact field names from schema
- Maintain data types (strings, integers, lists, objects)
- For missing data: use null (not "null", "N/A", or empty strings)
- For empty lists: use []
- Dates must be in YYYY-MM-DD format
- Do not add commentary or explanations

Output the complete JSON structure with all schema keys present:""")

# =====================================================
# CORRECTION PROMPT (for retry logic)
# =====================================================

CORRECTION_PROMPT_TEMPLATE = Template("""The previous JSON output had validation errors:

ERRORS:
$errors

ORIGINAL OUTPUT:
$original_json

DOCUMENT CONTEXT:
$context

REQUIRED SCHEMA:
$schema

Please regenerate the JSON, fixing the validation errors while ensuring:
1. All required keys are present
2. Data types match the schema
3. No hallucinated information
4. Proper null handling for missing data

Corrected JSON:""")

# =====================================================
# FIELD-SPECIFIC EXTRACTION (for targeted retrieval)
# =====================================================

FIELD_EXTRACTION_QUERIES = {
    "personal_information": "patient name date of birth age sex SSN hospital ID",
    "medical_summary": "diagnosis current status management plan treatment",
    "lifestyle": "smoking alcohol diet exercise lifestyle habits",
    "vitals": "heart rate blood pressure temperature oxygen saturation vital signs",
    "doctor": "doctor physician name ID hospital consultation date",
    "clinical_notes": "observations assessment recommendations follow-up clinical notes",
    "hospital_visits": "hospital visit history admission dates reasons",
    "current_medications": "medications prescriptions dosage frequency drugs",
    "medical_tests": "lab tests results status dates diagnostic tests"
}

def get_schema_json_string() -> str:
    """Returns the canonical schema as formatted JSON string"""
    schema = {
        "patient": {
            "personal_information": {
                "full_name": "string or null",
                "date_of_birth": "string (YYYY-MM-DD) or null",
                "age": "integer or null",
                "sex": "string or null",
                "ssn": "string or null",
                "hospital_id": "string or null"
            },
            "medical_summary": {
                "primary_diagnosis": ["list of strings"],
                "current_status": "string or null",
                "management_plan": ["list of strings"]
            },
            "lifestyle": {
                "smoking_status": "string or null",
                "alcohol_consumption": "string or null",
                "diet_preference": "string or null",
                "exercise_level": "string or null"
            },
            "vitals": {
                "heart_rate_bpm": "integer or null",
                "respiratory_rate_bpm": "integer or null",
                "temperature_celsius": "float or null",
                "oxygen_saturation_percent": "integer or null",
                "blood_pressure_mmHg": "string or null",
                "recorded_date": "string (YYYY-MM-DD) or null"
            },
            "doctor": {
                "name": "string or null",
                "doctor_id": "string or null",
                "hospital": {
                    "name": "string or null",
                    "contact_number": "string or null"
                },
                "last_consultation_date": "string (YYYY-MM-DD) or null"
            },
            "clinical_notes": {
                "subjective_observations": ["list of strings"],
                "assessment": ["list of strings"],
                "recommendations": ["list of strings"],
                "follow_up": {
                    "timeline": "string or null",
                    "tests_planned": ["list of strings"],
                    "early_return_conditions": ["list of strings"]
                }
            },
            "hospital_visits": [
                {
                    "date": "string (YYYY-MM-DD) or null",
                    "reason": "string or null"
                }
            ],
            "current_medications": [
                {
                    "name": "string or null",
                    "dosage": "string or null",
                    "frequency": "string or null"
                }
            ],
            "medical_tests": [
                {
                    "test_name": "string or null",
                    "status": "string or null",
                    "date": "string (YYYY-MM-DD) or null"
                }
            ]
        }
    }
    return json.dumps(schema, indent=2)