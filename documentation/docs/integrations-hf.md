# HuggingFace Integration

Import datasets from HuggingFace as behavioral fingerprints.

---

## Installation

Install Serum with HuggingFace support:

```bash
uv add 'serum[hf]'
```

This adds the `datasets` and `huggingface_hub` packages.

!!! tip "Want to publish fingerprints?"
    See [HuggingFace Export](integrations-hf-export.md) to push fingerprints to HuggingFace Hub.

---

## Basic Usage

### Import a Dataset

=== "CLI"

    ```bash
    serum from-hf \
      --dataset tatsu-lab/alpaca \
      --name "Alpaca Instructions" \
      --max-samples 2000
    ```

=== "Python"

    ```python
    from serum.integrations.hf import HFImporter

    importer = HFImporter()

    fingerprint_id = await importer.import_dataset(
        dataset_id="tatsu-lab/alpaca",
        name="Alpaca Instructions",
        max_samples=2000,
        output_dir="./fingerprints"
    )
    ```

### Available Options

| Option | Description | Default |
|--------|-------------|---------|
| `--dataset` | HuggingFace dataset ID | Required |
| `--name` | Fingerprint name | Dataset name |
| `--type` | Domain type | `general` |
| `--max-samples` | Maximum samples to import | 2000 |
| `--split` | Dataset split to use | `train` |
| `--output` | Output directory | `./fingerprints` |

---

## Supported Dataset Presets

Serum auto-detects column mappings for popular datasets:

### Instruction-Following

#### Alpaca

```bash
serum from-hf --dataset tatsu-lab/alpaca --name "Alpaca"
```

Columns: `instruction`, `input`, `output`

#### Dolly

```bash
serum from-hf --dataset databricks/databricks-dolly-15k --name "Dolly"
```

Columns: `instruction`, `context`, `response`

---

### Question Answering

#### SQuAD

```bash
serum from-hf --dataset squad --name "SQuAD QA"
```

Columns: `question`, `context`, `answers`

#### Medical QA

```bash
serum from-hf --dataset medmcqa --name "Medical QA"
```

Columns: `question`, `opa`, `opb`, `opc`, `opd`, `cop`

---

### Summarization

#### CNN/DailyMail

```bash
serum from-hf --dataset cnn_dailymail --name "CNN DailyMail" --config "3.0.0"
```

Columns: `article`, `highlights`

---

## Custom Column Mapping

For datasets not in the preset list, specify column mappings:

```python
fingerprint_id = await importer.import_dataset(
    dataset_id="my-org/my-dataset",
    name="My Dataset",
    column_mapping={
        "instruction_col": "prompt",
        "context_col": "context",
        "response_col": "completion"
    }
)
```

Or via CLI:

```bash
serum from-hf \
  --dataset my-org/my-dataset \
  --name "My Dataset" \
  --instruction-col prompt \
  --context-col context \
  --response-col completion
```

---

## Mapping to Evaluation Types

HuggingFace data is mapped to Serum evaluation types:

| HF Pattern | Serum Type | Detection |
|------------|-------------|-----------|
| Instruction + Output | Instruction Following | Has instruction and output |
| Question + Context + Answer | Q&A | Has question and context |
| Article + Summary | Compression | Has long text and summary |
| Concept + Explanation | Concept Explanation | Has concept and definition |

---

## Advanced Options

### Dataset Configuration

Some datasets require configuration:

```bash
# CNN/DailyMail requires version config
serum from-hf \
  --dataset cnn_dailymail \
  --config "3.0.0" \
  --name "CNN Summarization"
```

### Subset Selection

```bash
# Import only a specific subset
serum from-hf \
  --dataset glue \
  --subset mrpc \
  --name "MRPC Paraphrase"
```

### Split Selection

```bash
# Use validation split instead of train
serum from-hf \
  --dataset squad \
  --split validation \
  --name "SQuAD Validation"
```

---

## Example: Full Workflow

```bash
# 1. Import from HuggingFace
serum from-hf \
  --dataset tatsu-lab/alpaca \
  --name "Instruction Following" \
  --max-samples 1000

# 2. View the fingerprint
serum fingerprint info fp_instruction_following_abc

# 3. Run evaluation
serum test run \
  --fingerprint fp_instruction_following_abc \
  --model gpt-4o

# 4. Compare models
serum test run --fingerprint fp_instruction_following_abc --model claude-3-opus
serum test compare --fingerprint fp_instruction_following_abc
```

---

## List Available Presets

```bash
serum hf-presets
```

**Output:**

```
Available HuggingFace Dataset Presets:

Dataset                          Type           Columns
─────────────────────────────────────────────────────────────
tatsu-lab/alpaca                 instruction    instruction, input, output
databricks/databricks-dolly-15k  instruction    instruction, context, response
squad                            qa             question, context, answers
cnn_dailymail                    summarization  article, highlights
medmcqa                          medical_qa     question, options, answer
```

---

## Programmatic API

```python
from serum.integrations.hf import HFImporter, HFDatasetConfig

# Initialize importer
importer = HFImporter(output_dir="./fingerprints")

# List available presets
presets = importer.list_presets()

# Import with custom config
config = HFDatasetConfig(
    dataset_id="tatsu-lab/alpaca",
    split="train",
    max_samples=1000,
    column_mapping={
        "instruction_col": "instruction",
        "input_col": "input",
        "output_col": "output"
    }
)

fingerprint_id = await importer.import_dataset(
    config=config,
    name="Custom Alpaca",
    domain_type="general",
    tags=["instruction", "alpaca"]
)
```
