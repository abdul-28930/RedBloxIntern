"""Configuration management for the application."""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    
    # Database Configuration
    database_url: str = "sqlite:///./sessions.db"
    
    # Vector Database Configuration
    chroma_persist_dir: str = "./chroma_db"
    
    # Stock API Configuration
    use_real_stock_api: bool = False
    alpha_vantage_api_key: Optional[str] = None
    
    # RAG Configuration
    chunk_size: int = 512
    chunk_overlap: int = 100
    top_k_retrieval: int = 5
    similarity_threshold: float = 0.5
    
    # Memory Configuration
    max_messages_per_session: int = 20
    max_tokens_per_session: int = 2000
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
