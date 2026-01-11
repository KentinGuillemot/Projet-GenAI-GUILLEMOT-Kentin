"""
Ollama LLM Service - Handles all interactions with Ollama API.
"""

import httpx, time
from typing import Optional, List
from src.config import settings
from src.models import ModelInfo, ModelStatus


class OllamaService:
    """Service for interacting with Ollama API."""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.ollama_base_url
        self.timeout = settings.ollama_timeout
    
    async def generate(
        self,
        model: str,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = None,
        max_tokens: int = None
    ) -> tuple[str, float, int]:
        """
        Generate a response from an Ollama model.
        
        Returns:
            tuple: (response_text, latency_ms, token_count)
        """
        temperature = temperature or settings.temperature
        max_tokens = max_tokens or settings.max_tokens
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        start_time = time.time()
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )
                response.raise_for_status()
                
                latency_ms = (time.time() - start_time) * 1000
                data = response.json()
                
                response_text = data.get("response", "")
                # Estimate token count (rough approximation)
                token_count = len(response_text.split()) + len(prompt.split())
                
                return response_text, latency_ms, token_count
                
            except httpx.TimeoutException:
                raise Exception(f"Timeout waiting for model {model}")
            except httpx.HTTPStatusError as e:
                raise Exception(f"HTTP error from Ollama: {e.response.status_code}")
            except Exception as e:
                raise Exception(f"Error generating response: {str(e)}")

    async def list_models(self) -> List[str]:
        """List all available models in Ollama."""
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
            except Exception as e:
                print(f"Error listing models: {e}")
                return []
    
    async def check_model_health(self, model: str) -> ModelInfo:
        """Check if a specific model is available and responsive."""
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": "Hi",
                        "stream": False,
                        "options": {"num_predict": 5}
                    }
                )
                response.raise_for_status()
                
                return ModelInfo(
                    model_name=model,
                    status=ModelStatus.AVAILABLE
                )
        except Exception as e:
            return ModelInfo(
                model_name=model,
                status=ModelStatus.UNAVAILABLE
            )
    
    async def health_check(self) -> bool:
        """Check if Ollama server is running."""
        async with httpx.AsyncClient(timeout=5) as client:
            try:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
            except Exception:
                return False


# Global instance
ollama_service = OllamaService()
