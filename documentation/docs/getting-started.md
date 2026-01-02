# Installation

This guide covers installing Decomp and setting up your environment.

---

## Requirements

- **Python 3.8+** (3.10+ recommended)
- **SpaCy model**: `en_core_web_sm` for document processing
- **API keys**: At least one LLM provider (OpenAI, Anthropic, etc.)

---

## Installation Methods

### Using pip (standard)

```bash
pip install decomp
```

### Using uv (recommended)

[uv](https://github.com/astral-sh/uv) is a fast Python package manager:

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install decomp
uv add decomp
```

### From source (development)

```bash
git clone https://github.com/anthropics/decomp.git
cd decomp
uv sync
```

---

## Post-Installation Setup

### Install SpaCy Model

Decomp uses SpaCy for document chunking. Install the required model:

```bash
python -m spacy download en_core_web_sm
```

### Configure API Keys

Set your LLM provider API keys as environment variables:

=== "OpenAI"

    ```bash
    export OPENAI_API_KEY="sk-..."
    ```

=== "Anthropic"

    ```bash
    export ANTHROPIC_API_KEY="sk-ant-..."
    ```

=== "Both"

    ```bash
    export OPENAI_API_KEY="sk-..."
    export ANTHROPIC_API_KEY="sk-ant-..."
    ```

!!! tip "Using .env files"
    You can also create a `.env` file in your project directory:
    ```
    OPENAI_API_KEY=sk-...
    ANTHROPIC_API_KEY=sk-ant-...
    ```

---

## Optional Dependencies

### HuggingFace Integration

To import datasets from HuggingFace:

```bash
pip install 'decomp[hf]'
# or
uv add 'decomp[hf]'
```

### Development Dependencies

For contributing to Decomp:

```bash
uv sync --extra dev
```

This installs pytest, mypy, black, flake8, and other development tools.

---

## Verify Installation

Check that Decomp is installed correctly:

```bash
# Check CLI
decomp --version

# Check Python import
python -c "from decomp.fingerprint import DomainFingerprintManager; print('OK')"
```

Expected output:

```
decomp 0.1.0
OK
```

---

## Supported LLM Providers

Decomp uses [LiteLLM](https://github.com/BerriAI/litellm) for model access. Supported providers include:

| Provider | Models | API Key Variable |
|----------|--------|------------------|
| OpenAI | gpt-4, gpt-4o, gpt-3.5-turbo | `OPENAI_API_KEY` |
| Anthropic | claude-3-opus, claude-3-sonnet | `ANTHROPIC_API_KEY` |
| Ollama | llama3, mistral, codellama | (local, no key) |
| Groq | llama-3.1-70b, mixtral-8x7b | `GROQ_API_KEY` |
| Together AI | Various open models | `TOGETHER_API_KEY` |

See [LiteLLM providers](https://docs.litellm.ai/docs/providers) for the complete list.

---

## Directory Structure

After installation, Decomp uses the following directories:

```
~/.decomp/                    # User cache (created automatically)
├── config.json              # Global configuration
├── data/
│   └── registry.db          # Cached registry metadata
└── fingerprints/            # Downloaded fingerprints

./your-project/              # Your working directory
├── fingerprints/            # Local fingerprints
├── results/                 # Evaluation results
└── documents/               # Source documents
```

---

## Next Steps

- [Quick Start](quickstart.md) - Create your first behavioral fingerprint
- [CLI Reference](cli-reference.md) - Learn the command-line interface
- [Python API](python-api.md) - Use Decomp programmatically
