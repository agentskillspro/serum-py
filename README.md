# Decomp - LLM Regression Suite

A regression testing suite for Large Language Models (LLMs) to detect drift and measure consistency across versions using instruction datasets. Designed for external language model providers to easily align with their domain-specific requirements.

## Features

- **Regression Testing Suite**: Comprehensive testing framework for detecting LLM drift across versions
- **Strict Mode**: Direct matching with temperature 0 for precise comparisons
- **Fuzzy Mode**: Semantic matching using embeddings and LLM-as-a-judge for nuanced drift detection
- **Dataset Generation**: Automatically create instruction datasets from documents using SpaCy for chunking
- **Model Workspace**: Portable workspace structure with manifests and logs for reproducible testing
- **Raw Document Storage**: Automatic storage of source documents for full reproducibility
- **Compression/Decompression Testing**: Specialized instruction types for evaluating model capabilities
- **Async Python**: Fully asynchronous implementation for efficient processing
- **Configurable**: Flexible configuration for providers, models, and API keys
- **Domain Alignment**: Easy customization for external language model providers to align with their specific domains

## Installation

```bash
pip install decomp
```

## Sample Workspace

A sample workspace is provided in the `examples/sample_workspace` directory to help you get started with Decomp. This workspace includes:

- A sample technical documentation file
- A workspace manifest
- Instructions for using the CLI

To try it out, navigate to the sample workspace directory and follow the instructions in its README.

## CLI Usage

Decomp provides a comprehensive CLI for managing your regression testing workflow:

```bash
# Create a new workspace
decomp create-workspace --name my_model --workspace-path ./my_model_workspace

# Generate a dataset from documentation
decomp generate-dataset --workspace-path ./my_model_workspace \
  --document-path ./docs/manual.txt --dataset-name regression_v1 \
  --model gpt-3.5-turbo --api-key YOUR_API_KEY \
  --compression-prompt "Create a brief summary of this technical documentation" \
  --decompression-prompt "Expand this summary into a detailed explanation"

# Run strict mode regression testing
decomp run-test --workspace-path ./my_model_workspace \
  --dataset-name regression_v1 --mode strict \
  --model gpt-3.5-turbo --api-key YOUR_API_KEY \
  --provider-url https://api.openai.com/v1

# List datasets in workspace
decomp list-datasets --workspace-path ./my_model_workspace
```

## Python API

You can also use Decomp programmatically through its Python API:

```python
import asyncio
from decomp import Fingerprinter, DatasetGenerator, Config, DatasetConfig

# Create a workspace for your model regression testing
workspace_path = "./my_model_workspace"

# Configure the fingerprinting service for your domain
config = Config(
    provider_url="https://api.openai.com/v1",
    provider_model="gpt-3.5-turbo",
    provider_api_key="your-openai-api-key"
)

# Initialize the fingerprinter with workspace
fingerprinter = Fingerprinter(config, workspace_path)

# Configure dataset generation for regression testing
dataset_config = DatasetConfig(
    model="gpt-3.5-turbo",
    api_key="your-openai-api-key"
)

# Initialize the generator with workspace
generator = DatasetGenerator(dataset_config, workspace_path)

# Generate a regression dataset from documentation (automatically stores raw document)
async def generate_regression_dataset():
    dataset_name = await generator.create_dataset(
        "path/to/documentation.txt", 
        "regression_test_v1",
        compression_prompt="Create a brief summary of this technical documentation",
        decompression_prompt="Expand this summary into a detailed explanation"
    )
    print(f"Generated regression dataset: {dataset_name}")

# Run strict mode regression testing
async def run_strict_mode_regression():
    results = await fingerprinter.strict_mode("regression_test_v1")
    print(results["drift_report"])

# Run fuzzy mode regression testing
async def run_fuzzy_mode_regression():
    results = await fingerprinter.fuzzy_mode("regression_test_v1")
    print(results["drift_report"])

# Run the async functions
asyncio.run(generate_regression_dataset())
asyncio.run(run_strict_mode_regression())
asyncio.run(run_fuzzy_mode_regression())
```

## Model Workspace Structure

The model workspace provides a portable and reproducible environment for your regression testing:

```
my_model_workspace/
├── manifest.json              # Model manifest with metadata
├── docs/                      # Raw source documents
│   └── documentation.txt      # Stored source document for regression testing
├── datasets/
│   └── regression_test_v1/
│       ├── manifest.json      # Dataset manifest with generation details
│       └── instructions.json  # Generated instruction pairs (including compression/decompression)
└── logs/
    ├── run-uuid-1.json        # Log for dataset generation
    ├── run-uuid-2.json        # Log for regression testing run
    └── ...
```

## Configuration

### Fingerprinter Configuration

```python
from decomp import Config

config = Config(
    provider_url="https://api.openai.com/v1",  # API endpoint
    provider_model="gpt-3.5-turbo",            # Model to use
    provider_api_key="your-api-key",           # API key
    temperature=0.0,                           # Temperature (default 0.0)
    datasets=["my_dataset"],                   # Dataset names
    judge_model="gpt-4"                        # Model for LLM judge (optional)
)
```

### Dataset Generator Configuration

```python
from decomp import DatasetConfig

dataset_config = DatasetConfig(
    model="gpt-3.5-turbo",     # Model to use
    api_key="your-api-key",    # API key
    chunk_size=1000,           # Size of document chunks (default 1000)
    overlap=100                # Overlap between chunks (default 100)
)

# When generating datasets, you can also specify custom prompts for:
# - Compression tasks (default: "Summarize the following text")
# - Decompression tasks (default: "Expand on the following summary")
```

## Requirements

- Python 3.8+
- OpenAI API key
- SpaCy model (en_core_web_sm recommended)

## Installation of Dependencies

```bash
# Install the package
pip install decomp

# Install SpaCy model
python -m spacy download en_core_web_sm
```

## API Reference

### Fingerprinter

#### `__init__(config: Config, workspace_path: str)`
Initialize the fingerprinter with configuration and workspace path.

#### `strict_mode(dataset_name: str)`
Run strict mode fingerprinting with direct matching using temperature 0.

Returns:
- `matches`: List of match results
- `drift_report`: Detailed drift report

#### `fuzzy_mode(dataset_name: str)`
Run fuzzy mode fingerprinting with semantic matching using temperature 0.

Returns:
- `semantic_matches`: Instruction-response pairs
- `embeddings`: Generated embeddings
- `judge_results`: LLM judge evaluations
- `drift_report`: Detailed drift report

### DatasetGenerator

#### `__init__(config: DatasetConfig, workspace_path: str)`
Initialize the dataset generator with configuration and workspace path.

#### `create_dataset(document_path: str, dataset_name: str, compression_prompt: str = "Summarize the following text", decompression_prompt: str = "Expand on the following summary")`
Create instruction dataset from a document and save to workspace.
Compression and decompression prompts can be customized for domain-specific testing.
Automatically stores the raw document in the workspace's docs directory.

Returns:
- Name of the created dataset

### WorkspaceManager

#### `__init__(workspace_path: str)`
Initialize the workspace manager with workspace path.

#### `store_document(document_path: str, document_name: Optional[str] = None)`
Store a raw document in the workspace.

#### `create_dataset_manifest(name: str, generated_by: str, source_documents: List[str], generation_params: Dict[str, Any])`
Create a new dataset manifest.

#### `load_dataset_manifest(name: str)`
Load a dataset manifest.

#### `log_run(run_log: RunLog)`
Log a run (dataset generation or fingerprinting).

#### `get_run_log(run_id: str)`
Get a run log by ID.

## Error Handling

The library raises custom exceptions for error conditions:

- `FingerprintException`: For fingerprinting service errors
- `DatasetException`: For dataset generation errors

```python
from decomp import FingerprintException

try:
    results = await fingerprinter.strict_mode("nonexistent_dataset")
except FingerprintException as e:
    print(f"Fingerprinting error: {e}")
```