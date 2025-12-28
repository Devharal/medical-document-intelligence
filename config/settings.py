from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Ollama Remote Configuration
    OLLAMA_BASE_URL: str = "https://swift-devoted-multiply.ngrok-free.app/"
    OLLAMA_MODEL: str = "qwen3:8b"
    OLLAMA_TIMEOUT: int = 120
    OLLAMA_MAX_RETRIES: int = 3
    
    # Vector Store
    VECTOR_STORE_PATH: str = "./data/vector_store"
    EMBEDDING_MODEL: str = "nomic-embed-text:latest"
    
    # Chunking Strategy
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    
    # Database
    DATABASE_PATH: str = "./data/medical_records.db"
    
    # Extraction
    MAX_EXTRACTION_RETRIES: int = 3
    CONFIDENCE_THRESHOLD: float = 0.7
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()