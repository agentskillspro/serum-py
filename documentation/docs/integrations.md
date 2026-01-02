# Integrations Overview

Decomp integrates with various LLM providers, evaluation frameworks, and data sources.

---

## LLM Providers

Decomp uses [LiteLLM](https://github.com/BerriAI/litellm) for unified access to 100+ LLM providers.

### Supported Providers

| Provider | Model Format | API Key Variable |
|----------|--------------|------------------|
| OpenAI | `gpt-4`, `gpt-4o` | `OPENAI_API_KEY` |
| Anthropic | `claude-3-opus`, `claude-3-sonnet` | `ANTHROPIC_API_KEY` |
| Ollama | `ollama/llama3`, `ollama/mistral` | (local, no key) |
| Groq | `groq/llama-3.1-70b` | `GROQ_API_KEY` |
| Together AI | `together/mixtral-8x7b` | `TOGETHER_API_KEY` |
| Azure OpenAI | `azure/gpt-4` | `AZURE_API_KEY` |
| AWS Bedrock | `bedrock/anthropic.claude-3` | AWS credentials |
| Google Vertex | `vertex_ai/gemini-pro` | GCP credentials |

### Configuration

=== "Environment Variables"

    ```bash
    export OPENAI_API_KEY="sk-..."
    export ANTHROPIC_API_KEY="sk-ant-..."
    ```

=== "In Code"

    ```python
    config = {
        "provider_model": "gpt-4o",
        "provider_api_key": "sk-...",
        "provider_url": "https://api.openai.com/v1"
    }
    ```

### Using Local Models (Ollama)

```bash
# Start Ollama
ollama serve

# Pull a model
ollama pull llama3

# Use with Decomp
decomp test run \
  --fingerprint fp_abc \
  --model ollama/llama3
```

---

## Evaluation Frameworks

### Inspect AI

[Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) is an AI safety evaluation framework from UK AISI.

**Export fingerprints to Inspect format:**

```bash
decomp export inspect fp_legal_contracts_abc --output ./inspect-tasks/
```

**Run with Inspect:**

```bash
inspect eval ./inspect-tasks/task.py --model openai/gpt-4o
```

See [Inspect AI Integration](integrations-inspect.md) for details.

### lm-evaluation-harness

[lm-eval](https://github.com/EleutherAI/lm-evaluation-harness) is a popular LLM evaluation framework.

**Export fingerprints to lm-eval format:**

```bash
decomp export lm-eval fp_legal_contracts_abc --output ./lm-eval-tasks/
```

**Run with lm-eval:**

```bash
lm_eval --model hf \
  --model_args pretrained=meta-llama/Llama-3.1-8B \
  --tasks ./lm-eval-tasks/
```

---

## Data Sources

### HuggingFace Datasets

Import existing datasets from HuggingFace as behavioral fingerprints.

**Install HuggingFace support:**

```bash
pip install 'decomp[hf]'
```

**Import a dataset:**

```bash
decomp from-hf \
  --dataset tatsu-lab/alpaca \
  --name "Alpaca Instructions" \
  --max-samples 2000
```

See [HuggingFace Integration](integrations-hf.md) for details.

### Supported Dataset Presets

| Dataset | Type | Auto-detected Columns |
|---------|------|----------------------|
| `tatsu-lab/alpaca` | Instruction | instruction, input, output |
| `databricks/dolly-15k` | Instruction | instruction, context, response |
| `squad` | Q&A | question, context, answers |
| `cnn_dailymail` | Summarization | article, highlights |
| `medmcqa` | Medical Q&A | question, options, answer |

---

## Embeddings

### Sentence Transformers (Default)

Free, local embeddings using [sentence-transformers](https://www.sbert.net/).

```python
from decomp.embeddings import SentenceTransformerEmbedder

embedder = SentenceTransformerEmbedder(
    model_name="all-MiniLM-L6-v2"
)
```

**Advantages:**

- Free (no API costs)
- Runs locally
- Fast for batch processing

### LiteLLM Embeddings

API-based embeddings through LiteLLM.

```python
from decomp.embeddings import LiteLLMEmbedder

embedder = LiteLLMEmbedder(
    model="text-embedding-3-small",
    api_key=os.environ["OPENAI_API_KEY"]
)
```

**Advantages:**

- Higher quality embeddings
- No local compute required
- Latest models available

---

## Document Processing

### SpaCy

Decomp uses [SpaCy](https://spacy.io/) for document processing:

- Sentence segmentation
- Document chunking
- Named entity recognition
- Keyword extraction

**Required model:**

```bash
python -m spacy download en_core_web_sm
```

### Supported Document Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| Plain text | `.txt` | Direct processing |
| Markdown | `.md` | Stripped of formatting |
| PDF | `.pdf` | Text extraction |
| Word | `.docx` | Text extraction |

---

## CI/CD Integration

### GitHub Actions

```yaml
name: Behavioral Evaluation

on:
  schedule:
    - cron: '0 0 * * 0'  # Weekly
  push:
    branches: [main]

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install Decomp
        run: |
          pip install decomp
          python -m spacy download en_core_web_sm

      - name: Sync Registry
        run: decomp registry sync

      - name: Run Evaluation
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          decomp registry pull fp_legal_contracts_abc
          decomp test run \
            --fingerprint ./fp_legal_contracts_abc \
            --model gpt-4o \
            --output ./results/

      - name: Upload Results
        uses: actions/upload-artifact@v4
        with:
          name: evaluation-results
          path: ./results/
```

### GitLab CI

```yaml
evaluate:
  image: python:3.11
  script:
    - pip install decomp
    - python -m spacy download en_core_web_sm
    - decomp registry sync
    - decomp registry pull fp_legal_contracts_abc
    - decomp test run --fingerprint ./fp_legal_contracts_abc --model gpt-4o
  artifacts:
    paths:
      - results/
```

---

## API Reference

For programmatic integration, see:

- [Python API](python-api.md) - Core Decomp API
- [CLI Reference](cli-reference.md) - Command-line interface
