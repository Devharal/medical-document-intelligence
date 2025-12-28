from langchain_community.document_loaders import PyPDFLoader

from langchain_text_splitters import RecursiveCharacterTextSplitter

from typing import List
from langchain_core.documents import Document

import hashlib

class MedicalPDFLoader:
    """Loads and chunks medical PDFs with metadata preservation"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )
    
    def load_and_chunk(self, pdf_path: str) -> tuple[List[Document], str]:
        """
        Load PDF and create medical-aware chunks
        Returns: (chunks, pdf_hash)
        """
        # Load PDF
        loader = PyPDFLoader(pdf_path)
        pages = loader.load()
        
        # Generate hash for deduplication
        pdf_hash = self._generate_pdf_hash(pdf_path)
        
        # Add metadata
        for i, page in enumerate(pages):
            page.metadata.update({
                "page": i + 1,
                "source": pdf_path,
                "pdf_hash": pdf_hash
            })
        
        # Chunk with medical context preservation
        chunks = self.text_splitter.split_documents(pages)
        
        # Enhance chunks with medical entity hints
        chunks = self._add_medical_metadata(chunks)
        
        return chunks, pdf_hash
    
    def _generate_pdf_hash(self, pdf_path: str) -> str:
        """Generate SHA256 hash of PDF for deduplication"""
        sha256_hash = hashlib.sha256()
        with open(pdf_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _add_medical_metadata(self, chunks: List[Document]) -> List[Document]:
        """Add medical context metadata to chunks"""
        medical_keywords = {
            "patient_info": ["name", "dob", "age", "sex", "ssn", "id"],
            "vitals": ["heart rate", "bp", "blood pressure", "temperature", "oxygen"],
            "medications": ["medication", "dosage", "prescription", "mg"],
            "diagnosis": ["diagnosis", "condition", "disease", "syndrome"],
            "tests": ["test", "lab", "result", "panel", "screening"]
        }
        
        for chunk in chunks:
            text_lower = chunk.page_content.lower()
            detected_types = []
            
            for entity_type, keywords in medical_keywords.items():
                if any(kw in text_lower for kw in keywords):
                    detected_types.append(entity_type)
            
            chunk.metadata["entity_types"] = detected_types
        
        return chunks