# HuggingFace Hub Export

Push behavioral fingerprints to HuggingFace Hub as shareable datasets.

---

## Overview

Serum can export behavioral fingerprints to HuggingFace Hub, enabling:

- **Community Sharing**: Share your domain-specific evaluation suites
- **Dataset Discovery**: Let others find and use your fingerprints
- **Version Control**: HuggingFace tracks dataset versions automatically
- **Easy Access**: Anyone can load your fingerprint with `datasets` library

---

## Installation

Install Serum with HuggingFace support:

```bash
uv add 'serum[hf]'
```

This adds the `huggingface_hub` and `datasets` packages.

---

## Authentication

HuggingFace Hub requires authentication to push datasets.

### Option 1: Environment Variable (Recommended)

```bash
export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxx
```

### Option 2: CLI Login

```bash
huggingface-cli login
```

This stores your token in `~/.huggingface/token`.

### Option 3: Explicit Token

Pass the token directly to commands:

```bash
serum push-hf ./fingerprints/fp_xxx -r user/repo --token hf_xxx
```

---

## Quick Start

Push a fingerprint to HuggingFace Hub:

=== "CLI"

    ```bash
    # Set your token
    export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxx

    # Push fingerprint to Hub
    serum push-hf ./fingerprints/fp_legal_abc123 -r myuser/legal-behavioral-eval
    ```

=== "Python"

    ```python
    from serum.export import HFHubExporter

    exporter = HFHubExporter()

    result = exporter.push_to_hub(
        fingerprint_path="./fingerprints/fp_legal_abc123",
        repo_id="myuser/legal-behavioral-eval",
        private=False
    )

    print(f"Published at: {result['repo_url']}")
    ```

---

## CLI Commands

### `serum export huggingface`

Full export command with all options.

```bash
serum export huggingface <fingerprint_path> [OPTIONS]
```

| Option | Description | Required |
|--------|-------------|----------|
| `FINGERPRINT_PATH` | Path to fingerprint directory | Yes |
| `--repo, -r` | HuggingFace repo ID (e.g., `username/dataset-name`) | Yes* |
| `--version, -v` | Specific fingerprint version to push | No |
| `--private` | Create private repository | No |
| `--token` | HuggingFace API token (or use `HF_TOKEN` env var) | No |
| `--message, -m` | Custom commit message | No |
| `--create-pr` | Create pull request instead of direct push | No |
| `--local-only` | Export locally without pushing | No |
| `--output, -o` | Output directory for local export | No |

*Required unless `--local-only` is specified.

**Examples:**

```bash
# Push to HuggingFace Hub
serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval

# Push as private dataset
serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval --private

# Export locally first (for review)
serum export huggingface ./fingerprints/fp_legal_abc123 --local-only -o ./hf_export

# Create PR instead of direct push (for organization repos)
serum export huggingface ./fingerprints/fp_legal_abc123 -r myorg/legal-eval --create-pr

# Push specific version
serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval -v 2.0.0

# Custom commit message
serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval -m "Add new contract types"
```

### `serum push-hf`

Shorthand for pushing to HuggingFace Hub.

```bash
serum push-hf <fingerprint_path> -r <repo_id> [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `-r, --repo` | HuggingFace repo ID (required) |
| `-v, --version` | Fingerprint version |
| `--private` | Create private repository |
| `--token` | HuggingFace API token |
| `-m, --message` | Commit message |

**Examples:**

```bash
# Quick push
serum push-hf ./fingerprints/fp_legal_abc123 -r myuser/legal-eval

# Push as private
serum push-hf ./fingerprints/fp_legal_abc123 -r myuser/legal-eval --private
```

---

## Python API

### Basic Push

```python
from serum.export import HFHubExporter

exporter = HFHubExporter()

result = exporter.push_to_hub(
    fingerprint_path="./fingerprints/fp_legal_contracts_abc",
    repo_id="myuser/legal-behavioral-eval",
    private=False
)

if result["success"]:
    print(f"Repository: {result['repo_url']}")
    print(f"Version: {result['version']}")
    print(f"Instructions: {result['instruction_count']}")
```

### With Authentication

```python
from serum.export import HFHubExporter

# Explicit token
exporter = HFHubExporter(token="hf_xxxxxxxxxxxxx")

# Or use environment variable (automatic)
# export HF_TOKEN=hf_xxxxxxxxxxxxx
exporter = HFHubExporter()
```

### Push Options

```python
result = exporter.push_to_hub(
    fingerprint_path="./fingerprints/fp_legal_abc",
    repo_id="myuser/legal-eval",
    version="2.0.0",           # Specific version
    private=True,              # Private repository
    commit_message="Add Q&A evaluation tasks",
    create_pr=True,            # Create PR instead of direct push
)
```

### Local Export (Preview Before Push)

```python
from serum.export import HFHubExporter
from pathlib import Path

exporter = HFHubExporter()

# Export to local directory for review
result = exporter.export(
    fingerprint_path=Path("./fingerprints/fp_legal_abc"),
    output_path=Path("./hf_preview"),
    version="1.0.0"
)

print(f"Files created: {result.files_created}")
# Review files, then push manually:
# huggingface-cli upload myuser/legal-eval ./hf_preview --repo-type dataset
```

---

## Generated Dataset Structure

When you push a fingerprint, the following structure is created:

```
dataset-repo/
├── data/
│   └── train.jsonl        # Evaluation instructions
├── README.md              # Dataset card with metadata
└── metadata.json          # Fingerprint information
```

### Data Format (train.jsonl)

Each line contains an evaluation instruction:

```json
{
  "id": "lc_001",
  "instruction": "Summarize the key obligations in this contract clause.",
  "input": "The Service Provider agrees to maintain confidentiality...",
  "output": "The Service Provider must: 1) Keep all information confidential...",
  "instruction_type": "compression",
  "domain_keywords": ["confidentiality", "service provider", "obligations"]
}
```

### Dataset Card (README.md)

Auto-generated with:

- YAML frontmatter for HuggingFace metadata
- Description from fingerprint manifest
- Instruction type distribution table
- Domain keywords
- Usage examples for Serum and `datasets` library
- Citation information

---

## Private vs Public Repositories

### Public Repository (Default)

```bash
serum push-hf ./fingerprints/fp_xxx -r myuser/dataset-name
```

- Discoverable on HuggingFace Hub
- Anyone can download and use
- Appears in search results

### Private Repository

```bash
serum push-hf ./fingerprints/fp_xxx -r myuser/dataset-name --private
```

- Only accessible with authentication
- Useful for proprietary evaluation data
- Can be changed to public later via Hub settings

---

## Pull Request Mode

For organization repositories or review workflows:

```bash
serum export huggingface ./fingerprints/fp_xxx -r myorg/dataset-name --create-pr
```

This creates a pull request instead of pushing directly, allowing:

- Code review before merge
- Organization approval workflows
- Automated checks on dataset quality

---

## Updating Existing Datasets

Push updates to an existing repository:

```bash
# Push new version
serum push-hf ./fingerprints/fp_xxx -r myuser/dataset-name -m "Add medical terminology evaluations"
```

HuggingFace tracks all commits, allowing users to:

- Access specific dataset versions
- See change history
- Revert if needed

---

## Using Published Datasets

### With Serum

```bash
# Import from HuggingFace Hub
serum from-hf --dataset myuser/legal-behavioral-eval --name "Legal Eval"

# Run evaluation
serum test run --fingerprint fp_legal_eval_xxx --model gpt-4
```

### With datasets Library

```python
from datasets import load_dataset

# Load the published dataset
dataset = load_dataset("myuser/legal-behavioral-eval")

# Access instructions
for item in dataset["train"]:
    print(item["instruction"])
    print(item["output"])
```

---

## Complete Workflow Example

```bash
# 1. Create fingerprint from documents
serum fingerprint create \
  --name "Insurance Claims" \
  --type legal \
  --documents ./insurance-docs/ \
  --model gpt-4

# 2. Test the fingerprint locally
serum test run --fingerprint fp_insurance_claims_abc --model gpt-4

# 3. Preview the export
serum export huggingface ./fingerprints/fp_insurance_claims_abc \
  --local-only -o ./preview

# 4. Review the generated files
cat ./preview/README.md
head ./preview/data/train.jsonl

# 5. Push to HuggingFace Hub
serum push-hf ./fingerprints/fp_insurance_claims_abc \
  -r myuser/insurance-claims-eval \
  -m "Initial release of insurance claims behavioral evaluation"

# 6. View on HuggingFace
echo "Visit: https://huggingface.co/datasets/myuser/insurance-claims-eval"
```

---

## Troubleshooting

### Authentication Failed

```bash
# Check token is set
echo $HF_TOKEN

# Re-login
huggingface-cli login

# Verify with whoami
huggingface-cli whoami
```

### Permission Denied

```bash
# For organization repos, you may need write access
# Contact org admin or use --create-pr for review workflow
serum export huggingface ./fp -r myorg/dataset --create-pr
```

### Repository Already Exists

The exporter handles existing repos automatically, updating content while preserving history.

### Missing Dependencies

```bash
# Reinstall with HF support
uv add 'serum[hf]' --force-reinstall
```

---

## Best Practices

1. **Add Descriptions**: Include clear descriptions in your fingerprint manifest
2. **Version Properly**: Use semantic versioning for fingerprints
3. **Review Before Push**: Use `--local-only` to preview the export
4. **Document Changes**: Use commit messages to describe updates
5. **Consider Privacy**: Use `--private` for proprietary evaluation data

---

## Next Steps

- [Import from HuggingFace](integrations-hf.md) - Import existing datasets as fingerprints
- [Inspect AI Export](integrations-inspect.md) - Export to Inspect AI format
- [Registry](registry.md) - Share via Serum Registry
