
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OllamaEmbeddings
from langchain_core.documents import Document

from typing import List
import os

class MedicalVectorStore:
    """FAISS-based vector store for medical document chunks"""
    
    def __init__(self, store_path: str, embedding_model: str):
        self.store_path = store_path
        self.embeddings = OllamaEmbeddings(
        model="nomic-embed-text",
        base_url="https://swift-devoted-multiply.ngrok-free.app"
    )

        self.vector_store = None
    
    def create_or_load(self, chunks: List[Document] = None) -> FAISS:
        """Create new or load existing vector store"""
        if os.path.exists(self.store_path) and chunks is None:
            # Load existing
            self.vector_store = FAISS.load_local(
                self.store_path,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
        elif chunks:
            # Create new
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
            os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
            self.vector_store.save_local(self.store_path)
        else:
            raise ValueError("Must provide chunks for new vector store")
        
        return self.vector_store
    
    def query(self, query: str, k: int = 5, filter_metadata: dict = None) -> List[Document]:
        """Retrieve relevant chunks"""
        if not self.vector_store:
            raise ValueError("Vector store not initialized")
        
        results = self.vector_store.similarity_search(
            query,
            k=k,
            filter=filter_metadata
        )
        return results