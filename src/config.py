"""
Configuration settings for the LLM Council system.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application settings
    app_name: str = "LLM Council"
    debug: bool = False
    
    # Main server settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Chairman service settings
    chairman_model: str = "llama3.2:latest"
    
    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_timeout: int = 120
    
    council_models: List[str] = Field(
        default=["phi3:latest", "mistral:latest", "llama3.2:latest"]
    )
    
    # Response generation settings
    max_tokens: int = 1024
    temperature: float = 0.7
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


class CouncilMemberConfig:
    """Configuration for a single council member."""
    
    def __init__(
        self,
        model_name: str,
        ollama_url: str = "http://localhost:11434",
    ):
        self.model_name = model_name
        self.ollama_url = ollama_url
    
    def to_dict(self) -> dict:
        return {
            "model_name": self.model_name,
            "ollama_url": self.ollama_url,
        }


# Global settings instance
settings = Settings()


def get_council_members() -> List[CouncilMemberConfig]:
    """Get configured council members."""

    members = []
    for model in settings.council_models:
        members.append(CouncilMemberConfig(
            model_name=model,
            ollama_url=settings.ollama_base_url
        ))
    
    return members
