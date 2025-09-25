# Architecture Overview

This document provides a comprehensive overview of Decomp's system architecture, design principles, and component interactions.

## 🏗️ High-Level Architecture

Decomp follows a modular, layered architecture designed for scalability, maintainability, and extensibility.

```
┌─────────────────────────────────────────────────────────┐
│                    User Interface                       │
├─────────────────────┬───────────────────────────────────┤
│   Python API       │            CLI                    │
└─────────────────────┴───────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                 Core Services                           │
├─────────────────────┬───────────────────────────────────┤
│ DomainFingerprint   │      CrossModelTester            │
│     Manager         │                                   │
└─────────────────────┴───────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                Processing Layer                         │
├──────────────┬─────────────────┬────────────────────────┤
│ Fingerprinter│ DatasetGenerator│    DomainAssessor      │
└──────────────┴─────────────────┴────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                 Utility Layer                           │
├──────────────┬─────────────────┬────────────────────────┤
│   Helpers    │   Reporting     │    WorkspaceManager    │
└──────────────┴─────────────────┴────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                 Data Layer                              │
├──────────────┬─────────────────┬────────────────────────┤
│   Models     │   File System   │      External APIs     │
│              │   Storage       │      (OpenAI, etc.)    │
└──────────────┴─────────────────┴────────────────────────┘
```

## 🔧 Core Components

### 1. Domain Fingerprint Manager

**Purpose**: Central orchestrator for fingerprint lifecycle management

```python
# Location: decomp/fingerprint/domain_fingerprint.py
class DomainFingerprintManager:
    """Manages fingerprint creation, versioning, and updates"""
```

**Responsibilities**:
- Create versioned domain fingerprints
- Manage document updates and versioning
- Coordinate baseline model generation
- Handle fingerprint metadata and manifests

**Key Interactions**:
- Uses `DatasetGenerator` for instruction creation
- Uses `Fingerprinter` for baseline responses
- Uses `WorkspaceManager` for storage
- Manages `FingerprintManifest` models

### 2. Cross-Model Tester

**Purpose**: Execute compatibility tests against existing fingerprints

```python
# Location: decomp/fingerprint/cross_model_tester.py
class CrossModelTester:
    """Handles cross-model compatibility testing"""
```

**Responsibilities**:
- Execute model compatibility tests
- Manage test result storage and retrieval
- Generate compatibility matrices and reports
- Track performance trends over time

**Key Interactions**:
- Uses `Fingerprinter` for test execution
- Uses `DomainAssessor` for analysis
- Manages test workspace isolation
- Generates `CrossModelTestRun` records

### 3. Dataset Generator

**Purpose**: Transform domain documents into instruction datasets

```python
# Location: decomp/dataset/generator.py
class DatasetGenerator:
    """Creates instruction datasets from documents"""
```

**Responsibilities**:
- Document processing and chunking (SpaCy)
- LLM-based instruction generation
- Multiple instruction type creation
- Domain-specific keyword extraction

**Key Interactions**:
- Uses OpenAI API for instruction generation
- Uses SpaCy for document processing
- Uses `WorkspaceManager` for storage
- Creates `DatasetGeneration` records

### 4. Fingerprinter

**Purpose**: Core evaluation engine for model responses

```python
# Location: decomp/core/fingerprint.py
class Fingerprinter:
    """Main fingerprinting service with strict and fuzzy modes"""
```

**Responsibilities**:
- Execute strict mode (exact matching)
- Execute fuzzy mode (semantic similarity)
- Batch processing for efficiency
- Generate embeddings and LLM judge evaluations

**Key Interactions**:
- Uses OpenAI API for completions and embeddings
- Uses `ReportGenerator` for analysis
- Uses batch processing utilities
- Creates detailed evaluation reports

### 5. Domain Assessor

**Purpose**: Comprehensive domain-specific analysis

```python
# Location: decomp/assessment/domain_assessor.py
class DomainAssessor:
    """Comprehensive domain-specific assessment framework"""
```

**Responsibilities**:
- Instruction type breakdown analysis
- Domain consistency scoring
- Drift pattern identification
- Generate actionable recommendations

**Key Interactions**:
- Analyzes `Fingerprinter` results
- Uses utility functions for calculations
- Creates `DomainAnalysis` and `AssessmentResult`
- Provides detailed performance insights

## 📊 Data Flow Architecture

### Fingerprint Creation Flow

```mermaid
graph TD
    A[Domain Documents] --> B[Document Processing]
    B --> C[Chunking with SpaCy]
    C --> D[Domain Keyword Extraction]
    D --> E[Instruction Generation]
    E --> F[Multiple Instruction Types]
    F --> G[Baseline Model Testing]
    G --> H[Fingerprint Manifest]
    H --> I[Versioned Storage]

    subgraph "Instruction Types"
        F --> F1[Compression]
        F --> F2[Decompression]
        F --> F3[Q&A]
        F --> F4[Concept Explanation]
    end
```

### Cross-Model Testing Flow

```mermaid
graph TD
    A[Existing Fingerprint] --> B[Load Dataset]
    B --> C[Test Model Configuration]
    C --> D[Execute Test Modes]
    D --> E[Collect Results]
    E --> F[Calculate Metrics]
    F --> G[Generate Report]
    G --> H[Update Compatibility Matrix]

    subgraph "Test Modes"
        D --> D1[Strict Mode]
        D --> D2[Fuzzy Mode]
    end

    subgraph "Metrics"
        F --> F1[Compatibility Score]
        F --> F2[Error Patterns]
        F --> F3[Drift Analysis]
    end
```

## 🏛️ Design Principles

### 1. Separation of Concerns

Each component has a single, well-defined responsibility:

```python
# ✅ Good: Clear separation
class DatasetGenerator:
    """Only handles dataset generation"""

class Fingerprinter:
    """Only handles model evaluation"""

class WorkspaceManager:
    """Only handles storage operations"""

# ❌ Avoid: Mixed responsibilities
class MonolithicProcessor:
    """Handles everything - harder to test and maintain"""
```

### 2. Async-First Design

All I/O operations are asynchronous for better performance:

```python
# All major operations are async
async def create_domain_fingerprint(...):
async def run_compatibility_test(...):
async def generate_dataset(...):

# Batch processing for efficiency
results = await batch_process(
    items,
    process_func,
    batch_size=5
)
```

### 3. Type Safety

Comprehensive type hints for better developer experience:

```python
from typing import List, Dict, Optional, Any
from datetime import datetime

async def create_fingerprint(
    self,
    domain_name: str,
    document_paths: List[str],
    config: Dict[str, Any]
) -> str:
    """Fully typed method signature"""
```

### 4. Error Handling Strategy

Custom exceptions with clear error hierarchies:

```python
# Custom exception hierarchy
class DecompException(Exception):
    """Base exception"""

class FingerprintException(DecompException):
    """Fingerprinting errors"""

class DatasetException(DecompException):
    """Dataset generation errors"""

# Comprehensive error handling
try:
    results = await fingerprinter.strict_mode(dataset)
except FingerprintException as e:
    logger.error(f"Fingerprinting failed: {e}")
    # Handle gracefully
```

### 5. Configuration Management

Centralized, validated configuration:

```python
# Pydantic models for configuration
class Config(BaseModel):
    provider_url: str
    provider_model: str
    provider_api_key: str
    temperature: float = 0.0

    @validator('temperature')
    def validate_temperature(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Temperature must be 0.0-1.0')
        return v
```

## 🗄️ Data Model Architecture

### Core Data Models

Located in `decomp/models/`:

```python
# Fingerprint metadata and versioning
class FingerprintManifest(BaseModel):
    fingerprint_id: str
    domain_name: str
    current_version: str
    version_history: List[str]
    # ... full versioning support

# Model provenance tracking
class ModelProvenance(BaseModel):
    model_name: str
    provider: str
    generation_timestamp: datetime
    generation_params: Dict[str, Any]

# Test execution records
class CrossModelTestRun(BaseModel):
    test_id: str
    fingerprint_id: str
    test_model: ModelProvenance
    compatibility_score: float
    # ... comprehensive test data
```

### Workspace Structure

Physical storage organization:

```
fingerprint_root/
├── fp_domain_abc123/
│   ├── fingerprint_manifest.json
│   ├── raw_documents/
│   │   ├── v1.0.0/
│   │   ├── v2.0.0/
│   │   └── v2.1.0/
│   ├── processed/
│   ├── datasets/
│   ├── baselines/
│   └── metadata/
└── fp_domain_def456/
    └── ...

test_results_root/
├── test_runs/
├── compatibility_matrices/
└── temp_workspaces/
```

## 🔄 Component Interactions

### Fingerprint Creation Sequence

```python
# High-level orchestration
async def create_domain_fingerprint(self, ...):
    # 1. Process documents
    doc_version = await self._process_documents(...)

    # 2. Generate datasets
    dataset_gen = await self._generate_datasets(...)

    # 3. Create baselines
    baselines = await self._generate_baselines(...)

    # 4. Create manifest
    manifest = FingerprintManifest(...)

    # 5. Save everything
    await self._save_manifest(...)
```

### Cross-Model Testing Sequence

```python
async def run_compatibility_test(self, ...):
    # 1. Create isolated test workspace
    workspace = await self._create_test_workspace(...)

    # 2. Execute fingerprinting
    results = await self._execute_fingerprinting_tests(...)

    # 3. Calculate compatibility metrics
    metrics = await self._calculate_compatibility_metrics(...)

    # 4. Save results and update matrix
    await self._save_test_results(...)
    await self._update_compatibility_matrix(...)
```

## 🧪 Testing Architecture

### Test Organization

```
tests/
├── unit/              # Individual component tests
│   ├── test_fingerprinter.py
│   ├── test_dataset_generator.py
│   └── test_utils.py
├── integration/       # Cross-component tests
│   ├── test_fingerprint_creation.py
│   └── test_cross_model_testing.py
├── api/              # API interface tests
├── fixtures/         # Test data and fixtures
└── conftest.py       # Shared test configuration
```

### Mock Strategy

Comprehensive mocking for external dependencies:

```python
@pytest.fixture
async def mock_openai_client():
    with patch('decomp.core.fingerprint.openai.AsyncOpenAI') as mock:
        # Setup mock responses
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="test"))]
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock.return_value = mock_client
        yield mock_client
```

## 📈 Performance Considerations

### Async Processing

- All I/O operations are asynchronous
- Batch processing to optimize API calls
- Concurrent execution where possible

### Memory Management

- Streaming processing for large documents
- Cleanup of temporary workspaces
- Efficient embedding storage

### API Rate Limiting

- Configurable batch sizes
- Exponential backoff for rate limits
- Provider-specific optimizations

## 🔐 Security Considerations

### API Key Management

- No API keys in code or logs
- Environment variable configuration
- Secure configuration validation

### Data Privacy

- No sensitive data in logs
- Temporary workspace cleanup
- Configurable data retention

## 🚀 Extensibility Points

### Adding New Providers

```python
# Extend configuration models
class CustomProviderConfig(BaseModel):
    custom_endpoint: str
    custom_auth: str

# Implement provider-specific client
class CustomProvider:
    async def generate_completion(self, ...):
        # Custom implementation
```

### Adding New Instruction Types

```python
# Extend DatasetGenerator
class DatasetGenerator:
    async def _generate_custom_instruction_type(self, chunk: str):
        # Custom instruction generation logic
        pass
```

### Adding New Metrics

```python
# Extend DomainAssessor
class DomainAssessor:
    async def _calculate_custom_metric(self, results):
        # Custom analysis logic
        pass
```

## 🔄 Versioning Strategy

### Semantic Versioning

- **MAJOR**: Breaking API changes
- **MINOR**: New features, backward compatible
- **PATCH**: Bug fixes

### Migration Support

- Fingerprint format versioning
- Automatic migration utilities
- Backward compatibility validation

This architecture provides a solid foundation for domain-specific LLM evaluation while maintaining flexibility for future enhancements and extensions.