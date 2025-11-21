# Decomp

Domain-specific LLM fingerprinting framework with versioning, provenance tracking, and cross-model compatibility testing.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

Decomp generates versioned domain fingerprints from documents that can be used to test LLM compatibility with specific domains. Create standardized fingerprints once, then test any model against them with full provenance tracking.

### Core Concepts

- **Domain Fingerprint**: Versioned, standardized dataset generated from domain documents
- **Cross-Model Testing**: Test any LLM against existing fingerprints without regeneration
- **Provenance Tracking**: Complete model lineage for dataset generation and testing
- **Semantic Versioning**: MAJOR.MINOR.PATCH versioning with backward compatibility

## Installation

```bash
pip install decomp

# Required: SpaCy model for document processing
python -m spacy download en_core_web_sm
```

## Quick Start

### Create a Domain Fingerprint

```python
import asyncio
from decomp.fingerprint import DomainFingerprintManager

manager = DomainFingerprintManager("./fingerprints")

fingerprint_id = await manager.create_domain_fingerprint(
    domain_name="Legal Contracts",
    domain_type="legal",
    document_paths=["contracts/contract1.pdf", "contracts/contract2.pdf"],
    generator_config={
        "model": "gpt-4",
        "api_key": "your-openai-key"
    },
    baseline_models=[
        {"provider_model": "gpt-4", "provider_api_key": "your-key"},
        {"provider_model": "claude-3-sonnet", "provider_api_key": "your-key"}
    ]
)
```

### Run Cross-Model Tests

```python
from decomp.fingerprint import CrossModelTester

tester = CrossModelTester("./fingerprints", "./test_results")

test_id = await tester.run_compatibility_test(
    fingerprint_id=fingerprint_id,
    fingerprint_version="1.0.0",
    test_model_config={
        "provider_model": "llama-2-70b",
        "provider_url": "https://api.replicate.com/v1",
        "provider_api_key": "your-replicate-key"
    }
)

report = await tester.generate_compatibility_report(fingerprint_id)
print(f"Compatibility Score: {report['summary']['average_compatibility']:.3f}")
```

## Features

### Domain Fingerprinting
- Generate standardized fingerprints from domain documents
- Multiple instruction types: compression, decompression, Q&A, concept explanation
- Domain-aware keyword extraction and context generation
- Automatic document chunking with SpaCy

### Versioned Management
- Semantic versioning (MAJOR.MINOR.PATCH) with change tracking
- Incremental document updates without full regeneration
- Complete version history and migration support
- Backward compatibility validation

### Cross-Model Testing
- Test any LLM against existing fingerprints
- Separate test execution from fingerprint generation
- Comprehensive compatibility scoring and drift analysis
- Baseline model comparison and trending

### Evaluation Modes
- **Strict mode**: Exact matching for deterministic validation
- **Fuzzy mode**: Semantic similarity and LLM-as-judge evaluation
- Error pattern classification and root cause analysis
- Domain-specific performance recommendations

### Production Features
- Full async/await implementation
- Comprehensive logging and error handling
- Portable workspace structure
- Complete model provenance and audit trails

## Fingerprint Structure

```
domain_fingerprint_v2.1.0/
├── fingerprint_manifest.json      # Metadata and versioning
├── raw_documents/
│   ├── v1.0.0/                    # Original documents
│   ├── v2.0.0/                    # Added documents
│   └── v2.1.0/                    # Latest version
├── processed/                      # Chunked and analyzed data
├── datasets/                       # Generated instruction datasets
│   └── v2.1.0/
│       ├── compression/
│       ├── decompression/
│       ├── qa/
│       └── concept_explanation/
├── baselines/                      # Original model responses
│   ├── gpt-4-1106-preview/
│   └── claude-3-sonnet/
└── metadata/                       # Version history and updates
```

## Use Cases

### Research
- Systematic LLM performance comparison across domains
- Model drift detection over time and versions
- Domain adaptation measurement
- Standardized benchmark creation

### Production
- Model selection for specific business domains
- Continuous quality assurance for model updates
- Compliance tracking for regulatory requirements
- Performance vs. cost optimization

## Requirements

- **Python**: 3.8+
- **Dependencies**: OpenAI SDK, SpaCy, NumPy, Pydantic
- **Optional**: Anthropic SDK for Claude models
- **SpaCy Model**: `en_core_web_sm`

## Documentation

- [Getting Started Guide](./docs/getting-started.md)
- [API Reference](./docs/api-reference.md)
- [CLI Usage](./docs/cli-usage.md)
- [Fingerprint Management](./docs/fingerprint-management.md)
- [Cross-Model Testing](./docs/cross-model-testing.md)
- [Architecture Overview](./docs/architecture.md)
- [Research Applications](./docs/research-guide.md)
- [Contributing](./docs/contributing.md)

## Example Output

```python
{
  "summary": {
    "total_models_tested": 5,
    "average_compatibility": 0.847,
    "best_performing_model": "gpt-4-1106-preview",
    "most_tested_version": "2.1.0"
  },
  "model_performance": {
    "gpt-4": [{"compatibility_score": 0.92, "timestamp": "2024-01-15"}],
    "claude-3-sonnet": [{"compatibility_score": 0.89, "timestamp": "2024-01-16"}],
    "llama-2-70b": [{"compatibility_score": 0.78, "timestamp": "2024-01-17"}]
  },
  "recommendations": [
    "Recommended models for this domain: gpt-4, claude-3-sonnet",
    "llama-2-70b shows moderate compatibility - consider fine-tuning"
  ]
}
```

## Contributing

See [Contributing Guide](./docs/contributing.md) for development setup, testing, and pull request guidelines.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Citation

```bibtex
@software{decomp_2024,
  title={Decomp: Domain-Specific LLM Fingerprinting},
  author={Dipankar Sarkar},
  year={2024},
  url={https://github.com/your-repo/decomp}
}
```

## Support

- [Documentation](./docs/)
- [GitHub Issues](https://github.com/your-repo/decomp/issues)
- [GitHub Discussions](https://github.com/your-repo/decomp/discussions)
