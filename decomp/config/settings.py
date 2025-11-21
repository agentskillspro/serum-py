"""
Configuration management for the Decomp fingerprinting service.
"""
from pydantic import BaseModel, field_validator
from typing import Optional, List


class Config(BaseModel):
    """Configuration model for the fingerprinting service."""
    model: str  # litellm model string e.g., "openai/gpt-4", "anthropic/claude-3-sonnet"
    api_key: Optional[str] = None  # Optional - litellm can use env vars
    api_base: Optional[str] = None  # Optional custom endpoint
    temperature: float = 0.0
    datasets: List[str] = []
    judge_model: Optional[str] = None  # Model for LLM-as-judge evaluation
    embedding_model: str = "openai/text-embedding-ada-002"  # Default embedding model

    @field_validator('temperature')
    @classmethod
    def temperature_must_be_valid(cls, v):
        if not 0.0 <= v <= 2.0:
            raise ValueError('Temperature must be between 0.0 and 2.0')
        return v


class DatasetConfig(BaseModel):
    """Configuration for dataset generation."""
    model: str  # litellm model string
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    chunk_size: int = 1000
    overlap: int = 100
    embedding_model: str = "openai/text-embedding-ada-002"

    @field_validator('chunk_size')
    @classmethod
    def chunk_size_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('Chunk size must be positive')
        return v

    @field_validator('overlap')
    @classmethod
    def overlap_must_be_non_negative(cls, v):
        if v < 0:
            raise ValueError('Overlap must be non-negative')
        return v


class FingerprintConfig(BaseModel):
    """Configuration for fingerprint creation and testing."""
    model: str
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    judge_model: Optional[str] = None
    embedding_model: str = "openai/text-embedding-ada-002"
    temperature: float = 0.0
    batch_size: int = 5

    # Error pattern detection thresholds
    verbosity_threshold: float = 1.5  # Flag if response is 1.5x longer/shorter
    terminology_check: bool = True
    format_check: bool = True
