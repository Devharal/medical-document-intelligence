import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from config.schema import MedicalRecord, SCHEMA_VERSION

class MedicalRecordDatabase:
    """SQLite storage for extracted medical records"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._initialize_db()
    
    def _initialize_db(self):
        """Create tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS medical_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pdf_hash TEXT UNIQUE NOT NULL,
                pdf_filename TEXT NOT NULL,
                extraction_timestamp TEXT NOT NULL,
                schema_version TEXT NOT NULL,
                patient_name TEXT,
                patient_dob TEXT,
                record_json TEXT NOT NULL,
                metadata_json TEXT
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_pdf_hash ON medical_records(pdf_hash)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_patient_name ON medical_records(patient_name)
        """)
        
        conn.commit()
        conn.close()
    
    def save_record(
        self,
        pdf_hash: str,
        pdf_filename: str,
        record: MedicalRecord,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Save extracted record to database
        Returns record ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Extract searchable fields
        patient_name = record.patient.personal_information.full_name
        patient_dob = record.patient.personal_information.date_of_birth
        
        # Serialize to JSON
        record_json = record.model_dump_json(indent=2)
        metadata_json = json.dumps(metadata) if metadata else None
        
        try:
            cursor.execute("""
                INSERT INTO medical_records 
                (pdf_hash, pdf_filename, extraction_timestamp, schema_version, 
                 patient_name, patient_dob, record_json, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pdf_hash,
                pdf_filename,
                datetime.utcnow().isoformat(),
                SCHEMA_VERSION,
                patient_name,
                patient_dob,
                record_json,
                metadata_json
            ))
            
            record_id = cursor.lastrowid
            conn.commit()
            return record_id
        
        except sqlite3.IntegrityError:
            # Record already exists, update it
            cursor.execute("""
                UPDATE medical_records
                SET pdf_filename = ?,
                    extraction_timestamp = ?,
                    schema_version = ?,
                    patient_name = ?,
                    patient_dob = ?,
                    record_json = ?,
                    metadata_json = ?
                WHERE pdf_hash = ?
            """, (
                pdf_filename,
                datetime.utcnow().isoformat(),
                SCHEMA_VERSION,
                patient_name,
                patient_dob,
                record_json,
                metadata_json,
                pdf_hash
            ))
            conn.commit()
            
            cursor.execute("SELECT id FROM medical_records WHERE pdf_hash = ?", (pdf_hash,))
            return cursor.fetchone()[0]
        
        finally:
            conn.close()
    
    def get_record_by_hash(self, pdf_hash: str) -> Optional[MedicalRecord]:
        """Retrieve record by PDF hash"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT record_json FROM medical_records WHERE pdf_hash = ?
        """, (pdf_hash,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return MedicalRecord.model_validate_json(result[0])
        return None
    
    def get_record_by_id(self, record_id: int) -> Optional[MedicalRecord]:
        """Retrieve record by database ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT record_json FROM medical_records WHERE id = ?
        """, (record_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return MedicalRecord.model_validate_json(result[0])
        return None
    
    def list_all_records(self) -> List[Dict[str, Any]]:
        """List all records with metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, pdf_filename, patient_name, patient_dob, 
                   extraction_timestamp, schema_version
            FROM medical_records
            ORDER BY extraction_timestamp DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                "id": row[0],
                "filename": row[1],
                "patient_name": row[2] or "Unknown",
                "patient_dob": row[3] or "Unknown",
                "extraction_timestamp": row[4],
                "schema_version": row[5]
            }
            for row in rows
        ]
    
    def search_by_patient_name(self, name: str) -> List[Dict[str, Any]]:
        """Search records by patient name"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, pdf_filename, patient_name, patient_dob, extraction_timestamp
            FROM medical_records
            WHERE patient_name LIKE ?
            ORDER BY extraction_timestamp DESC
        """, (f"%{name}%",))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                "id": row[0],
                "filename": row[1],
                "patient_name": row[2],
                "patient_dob": row[3],
                "extraction_timestamp": row[4]
            }
            for row in rows
        ]