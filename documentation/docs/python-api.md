# Python API Reference

Complete reference for using Decomp programmatically.

---

## Core Classes

### DomainFingerprintManager

The primary class for creating and managing behavioral fingerprints.

```python
from decomp.fingerprint import DomainFingerprintManager
```

#### Constructor

```python
manager = DomainFingerprintManager(fingerprint_root: str)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `fingerprint_root` | str | Directory for storing fingerprints |

#### Methods

##### create_domain_fingerprint

Create a new behavioral fingerprint from documents.

```python
async def create_domain_fingerprint(
    domain_name: str,
    domain_type: str,
    document_paths: List[str],
    generator_config: Dict[str, Any],
    baseline_models: Optional[List[Dict]] = None,
    initial_version: str = "1.0.0"
) -> str
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `domain_name` | str | Human-readable name |
| `domain_type` | str | Domain category (legal, medical, etc.) |
| `document_paths` | List[str] | Paths to source documents |
| `generator_config` | Dict | Configuration for generation |
| `baseline_models` | List[Dict] | Models for baseline generation |
| `initial_version` | str | Starting version (default: 1.0.0) |

**Returns:** Fingerprint ID (str)

**Example:**

```python
fingerprint_id = await manager.create_domain_fingerprint(
    domain_name="Legal Contracts",
    domain_type="legal",
    document_paths=["contract1.pdf", "contract2.txt"],
    generator_config={
        "model": "gpt-4",
        "api_key": os.environ["OPENAI_API_KEY"],
        "chunk_size": 1200,
        "overlap": 150
    },
    baseline_models=[{
        "provider_model": "gpt-4",
        "provider_api_key": os.environ["OPENAI_API_KEY"],
        "provider_url": "https://api.openai.com/v1"
    }],
    initial_version="1.0.0"
)
```

---

##### update_fingerprint

Update an existing fingerprint with new documents or improvements.

```python
async def update_fingerprint(
    fingerprint_id: str,
    update_type: VersionType,
    new_documents: Optional[List[str]] = None,
    regenerate_datasets: bool = False,
    update_description: str = ""
) -> str
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `fingerprint_id` | str | ID of fingerprint to update |
| `update_type` | VersionType | MAJOR, MINOR, or PATCH |
| `new_documents` | List[str] | New documents to add |
| `regenerate_datasets` | bool | Regenerate evaluation scenarios |
| `update_description` | str | Description of changes |

**Returns:** New version string

**Example:**

```python
from decomp.models.fingerprint import VersionType

new_version = await manager.update_fingerprint(
    fingerprint_id="fp_legal_contracts_abc123",
    update_type=VersionType.MINOR,
    new_documents=["new_contract.pdf"],
    regenerate_datasets=True,
    update_description="Added NDA templates"
)
# Returns: "1.1.0"
```

---

##### get_fingerprint_info

Retrieve fingerprint metadata.

```python
async def get_fingerprint_info(
    fingerprint_id: str,
    version: Optional[str] = None
) -> FingerprintManifest
```

**Returns:** `FingerprintManifest` object

---

##### list_fingerprints

List all fingerprints in the root directory.

```python
async def list_fingerprints() -> List[FingerprintManifest]
```

---

### CrossModelTester

Run behavioral alignment evaluations against fingerprints.

```python
from decomp.fingerprint import CrossModelTester
```

#### Constructor

```python
tester = CrossModelTester(
    fingerprint_root: str,
    test_results_root: str
)
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `fingerprint_root` | str | Directory containing fingerprints |
| `test_results_root` | str | Directory for storing results |

#### Methods

##### run_compatibility_test

Evaluate a model against a fingerprint.

```python
async def run_compatibility_test(
    fingerprint_id: str,
    fingerprint_version: str,
    test_model_config: Dict[str, Any],
    test_modes: List[str] = ["fuzzy"],
    baseline_model: Optional[str] = None,
    sample_size: Optional[int] = None
) -> str
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `fingerprint_id` | str | ID of fingerprint to test against |
| `fingerprint_version` | str | Version of fingerprint |
| `test_model_config` | Dict | Configuration for test model |
| `test_modes` | List[str] | Evaluation modes (strict, fuzzy) |
| `baseline_model` | str | Baseline model for comparison |
| `sample_size` | int | Limit number of scenarios |

**Returns:** Test ID (str)

**Example:**

```python
test_id = await tester.run_compatibility_test(
    fingerprint_id="fp_legal_contracts_abc123",
    fingerprint_version="1.0.0",
    test_model_config={
        "provider_model": "claude-3-opus",
        "provider_api_key": os.environ["ANTHROPIC_API_KEY"],
        "provider_url": "https://api.anthropic.com"
    },
    test_modes=["strict", "fuzzy"],
    baseline_model="gpt-4"
)
```

---

##### get_test_results

Retrieve results from a test run.

```python
async def get_test_results(test_id: str) -> CrossModelTestRun
```

**Returns:** `CrossModelTestRun` object with:

- `compatibility_score`: Overall alignment score (0-1)
- `drift_metrics`: Detailed drift analysis
- `error_patterns`: Identified issues
- `responses`: Model responses to each scenario

---

##### generate_compatibility_report

Generate a detailed report.

```python
async def generate_compatibility_report(
    test_id: str,
    format: str = "text"
) -> str
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `test_id` | str | ID of test run |
| `format` | str | Output format: text, json, html |

---

### Fingerprinter

Low-level evaluation engine.

```python
from decomp.core import Fingerprinter
```

#### Constructor

```python
fingerprinter = Fingerprinter(config: Config)
```

#### Methods

##### fingerprint_strict

Exact matching evaluation.

```python
async def fingerprint_strict(
    dataset: List[Dict],
    model: str,
    api_key: str,
    provider_url: Optional[str] = None
) -> Dict[str, Any]
```

**Returns:** Evaluation results with exact match scores.

---

##### fingerprint_fuzzy

Semantic similarity evaluation.

```python
async def fingerprint_fuzzy(
    dataset: List[Dict],
    model: str,
    api_key: str,
    provider_url: Optional[str] = None,
    embedding_type: str = "sentence-transformers"
) -> Dict[str, Any]
```

**Returns:** Evaluation results with:

- Semantic similarity scores
- LLM judge evaluations
- Consistency metrics

---

### DatasetGenerator

Generate evaluation scenarios from documents.

```python
from decomp.dataset import DatasetGenerator
```

#### Constructor

```python
generator = DatasetGenerator(config: DatasetConfig)
```

#### Methods

##### generate_from_documents

Create evaluation dataset from documents.

```python
async def generate_from_documents(
    document_paths: List[str],
    model: str,
    api_key: str,
    output_path: str
) -> str
```

**Returns:** Path to generated dataset.

---

### DomainAssessor

Analyze evaluation results and generate recommendations.

```python
from decomp.assessment import DomainAssessor
```

#### Methods

##### assess

Perform comprehensive behavioral analysis.

```python
async def assess(
    test_results: CrossModelTestRun,
    fingerprint: FingerprintManifest
) -> AssessmentReport
```

**Returns:** `AssessmentReport` with:

- Overall alignment score
- Breakdown by evaluation type
- Identified drift patterns
- Actionable recommendations

---

## Data Models

### FingerprintManifest

Main fingerprint metadata.

```python
from decomp.models.fingerprint import FingerprintManifest

class FingerprintManifest(BaseModel):
    fingerprint_id: str
    domain_name: str
    domain_type: str
    current_version: str
    version_history: List[str]
    created_at: datetime
    updated_at: datetime
    document_count: int
    dataset_types: List[str]
    baseline_models: List[str]
    domain_keywords: List[str]
```

---

### CrossModelTestRun

Test execution results.

```python
from decomp.models.fingerprint import CrossModelTestRun

class CrossModelTestRun(BaseModel):
    test_id: str
    fingerprint_id: str
    fingerprint_version: str
    test_model: ModelProvenance
    compatibility_score: float
    drift_metrics: Dict[str, Any]
    error_patterns: List[str]
    responses: List[Dict]
    created_at: datetime
```

---

### ModelProvenance

Model audit trail.

```python
from decomp.models.fingerprint import ModelProvenance

class ModelProvenance(BaseModel):
    model_name: str
    provider: str
    generation_timestamp: datetime
    generation_params: Dict[str, Any]
```

---

### VersionType

Semantic versioning types.

```python
from decomp.models.fingerprint import VersionType

class VersionType(Enum):
    MAJOR = "major"  # Breaking changes
    MINOR = "minor"  # New documents, backward compatible
    PATCH = "patch"  # Bug fixes, improvements
```

---

## Utility Functions

### decomp.utils.helpers

```python
from decomp.utils.helpers import (
    cosine_similarity,
    calculate_semantic_consistency,
    extract_numeric_score,
    identify_domain_keywords,
    format_report
)
```

#### cosine_similarity

Calculate similarity between two vectors.

```python
def cosine_similarity(vec1: List[float], vec2: List[float]) -> float
```

---

#### calculate_semantic_consistency

Score response consistency.

```python
def calculate_semantic_consistency(
    responses: List[str],
    embeddings: List[List[float]]
) -> float
```

---

#### identify_domain_keywords

Extract domain-specific terms.

```python
def identify_domain_keywords(
    text: str,
    top_k: int = 20
) -> List[str]
```

---

## Configuration

### Config

Main configuration class.

```python
from decomp.config import Config

config = Config(
    model="gpt-4",
    api_key="...",
    provider_url="https://api.openai.com/v1",
    batch_size=10,
    temperature=0.7,
    max_tokens=1000
)
```

### DatasetConfig

Dataset generation settings.

```python
from decomp.config import DatasetConfig

config = DatasetConfig(
    chunk_size=1200,
    overlap=150,
    min_chunk_size=100,
    max_chunks_per_doc=50
)
```

---

## Complete Example

```python
import asyncio
import os
from decomp.fingerprint import DomainFingerprintManager, CrossModelTester
from decomp.models.fingerprint import VersionType

async def main():
    # Initialize managers
    manager = DomainFingerprintManager("./fingerprints")
    tester = CrossModelTester("./fingerprints", "./results")

    # Create a fingerprint
    fingerprint_id = await manager.create_domain_fingerprint(
        domain_name="Medical Terminology",
        domain_type="medical",
        document_paths=["./medical-docs/guidelines.pdf"],
        generator_config={
            "model": "gpt-4",
            "api_key": os.environ["OPENAI_API_KEY"],
            "chunk_size": 1000
        },
        baseline_models=[{
            "provider_model": "gpt-4",
            "provider_api_key": os.environ["OPENAI_API_KEY"],
            "provider_url": "https://api.openai.com/v1"
        }]
    )

    print(f"Created fingerprint: {fingerprint_id}")

    # Evaluate a different model
    test_id = await tester.run_compatibility_test(
        fingerprint_id=fingerprint_id,
        fingerprint_version="1.0.0",
        test_model_config={
            "provider_model": "claude-3-sonnet",
            "provider_api_key": os.environ["ANTHROPIC_API_KEY"],
            "provider_url": "https://api.anthropic.com"
        },
        test_modes=["fuzzy"]
    )

    # Get results
    results = await tester.get_test_results(test_id)
    print(f"Alignment score: {results.compatibility_score:.2%}")

    # Generate report
    report = await tester.generate_compatibility_report(test_id)
    print(report)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Async Considerations

All I/O operations in Decomp are asynchronous. Always use `await` when calling API methods:

```python
# Correct
result = await manager.create_domain_fingerprint(...)

# Incorrect - will return a coroutine, not the result
result = manager.create_domain_fingerprint(...)
```

For synchronous contexts, use `asyncio.run()`:

```python
import asyncio

def sync_function():
    result = asyncio.run(async_operation())
    return result
```
