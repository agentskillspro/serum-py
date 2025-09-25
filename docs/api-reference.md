# API Reference

Complete Python API documentation for Decomp.

## Core Classes

### DomainFingerprintManager

Manages domain fingerprint creation, versioning, and updates.

```python
from decomp.fingerprint import DomainFingerprintManager
```

#### `__init__(fingerprint_root: str)`

Initialize fingerprint manager.

**Parameters:**
- `fingerprint_root` (str): Root directory for all fingerprints

**Example:**
```python
manager = DomainFingerprintManager("./fingerprints")
```

#### `create_domain_fingerprint(...) -> str`

Create a new domain fingerprint with full versioning.

```python
async def create_domain_fingerprint(
    self,
    domain_name: str,
    domain_type: str,
    document_paths: List[str],
    generator_config: Dict[str, Any],
    baseline_models: List[Dict[str, Any]],
    initial_version: str = "1.0.0"
) -> str
```

**Parameters:**
- `domain_name` (str): Name of the domain
- `domain_type` (str): Type of domain (technical, legal, medical, etc.)
- `document_paths` (List[str]): Paths to source documents
- `generator_config` (Dict): Configuration for dataset generation
- `baseline_models` (List[Dict]): List of models to generate baseline responses
- `initial_version` (str): Starting version (default: "1.0.0")

**Returns:**
- `str`: Fingerprint ID

**Example:**
```python
fingerprint_id = await manager.create_domain_fingerprint(
    domain_name="Legal Contracts",
    domain_type="legal",
    document_paths=["contract1.pdf", "contract2.pdf"],
    generator_config={
        "model": "gpt-4",
        "api_key": "your-key",
        "chunk_size": 1000,
        "overlap": 100
    },
    baseline_models=[
        {
            "provider_model": "gpt-4",
            "provider_api_key": "your-key",
            "provider_url": "https://api.openai.com/v1"
        }
    ]
)
```

#### `update_fingerprint(...) -> str`

Update an existing fingerprint with new version.

```python
async def update_fingerprint(
    self,
    fingerprint_id: str,
    update_type: VersionType,
    new_documents: Optional[List[str]] = None,
    removed_documents: Optional[List[str]] = None,
    regenerate_datasets: bool = False,
    update_description: str = ""
) -> str
```

**Parameters:**
- `fingerprint_id` (str): ID of fingerprint to update
- `update_type` (VersionType): MAJOR, MINOR, or PATCH
- `new_documents` (Optional[List[str]]): New documents to add
- `removed_documents` (Optional[List[str]]): Documents to remove
- `regenerate_datasets` (bool): Whether to regenerate instruction datasets
- `update_description` (str): Description of changes

**Returns:**
- `str`: New version string

**Example:**
```python
from decomp.models.fingerprint import VersionType

new_version = await manager.update_fingerprint(
    fingerprint_id="fp_legal_abc123",
    update_type=VersionType.MINOR,
    new_documents=["contract3.pdf"],
    regenerate_datasets=True,
    update_description="Added employment contracts"
)
```

#### `get_fingerprint_info(fingerprint_id: str) -> Dict[str, Any]`

Get comprehensive fingerprint information.

**Parameters:**
- `fingerprint_id` (str): Fingerprint ID

**Returns:**
- `Dict[str, Any]`: Fingerprint information

**Example:**
```python
info = await manager.get_fingerprint_info("fp_legal_abc123")
print(f"Domain: {info['domain_name']}")
print(f"Version: {info['current_version']}")
print(f"Keywords: {info['domain_keywords']}")
```

#### `list_fingerprints() -> List[Dict[str, Any]]`

List all available fingerprints.

**Returns:**
- `List[Dict[str, Any]]`: List of fingerprint information

**Example:**
```python
fingerprints = await manager.list_fingerprints()
for fp in fingerprints:
    print(f"{fp['domain_name']} v{fp['current_version']}")
```

---

### CrossModelTester

Handles cross-model compatibility testing against domain fingerprints.

```python
from decomp.fingerprint import CrossModelTester
```

#### `__init__(fingerprint_root: str, test_results_root: str)`

Initialize cross-model tester.

**Parameters:**
- `fingerprint_root` (str): Root directory containing fingerprints
- `test_results_root` (str): Root directory for test results

**Example:**
```python
tester = CrossModelTester("./fingerprints", "./test_results")
```

#### `run_compatibility_test(...) -> str`

Run compatibility test for a model against a specific fingerprint version.

```python
async def run_compatibility_test(
    self,
    fingerprint_id: str,
    fingerprint_version: str,
    test_model_config: Dict[str, Any],
    test_modes: List[str] = ["strict", "fuzzy"],
    sample_size: Optional[int] = None,
    baseline_model: Optional[str] = None
) -> str
```

**Parameters:**
- `fingerprint_id` (str): ID of the fingerprint to test against
- `fingerprint_version` (str): Version of fingerprint to use
- `test_model_config` (Dict): Configuration for the model to test
- `test_modes` (List[str]): Which evaluation modes to run
- `sample_size` (Optional[int]): If specified, test only a subset of instructions
- `baseline_model` (Optional[str]): Baseline model to compare against

**Returns:**
- `str`: Test run ID

**Example:**
```python
test_id = await tester.run_compatibility_test(
    fingerprint_id="fp_legal_abc123",
    fingerprint_version="2.1.0",
    test_model_config={
        "provider_model": "claude-3-sonnet",
        "provider_api_key": "your-anthropic-key",
        "provider_url": "https://api.anthropic.com",
        "temperature": 0.0
    },
    test_modes=["strict", "fuzzy"],
    baseline_model="gpt-4"
)
```

#### `get_test_results(test_id: str) -> Dict[str, Any]`

Get results for a specific test run.

**Parameters:**
- `test_id` (str): Test run ID

**Returns:**
- `Dict[str, Any]`: Test results

**Example:**
```python
results = await tester.get_test_results("test_abc123")
print(f"Compatibility: {results['compatibility_score']:.3f}")
```

#### `generate_compatibility_report(fingerprint_id: str, fingerprint_version: Optional[str] = None) -> Dict[str, Any]`

Generate comprehensive compatibility report for a fingerprint.

**Parameters:**
- `fingerprint_id` (str): Fingerprint ID
- `fingerprint_version` (Optional[str]): Specific version to analyze

**Returns:**
- `Dict[str, Any]`: Comprehensive report

**Example:**
```python
report = await tester.generate_compatibility_report("fp_legal_abc123")
print(f"Best Model: {report['summary']['best_performing_model']}")
for rec in report['recommendations']:
    print(f"💡 {rec}")
```

---

### DatasetGenerator

Generates instruction datasets from documents.

```python
from decomp import DatasetGenerator, DatasetConfig
```

#### `__init__(config: DatasetConfig, workspace_path: str)`

Initialize dataset generator.

**Parameters:**
- `config` (DatasetConfig): Configuration for dataset generation
- `workspace_path` (str): Path to workspace

**Example:**
```python
config = DatasetConfig(
    model="gpt-4",
    api_key="your-key",
    chunk_size=1000,
    overlap=100
)
generator = DatasetGenerator(config, "./workspace")
```

#### `create_dataset(...) -> str`

Create instruction dataset from a document.

```python
async def create_dataset(
    self,
    document_path: str,
    dataset_name: str,
    compression_prompt: str = "Summarize the following text",
    decompression_prompt: str = "Expand on the following summary",
    include_domain_specific: bool = True,
    domain_type: str = "general"
) -> str
```

**Parameters:**
- `document_path` (str): Path to source document
- `dataset_name` (str): Name for the new dataset
- `compression_prompt` (str): Prompt for compression tasks
- `decompression_prompt` (str): Prompt for decompression tasks
- `include_domain_specific` (bool): Whether to include additional instruction types
- `domain_type` (str): Domain type for specialized instructions

**Returns:**
- `str`: Dataset name

**Example:**
```python
dataset_name = await generator.create_dataset(
    document_path="technical_doc.pdf",
    dataset_name="tech_v1",
    compression_prompt="Create a concise technical summary",
    decompression_prompt="Expand into detailed technical explanation",
    include_domain_specific=True,
    domain_type="technical"
)
```

---

### Fingerprinter

Core fingerprinting service with strict and fuzzy modes.

```python
from decomp import Fingerprinter, Config
```

#### `__init__(config: Config, workspace_path: str)`

Initialize fingerprinter.

**Parameters:**
- `config` (Config): Configuration with provider details
- `workspace_path` (str): Path to workspace

**Example:**
```python
config = Config(
    provider_url="https://api.openai.com/v1",
    provider_model="gpt-4",
    provider_api_key="your-key",
    temperature=0.0
)
fingerprinter = Fingerprinter(config, "./workspace")
```

#### `strict_mode(dataset_name: str) -> Dict[str, Any]`

Run strict mode fingerprinting with direct matching.

**Parameters:**
- `dataset_name` (str): Name of dataset to test

**Returns:**
- `Dict[str, Any]`: Results with matches and drift report

**Example:**
```python
results = await fingerprinter.strict_mode("tech_v1")
accuracy = results["drift_report"]["summary"]["accuracy"]
```

#### `fuzzy_mode(dataset_name: str) -> Dict[str, Any]`

Run fuzzy mode fingerprinting with semantic matching.

**Parameters:**
- `dataset_name` (str): Name of dataset to test

**Returns:**
- `Dict[str, Any]`: Results with semantic matches and analysis

**Example:**
```python
results = await fingerprinter.fuzzy_mode("tech_v1")
similarity = results["drift_report"]["summary"]["average_semantic_similarity"]
```

---

## Configuration Classes

### Config

Configuration for fingerprinting service.

```python
from decomp import Config

config = Config(
    provider_url="https://api.openai.com/v1",
    provider_model="gpt-4",
    provider_api_key="your-key",
    temperature=0.0,
    judge_model="gpt-4"  # Optional LLM judge
)
```

**Attributes:**
- `provider_url` (str): API endpoint URL
- `provider_model` (str): Model name
- `provider_api_key` (str): API key
- `temperature` (float): Temperature (0.0-1.0, default 0.0)
- `datasets` (List[str]): Dataset names (optional)
- `judge_model` (Optional[str]): Model for LLM judge (optional)

### DatasetConfig

Configuration for dataset generation.

```python
from decomp import DatasetConfig

config = DatasetConfig(
    model="gpt-4",
    api_key="your-key",
    chunk_size=1000,
    overlap=100
)
```

**Attributes:**
- `model` (str): Model to use for generation
- `api_key` (str): API key
- `chunk_size` (int): Size of document chunks (default 1000)
- `overlap` (int): Overlap between chunks (default 100)

---

## Utility Functions

### Semantic Analysis

```python
from decomp import (
    cosine_similarity,
    calculate_semantic_consistency,
    extract_numeric_score,
    identify_domain_keywords
)

# Calculate similarity between embeddings
similarity = cosine_similarity([0.1, 0.2, 0.3], [0.15, 0.25, 0.35])

# Calculate consistency across multiple embeddings
consistency = calculate_semantic_consistency([
    [0.1, 0.2, 0.3],
    [0.15, 0.25, 0.35],
    [0.12, 0.22, 0.32]
])

# Extract numeric score from text
score = extract_numeric_score("The quality score is 8.5 out of 10")

# Identify domain keywords
keywords = identify_domain_keywords(
    "Technical documentation about API authentication and OAuth",
    top_k=5
)
```

---

## Model Classes

### Model Provenance

```python
from decomp.models.fingerprint import ModelProvenance

provenance = ModelProvenance(
    model_name="gpt-4",
    provider="openai",
    temperature=0.0,
    generation_timestamp=datetime.now(),
    generation_params={"max_tokens": 1000}
)
```

### Version Types

```python
from decomp.models.fingerprint import VersionType

# Version increment types
VersionType.MAJOR    # Breaking changes
VersionType.MINOR    # New features, backward compatible
VersionType.PATCH    # Bug fixes
```

---

## Exception Handling

### Custom Exceptions

```python
from decomp.core.fingerprint import FingerprintException
from decomp.dataset.generator import DatasetException

try:
    results = await fingerprinter.strict_mode("dataset_name")
except FingerprintException as e:
    print(f"Fingerprinting error: {e}")
except DatasetException as e:
    print(f"Dataset error: {e}")
```

---

## Async Context Management

All main operations are async. Use proper async context:

```python
import asyncio

async def main():
    manager = DomainFingerprintManager("./fingerprints")

    # All operations are awaitable
    fingerprint_id = await manager.create_domain_fingerprint(...)
    info = await manager.get_fingerprint_info(fingerprint_id)

    tester = CrossModelTester("./fingerprints", "./test_results")
    test_id = await tester.run_compatibility_test(...)

# Run async code
asyncio.run(main())
```

---

## Complete Usage Example

```python
import asyncio
from decomp.fingerprint import DomainFingerprintManager, CrossModelTester
from decomp.models.fingerprint import VersionType

async def complete_example():
    # Initialize managers
    fp_manager = DomainFingerprintManager("./fingerprints")
    tester = CrossModelTester("./fingerprints", "./test_results")

    # Create fingerprint
    fp_id = await fp_manager.create_domain_fingerprint(
        domain_name="Technical Documentation",
        domain_type="technical",
        document_paths=["docs/api.md", "docs/guide.md"],
        generator_config={
            "model": "gpt-4",
            "api_key": "your-key"
        },
        baseline_models=[{
            "provider_model": "gpt-4",
            "provider_api_key": "your-key",
            "provider_url": "https://api.openai.com/v1"
        }]
    )

    # Update fingerprint
    new_version = await fp_manager.update_fingerprint(
        fingerprint_id=fp_id,
        update_type=VersionType.MINOR,
        new_documents=["docs/advanced.md"],
        regenerate_datasets=True
    )

    # Test model compatibility
    test_id = await tester.run_compatibility_test(
        fingerprint_id=fp_id,
        fingerprint_version=new_version,
        test_model_config={
            "provider_model": "claude-3-sonnet",
            "provider_api_key": "your-anthropic-key"
        }
    )

    # Generate report
    report = await tester.generate_compatibility_report(fp_id)

    return {
        "fingerprint_id": fp_id,
        "version": new_version,
        "test_id": test_id,
        "compatibility": report["summary"]["average_compatibility"]
    }

# Run example
result = asyncio.run(complete_example())
print(f"✅ Fingerprint: {result['fingerprint_id']}")
print(f"📊 Compatibility: {result['compatibility']:.3f}")
```