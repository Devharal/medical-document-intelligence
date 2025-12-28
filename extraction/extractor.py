import json
from typing import Dict, Any, List, Optional
from langchain_core.documents import Document

from .ollama_client import OllamaClient
from .prompt_templates import (
    SYSTEM_PROMPT,
    EXTRACTION_PROMPT_TEMPLATE,
    CORRECTION_PROMPT_TEMPLATE,
    FIELD_EXTRACTION_QUERIES,
    get_schema_json_string
)
from .validator import MedicalRecordValidator
from config.schema import MedicalRecord

class MedicalExtractor:
    """Schema-driven extraction orchestrator"""
    
    def __init__(self, ollama_client: OllamaClient, vector_store, max_retries: int = 3):
        self.ollama_client = ollama_client
        self.vector_store = vector_store
        self.validator = MedicalRecordValidator()
        self.max_retries = max_retries
    
    def extract_from_pdf(self, pdf_hash: str) -> MedicalRecord:
        """
        Main extraction pipeline
        
        Steps:
        1. Retrieve relevant context for each schema section
        2. Generate structured prompt
        3. Call Ollama for extraction
        4. Validate and retry if needed
        5. Return validated Pydantic model
        """
        # Step 1: Gather context
        context = self._gather_comprehensive_context()
        
        # Step 2: Build extraction prompt
        schema_json = get_schema_json_string()
        prompt = EXTRACTION_PROMPT_TEMPLATE.substitute(
            schema=schema_json,
            context=context
        )
        
        # Step 3: Extract with retry logic
        for attempt in range(self.max_retries):
            result = self.ollama_client.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                temperature=0.1,
                format="json"
            )
            
            if not result["success"]:
                if attempt == self.max_retries - 1:
                    raise Exception(f"Extraction failed: {result['error']}")
                continue
            
            # Step 4: Validate
            raw_json = result["response"]
            
            try:
                # Parse JSON
                parsed_json = json.loads(raw_json)
                
                # Validate with Pydantic
                validated_record = self.validator.validate_and_normalize(parsed_json)
                
                return validated_record
            
            except json.JSONDecodeError as e:
                if attempt < self.max_retries - 1:
                    # Retry with correction prompt
                    prompt = CORRECTION_PROMPT_TEMPLATE.substitute(
                        errors=f"JSON parsing error: {str(e)}",
                        original_json=raw_json,
                        context=context,
                        schema=schema_json
                    )
                    continue
                else:
                    raise Exception(f"Failed to parse JSON after {self.max_retries} attempts")
            
            except Exception as e:
                if attempt < self.max_retries - 1:
                    # Retry with validation errors
                    prompt = CORRECTION_PROMPT_TEMPLATE.substitute(
                        errors=str(e),
                        original_json=raw_json,
                        context=context,
                        schema=schema_json
                    )
                    continue
                else:
                    # Return normalized empty record
                    return self.validator.create_empty_record()
        
        # Fallback: return empty record
        return self.validator.create_empty_record()
    
    def _gather_comprehensive_context(self) -> str:
        """
        Retrieve relevant chunks for all schema sections
        Uses targeted queries to maximize relevant information retrieval
        """
        all_contexts = []
        
        for section, query in FIELD_EXTRACTION_QUERIES.items():
            chunks = self.vector_store.query(query, k=3)
            
            if chunks:
                section_context = f"\n--- {section.upper().replace('_', ' ')} ---\n"
                section_context += "\n".join([chunk.page_content for chunk in chunks])
                all_contexts.append(section_context)
        
        # Also get general top-k chunks
        general_chunks = self.vector_store.query("patient medical record", k=5)
        if general_chunks:
            general_context = "\n--- GENERAL INFORMATION ---\n"
            general_context += "\n".join([chunk.page_content for chunk in general_chunks])
            all_contexts.insert(0, general_context)
        
        return "\n\n".join(all_contexts)