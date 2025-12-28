import os
from config.settings import settings
from config.schema import MedicalRecord
from ingestion.pdf_loader import MedicalPDFLoader
from rag.vector_store import MedicalVectorStore
from extraction.ollama_client import OllamaClient
from extraction.extractor import MedicalExtractor
from storage.database import MedicalRecordDatabase

class MedicalPDFPipeline:
    """Complete end-to-end extraction pipeline"""
    
    def __init__(self):
        # Initialize components
        self.pdf_loader = MedicalPDFLoader(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        
        self.vector_store_manager = MedicalVectorStore(
            store_path=settings.VECTOR_STORE_PATH,
            embedding_model=settings.EMBEDDING_MODEL
        )
        
        self.ollama_client = OllamaClient(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            timeout=settings.OLLAMA_TIMEOUT,
            max_retries=settings.OLLAMA_MAX_RETRIES
        )
        
        self.database = MedicalRecordDatabase(settings.DATABASE_PATH)
    
    def process_pdf(self, pdf_path: str) -> tuple[int, MedicalRecord]:
        """
        Complete processing pipeline for a medical PDF
        
        Returns: (record_id, medical_record)
        """
        print(f"[1/5] Loading and chunking PDF: {pdf_path}")
        chunks, pdf_hash = self.pdf_loader.load_and_chunk(pdf_path)
        
        print(f"[2/5] Creating vector store ({len(chunks)} chunks)")
        vector_store = self.vector_store_manager.create_or_load(chunks)
        
        print(f"[3/5] Checking Ollama connection...")
        if not self.ollama_client.health_check():
            raise ConnectionError("Cannot reach Ollama server at " + settings.OLLAMA_BASE_URL)
        
        print(f"[4/5] Extracting structured data...")
        extractor = MedicalExtractor(
            ollama_client=self.ollama_client,
            vector_store=self.vector_store_manager,
            max_retries=settings.MAX_EXTRACTION_RETRIES
        )
        
        medical_record = extractor.extract_from_pdf(pdf_hash)
        
        print(f"[5/5] Saving to database...")
        record_id = self.database.save_record(
            pdf_hash=pdf_hash,
            pdf_filename=os.path.basename(pdf_path),
            record=medical_record,
            metadata={"chunks": len(chunks)}
        )
        
        print(f"✓ Processing complete! Record ID: {record_id}")
        return record_id, medical_record

# Example usage
if __name__ == "__main__":
    pipeline = MedicalPDFPipeline()
    
    # Process a PDF
    pdf_path = "PDF_Deid_Deidentification_4.pdf"
    record_id, record = pipeline.process_pdf(pdf_path)
    
    print("\nExtracted Patient Name:", record.patient.personal_information.full_name)
    print("Medications:", len(record.patient.current_medications))