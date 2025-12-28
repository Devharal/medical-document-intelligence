import requests
import json
from typing import Optional, Dict, Any
import time

class OllamaClient:
    """HTTP client for remote Ollama server"""
    
    def __init__(self, base_url: str, model: str, timeout: int = 120, max_retries: int = 3):
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.generate_url = f"{self.base_url}/api/generate"
    
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        format: Optional[str] = "json"
    ) -> Dict[str, Any]:
        """
        Generate completion from Ollama
        
        Args:
            prompt: User prompt
            system_prompt: System instructions
            temperature: 0.0-1.0 (lower = more deterministic)
            format: "json" to force JSON output
        
        Returns:
            {"response": str, "success": bool, "error": Optional[str]}
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "top_k": 40
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        if format:
            payload["format"] = format
        
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.generate_url,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                result = response.json()
                return {
                    "response": result.get("response", ""),
                    "success": True,
                    "error": None
                }
            
            except requests.exceptions.Timeout:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
                return {
                    "response": "",
                    "success": False,
                    "error": "Timeout after retries"
                }
            
            except requests.exceptions.RequestException as e:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {
                    "response": "",
                    "success": False,
                    "error": f"Request failed: {str(e)}"
                }
        
        return {
            "response": "",
            "success": False,
            "error": "Max retries exceeded"
        }
    
    def health_check(self) -> bool:
        """Check if Ollama server is reachable"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False