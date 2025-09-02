"""
Configuration management for the Decomp fingerprinting service.
"""
from pydantic import BaseModel, validator
from typing import Optional, List
from pathlib import Path


class Config(BaseModel):
    """Configuration model for the fingerprinting service."""
    provider_url: str
    provider_model: str
    provider_api_key: str
    temperature: float = 0.0
    datasets: List[str] = []
    judge_model: Optional[str] = None
    
    @validator('temperature')
    def temperature_must_be_between_0_and_1(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Temperature must be between 0.0 and 1.0')
        return v
    
    @validator('provider_url')
    def provider_url_must_be_valid(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('Provider URL must start with http:// or https://')
        return v


class DatasetConfig(BaseModel):
    """Configuration for dataset generation."""
    model: str
    api_key: str
    chunk_size: int = 1000
    overlap: int = 100
    
    @validator('chunk_size')
    def chunk_size_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('Chunk size must be positive')
        return v
    
    @validator('overlap')
    def overlap_must_be_non_negative(cls, v, values):
        if 'chunk_size' in values and v >= values['chunk_size']:
            raise ValueError('Overlap must be less than chunk size')
        if v < 0:
            raise ValueError('Overlap must be non-negative')
        return v