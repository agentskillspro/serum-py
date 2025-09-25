# Decomp - Domain-Specific LLM Fingerprinting

**Production-ready domain fingerprinting system for Large Language Models with comprehensive versioning, model provenance tracking, and cross-model compatibility testing.**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Documentation](https://img.shields.io/badge/docs-available-brightgreen.svg)](./docs/)

## 🎯 Overview

Decomp creates **versioned domain fingerprints** from documents that can be used to test any LLM's compatibility with specific domains. Generate standardized, portable fingerprints once and test unlimited models against them with full provenance tracking.

### Key Concepts

- **Domain Fingerprint**: A versioned, standardized dataset generated from domain documents
- **Cross-Model Testing**: Test any LLM against existing fingerprints without regeneration
- **Provenance Tracking**: Complete model lineage for dataset generation and testing
- **Semantic Versioning**: MAJOR.MINOR.PATCH versioning with backward compatibility

## 🚀 Quick Start

### Installation

```bash
pip install decomp

# Install SpaCy model for document processing
python -m spacy download en_core_web_sm
```

### Create Your First Domain Fingerprint

```python
import asyncio
from decomp.fingerprint import DomainFingerprintManager

# Initialize fingerprint manager
manager = DomainFingerprintManager("./fingerprints")

# Create domain fingerprint from documents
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

print(f"Created fingerprint: {fingerprint_id}")
```

### Test Any Model Against the Fingerprint

```python
from decomp.fingerprint import CrossModelTester

# Initialize cross-model tester
tester = CrossModelTester("./fingerprints", "./test_results")

# Test a new model against the fingerprint
test_id = await tester.run_compatibility_test(
    fingerprint_id=fingerprint_id,
    fingerprint_version="1.0.0",
    test_model_config={
        "provider_model": "llama-2-70b",
        "provider_url": "https://api.replicate.com/v1",
        "provider_api_key": "your-replicate-key"
    }
)

# Get comprehensive compatibility report
report = await tester.generate_compatibility_report(fingerprint_id)
print(f"Compatibility Score: {report['summary']['average_compatibility']:.3f}")
```

## 📋 Features

### 🏗️ **Domain Fingerprinting**
- Generate standardized fingerprints from domain documents
- Multiple instruction types: compression, decompression, Q&A, concept explanation
- Domain-aware keyword extraction and context generation
- Automatic document chunking with SpaCy

### 📊 **Versioned Management**
- Semantic versioning (MAJOR.MINOR.PATCH) with change tracking
- Incremental document updates without full regeneration
- Complete version history and migration support
- Backward compatibility validation

### 🔬 **Cross-Model Testing**
- Test any LLM against existing fingerprints
- Separate test execution from fingerprint generation
- Comprehensive compatibility scoring and drift analysis
- Baseline model comparison and trending

### 📈 **Advanced Analytics**
- Strict mode: Exact matching for deterministic validation
- Fuzzy mode: Semantic similarity and LLM-as-a-judge evaluation
- Error pattern classification and root cause analysis
- Domain-specific performance recommendations

### 🛠️ **Production Ready**
- Full async/await implementation for scalability
- Comprehensive logging and error handling
- Portable workspace structure for team collaboration
- Complete model provenance and audit trails

## 📁 Fingerprint Structure

```
domain_fingerprint_v2.1.0/
├── fingerprint_manifest.json      # Core metadata + versioning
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

## 🎯 Use Cases

### Research & Development
- **Model Evaluation**: Systematically compare LLM performance across domains
- **Drift Detection**: Monitor model degradation over time and versions
- **Domain Adaptation**: Measure how well models adapt to specific domains
- **Benchmark Creation**: Create standardized evaluation datasets

### Enterprise & Production
- **Model Selection**: Choose optimal models for specific business domains
- **Quality Assurance**: Continuous testing of model updates and changes
- **Compliance**: Track model behavior for regulatory requirements
- **Cost Optimization**: Compare model performance vs. cost trade-offs

## 📚 Documentation

- **[Getting Started Guide](./docs/getting-started.md)** - Detailed setup and first steps
- **[API Reference](./docs/api-reference.md)** - Complete Python API documentation
- **[CLI Usage](./docs/cli-usage.md)** - Command-line interface guide
- **[Fingerprint Management](./docs/fingerprint-management.md)** - Creating and updating fingerprints
- **[Cross-Model Testing](./docs/cross-model-testing.md)** - Testing models against fingerprints
- **[Architecture Overview](./docs/architecture.md)** - System design and components
- **[Research Applications](./docs/research-guide.md)** - Academic and research usage
- **[Contributing](./docs/contributing.md)** - How to contribute to the project

## 🔧 Requirements

- **Python**: 3.8+
- **Dependencies**: OpenAI SDK, SpaCy, NumPy, Pydantic
- **Optional**: Anthropic SDK for Claude models
- **SpaCy Model**: `en_core_web_sm` for document processing

## 📊 Example Results

```python
# Compatibility report example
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
    "✅ Recommended models for this domain: gpt-4, claude-3-sonnet",
    "📊 llama-2-70b shows moderate compatibility - consider fine-tuning"
  ]
}
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](./docs/contributing.md) for details on:

- Setting up the development environment
- Running tests and linting
- Submitting pull requests
- Code style and conventions

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🏆 Citation

If you use Decomp in your research, please cite:

```bibtex
@software{decomp_2024,
  title={Decomp: Domain-Specific LLM Fingerprinting},
  author={Dipankar Sarkar},
  year={2024},
  url={https://github.com/your-repo/decomp}
}
```

## 🆘 Support

- **Documentation**: Check the [docs/](./docs/) directory for comprehensive guides
- **Issues**: Report bugs and request features on [GitHub Issues](https://github.com/your-repo/decomp/issues)
- **Discussions**: Join community discussions on [GitHub Discussions](https://github.com/your-repo/decomp/discussions)

---

**Built with ❤️ for the LLM research and development community**