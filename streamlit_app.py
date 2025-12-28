import streamlit as st
from storage.database import MedicalRecordDatabase
from config.settings import settings
from config.schema import MedicalRecord
import pandas as pd
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Medical Intelligence Dashboard",
    page_icon="🏥",
    layout="wide"
)

# Initialize database
@st.cache_resource
def get_database():
    return MedicalRecordDatabase(settings.DATABASE_PATH)

db = get_database()

# =====================================================
# SIDEBAR - RECORD SELECTION
# =====================================================

st.sidebar.title("🏥 Medical Records")

records = db.list_all_records()

if not records:
    st.sidebar.warning("No records found. Process a PDF first.")
    st.stop()

# Record selector
record_options = {
    f"{r['patient_name']} ({r['extraction_timestamp'][:10]})": r['id'] 
    for r in records
}

selected_label = st.sidebar.selectbox(
    "Select Patient Record",
    options=list(record_options.keys())
)

selected_id = record_options[selected_label]

# Load selected record
record: MedicalRecord = db.get_record_by_id(selected_id)

if not record:
    st.error("Failed to load record")
    st.stop()

# =====================================================
# MAIN DASHBOARD
# =====================================================

st.title("Medical Intelligence Dashboard")
st.caption("Powered by RAG + Structured Extraction")

# =====================================================
# SECTION 1: PATIENT OVERVIEW
# =====================================================

st.header("👤 Patient Information")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Full Name",
        record.patient.personal_information.full_name or "N/A"
    )

with col2:
    st.metric(
        "Age",
        record.patient.personal_information.age or "N/A"
    )

with col3:
    st.metric(
        "Sex",
        record.patient.personal_information.sex or "N/A"
    )

with col4:
    st.metric(
        "Hospital ID",
        record.patient.personal_information.hospital_id or "N/A"
    )

# Additional details
with st.expander("📋 Additional Personal Details"):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.write("**Date of Birth:**", record.patient.personal_information.date_of_birth or "N/A")
    
    with col2:
        st.write("**SSN:**", record.patient.personal_information.ssn or "N/A")
    
    with col3:
        st.write("**Current Status:**", record.patient.medical_summary.current_status or "N/A")

# =====================================================
# SECTION 2: MEDICAL SUMMARY
# =====================================================

st.header("🩺 Medical Summary")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Primary Diagnoses")
    if record.patient.medical_summary.primary_diagnosis:
        for diagnosis in record.patient.medical_summary.primary_diagnosis:
            st.write(f"• {diagnosis}")
    else:
        st.info("No diagnoses recorded")

with col2:
    st.subheader("Management Plan")
    if record.patient.medical_summary.management_plan:
        for plan in record.patient.medical_summary.management_plan:
            st.write(f"• {plan}")
    else:
        st.info("No management plan recorded")

# =====================================================
# SECTION 3: VITALS
# =====================================================

st.header("💓 Vital Signs")

vitals = record.patient.vitals

if vitals.recorded_date:
    st.caption(f"Recorded on: {vitals.recorded_date}")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Heart Rate",
        f"{vitals.heart_rate_bpm} bpm" if vitals.heart_rate_bpm else "N/A"
    )

with col2:
    st.metric(
        "Blood Pressure",
        vitals.blood_pressure_mmHg or "N/A"
    )

with col3:
    st.metric(
        "Temperature",
        f"{vitals.temperature_celsius}°C" if vitals.temperature_celsius else "N/A"
    )

with col4:
    st.metric(
        "O₂ Saturation",
        f"{vitals.oxygen_saturation_percent}%" if vitals.oxygen_saturation_percent else "N/A"
    )

with col5:
    st.metric(
        "Respiratory Rate",
        f"{vitals.respiratory_rate_bpm} bpm" if vitals.respiratory_rate_bpm else "N/A"
    )

# =====================================================
# SECTION 4: CURRENT MEDICATIONS
# =====================================================

st.header("💊 Current Medications")

if record.patient.current_medications:
    med_data = []
    for med in record.patient.current_medications:
        med_data.append({
            "Medication": med.name or "N/A",
            "Dosage": med.dosage or "N/A",
            "Frequency": med.frequency or "N/A"
        })
    
    med_df = pd.DataFrame(med_data)
    st.dataframe(med_df, use_container_width=True, hide_index=True)
else:
    st.info("No current medications recorded")

# =====================================================
# SECTION 5: MEDICAL TESTS
# =====================================================

st.header("🧪 Medical Tests")

if record.patient.medical_tests:
    test_data = []
    for test in record.patient.medical_tests:
        test_data.append({
            "Test Name": test.test_name or "N/A",
            "Status": test.status or "N/A",
            "Date": test.date or "N/A"
        })
    
    test_df = pd.DataFrame(test_data)
    
    # Color-code status
    def highlight_status(row):
        if row['Status'] == 'Done':
            return ['background-color: #d4edda'] * len(row)
        elif row['Status'] == 'Pending':
            return ['background-color: #fff3cd'] * len(row)
        else:
            return [''] * len(row)
    
    st.dataframe(
        test_df.style.apply(highlight_status, axis=1),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No medical tests recorded")

# =====================================================
# SECTION 6: CLINICAL NOTES
# =====================================================

st.header("📝 Clinical Notes")

tab1, tab2, tab3, tab4 = st.tabs([
    "Observations", 
    "Assessment", 
    "Recommendations", 
    "Follow-Up"
])

with tab1:
    if record.patient.clinical_notes.subjective_observations:
        for obs in record.patient.clinical_notes.subjective_observations:
            st.write(f"• {obs}")
    else:
        st.info("No observations recorded")

with tab2:
    if record.patient.clinical_notes.assessment:
        for assess in record.patient.clinical_notes.assessment:
            st.write(f"• {assess}")
    else:
        st.info("No assessment recorded")

with tab3:
    if record.patient.clinical_notes.recommendations:
        for rec in record.patient.clinical_notes.recommendations:
            st.write(f"• {rec}")
    else:
        st.info("No recommendations recorded")

with tab4:
    follow_up = record.patient.clinical_notes.follow_up
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Timeline")
        st.write(follow_up.timeline or "N/A")
        
        st.subheader("Tests Planned")
        if follow_up.tests_planned:
            for test in follow_up.tests_planned:
                st.write(f"• {test}")
        else:
            st.info("No tests planned")
    
    with col2:
        st.subheader("Early Return Conditions")
        if follow_up.early_return_conditions:
            for condition in follow_up.early_return_conditions:
                st.write(f"⚠️ {condition}")
        else:
            st.info("No special conditions")

# =====================================================
# SECTION 7: HOSPITAL VISIT HISTORY
# =====================================================

st.header("🏥 Hospital Visit History")

if record.patient.hospital_visits:
    visit_data = []
    for visit in record.patient.hospital_visits:
        visit_data.append({
            "Date": visit.date or "N/A",
            "Reason": visit.reason or "N/A"
        })
    
    visit_df = pd.DataFrame(visit_data)
    visit_df = visit_df.sort_values("Date", ascending=False)
    
    st.dataframe(visit_df, use_container_width=True, hide_index=True)
    
    # Timeline visualization
    st.subheader("Visit Timeline")
    st.line_chart(
        visit_df.set_index("Date")["Reason"].map(lambda x: 1),
        use_container_width=True
    )
else:
    st.info("No hospital visit history recorded")

# =====================================================
# SECTION 8: LIFESTYLE FACTORS
# =====================================================

st.header("🏃 Lifestyle Factors")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Smoking Status",
        record.patient.lifestyle.smoking_status or "N/A"
    )

with col2:
    st.metric(
        "Alcohol",
        record.patient.lifestyle.alcohol_consumption or "N/A"
    )

with col3:
    st.metric(
        "Diet",
        record.patient.lifestyle.diet_preference or "N/A"
    )

with col4:
    st.metric(
        "Exercise Level",
        record.patient.lifestyle.exercise_level or "N/A"
    )

# =====================================================
# SECTION 9: DOCTOR INFORMATION
# =====================================================

st.header("👨‍⚕️ Attending Physician")

col1, col2, col3 = st.columns(3)

with col1:
    st.write("**Doctor Name:**", record.patient.doctor.name or "N/A")
    st.write("**Doctor ID:**", record.patient.doctor.doctor_id or "N/A")

with col2:
    st.write("**Hospital:**", record.patient.doctor.hospital.name or "N/A")
    st.write("**Contact:**", record.patient.doctor.hospital.contact_number or "N/A")

with col3:
    st.write("**Last Consultation:**", record.patient.doctor.last_consultation_date or "N/A")

# =====================================================
# FOOTER: RAW JSON VIEWER (DEBUG)
# =====================================================

with st.expander("🔍 View Raw JSON"):
    st.json(record.model_dump())