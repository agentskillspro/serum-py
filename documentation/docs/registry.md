# Fingerprint Registry

Use and contribute to the community registry of behavioral fingerprints.

---

## Overview

The [serum-registry](https://github.com/agentskillspro/serum-registry) is a Git-based community registry for sharing behavioral fingerprints. It provides:

- **Pre-built fingerprints** for common domains
- **Community contributions** from domain experts
- **Versioned storage** with semantic versioning
- **Lightweight access** - download metadata only, pull fingerprints on-demand

---

## Quick Start

### Sync the Registry

Download the registry metadata (only a few KB):

```bash
serum registry sync
```

This creates a local cache at `~/.serum/` with:

```
~/.serum/
├── config.json           # Registry configuration
├── data/
│   └── registry.db       # SQLite metadata database
└── fingerprints/         # Downloaded fingerprints
```

### Search for Fingerprints

```bash
# Search by keyword
serum registry search "legal"

# Filter by domain type
serum registry search --type medical

# Show only verified fingerprints
serum registry search --verified

# Search remote (when local cache is outdated)
serum registry search "contracts" --remote
```

**Output:**

```
Search Results for "legal":

  fp_legal_contracts_xyz    Legal Contracts      v1.2.0  ✓ verified
  fp_nda_templates_abc      NDA Templates        v1.0.0
  fp_contract_analysis_123  Contract Analysis    v2.0.0  ✓ verified

3 fingerprints found
```

### Pull a Fingerprint

Download a fingerprint to use locally:

```bash
serum registry pull fp_legal_contracts_xyz
```

This downloads:

- `manifest.json` - Fingerprint metadata
- `dataset.jsonl` - Evaluation scenarios

### Use the Fingerprint

```bash
# Run evaluation against the pulled fingerprint
serum test run \
  --fingerprint ./fp_legal_contracts_xyz \
  --model gpt-4o
```

---

## Available Fingerprints

The registry includes fingerprints for various domains:

### Seed Fingerprints

Curated, high-quality fingerprints maintained by the core team:

| Fingerprint | Domain | Description |
|-------------|--------|-------------|
| Legal Contracts | legal | Contract analysis and NDA understanding |
| Medical Terminology | medical | Clinical notes and medical Q&A |
| Technical Documentation | technical | API docs and code explanation |

### Community Fingerprints

Contributed by the community from HuggingFace datasets and custom documents:

| Fingerprint | Source | Samples |
|-------------|--------|---------|
| Alpaca Instructions | tatsu-lab/alpaca | 2000 |
| Dolly High Quality | databricks/dolly-15k | 2000 |
| SQuAD QA | squad | 1500 |
| CNN DailyMail | cnn_dailymail | 1000 |
| Medical QA | medmcqa | 1000 |

---

## Registry Commands

### Configuration

```bash
# Show current configuration
serum registry config show

# Set custom registry URL
serum registry config set-url https://github.com/myorg/my-registry
```

### Sync

```bash
# Normal sync (incremental)
serum registry sync

# Force re-download
serum registry sync --force
```

### Search

```bash
# Basic search
serum registry search "query"

# With filters
serum registry search \
  --type legal \
  --tag "contracts" \
  --verified \
  --limit 10

# Remote search (bypasses cache)
serum registry search "medical" --remote
```

### Pull

```bash
# Pull latest version
serum registry pull fp_abc123

# Pull specific version
serum registry pull fp_abc123 --version 1.0.0

# Pull and convert to Inspect AI format
serum registry pull fp_abc123 --export-format inspect

# Custom output directory
serum registry pull fp_abc123 --output ./my-fingerprints/
```

### Push

Push a fingerprint to the registry:

```bash
# Push fingerprint to registry
serum registry push ./fingerprints/fp_legal_abc \
  --name "Legal Contracts" \
  --tags "legal,contracts,nda" \
  --description "Behavioral evaluation for legal contract analysis"

# Push as private (requires authentication)
serum registry push ./fingerprints/fp_abc --private

# Overwrite existing entry
serum registry push ./fingerprints/fp_abc --force
```

!!! tip "Alternative: HuggingFace Hub"
    You can also share fingerprints via HuggingFace Hub using `serum push-hf`.
    See [HuggingFace Export](integrations-hf-export.md) for details.

### Cache Management

```bash
# Show cache status
serum registry cache status

# Clear entire cache
serum registry cache clear

# Clear specific fingerprint
serum registry cache clear --fingerprint fp_abc123
```

---

## Export Formats

When pulling fingerprints, you can convert them to other evaluation frameworks:

### Inspect AI

```bash
serum registry pull fp_legal_abc --export-format inspect
```

Generates:

```python
# task.py
from inspect_ai import task, Task
from inspect_ai.scorer import model_graded_qa

@task
def legal_contracts() -> Task:
    return Task(
        dataset=json_dataset("dataset.jsonl"),
        solver=generate(),
        scorer=model_graded_qa()
    )
```

### lm-evaluation-harness

```bash
serum registry pull fp_legal_abc --export-format lm-eval
```

Generates:

```yaml
# task.yaml
task: legal_contracts
dataset_path: dataset.jsonl
output_type: generate_until
metric_list:
  - metric: exact_match
```

---

## Contributing Fingerprints

Share your fingerprints with the community.

### Step 1: Create Your Fingerprint

```bash
serum fingerprint create \
  --name "Insurance Claims" \
  --type legal \
  --documents ./insurance-docs/ \
  --model gpt-4
```

### Step 2: Fork the Registry

```bash
# Fork on GitHub, then clone
git clone https://github.com/YOUR_USERNAME/serum-registry.git
cd serum-registry
```

### Step 3: Add Your Fingerprint

```bash
# Initialize registry tools
uv sync

# Add your fingerprint
uv run serum-registry fingerprint add ./path/to/my-fingerprint \
  --name "Insurance Claims" \
  --type legal \
  --tags "insurance,claims,legal"
```

### Step 4: Submit Pull Request

```bash
git add .
git commit -m "Add insurance claims fingerprint"
git push origin main
```

Then create a pull request on GitHub.

### Contribution Guidelines

!!! tip "Quality Standards"
    Contributed fingerprints should meet these quality standards:

- **Representative documents**: Use authoritative, domain-specific sources
- **Sufficient scenarios**: At least 100 evaluation scenarios
- **Clear metadata**: Descriptive name, appropriate domain type, relevant tags
- **Version 1.0.0**: Start with a stable initial version
- **No sensitive data**: Remove PII, credentials, proprietary information

---

## Registry Architecture

### How It Works

The registry is a Git repository with:

```
serum-registry/
├── data/
│   ├── registry.db           # SQLite metadata database
│   └── fingerprints/         # Fingerprint storage
│       ├── fp_legal_abc/
│       │   └── 1.0.0/
│       │       ├── manifest.json
│       │       └── dataset.jsonl
│       └── fp_medical_xyz/
│           └── 1.0.0/
│               ├── manifest.json
│               └── dataset.jsonl
├── seeds/                    # Curated seed fingerprints
├── registry/                 # Python package
└── scripts/                  # Utility scripts
```

### User Flow

1. **Sync**: Download `registry.db` (~KB) from GitHub
2. **Search**: Query local SQLite database
3. **Pull**: Download specific fingerprint files on-demand
4. **Cache**: Store locally in `~/.serum/fingerprints/`

### Database Schema

The registry uses SQLite with these tables:

| Table | Purpose |
|-------|---------|
| `fingerprint` | Main fingerprint metadata |
| `fingerprint_version` | Version history for each fingerprint |
| `user` | Contributors/maintainers |
| `tag` | Searchable tags |
| `fingerprint_tags` | Many-to-many relationship |

---

## Python API

### Using the Registry Programmatically

```python
from serum.registry import RegistryClient

# Initialize client
client = RegistryClient()

# Sync metadata
await client.sync()

# Search
results = await client.search(
    query="legal",
    domain_type="legal",
    verified=True
)

for fp in results:
    print(f"{fp.fingerprint_id}: {fp.domain_name} v{fp.current_version}")

# Pull fingerprint
fingerprint_path = await client.pull(
    fingerprint_id="fp_legal_contracts_xyz",
    version="1.0.0"
)

# Use with CrossModelTester
from serum.fingerprint import CrossModelTester

tester = CrossModelTester(fingerprint_path, "./results")
# ... run tests ...
```

---

## Self-Hosting

You can host your own private registry for internal use.

### Create a Private Registry

```bash
# Create new repository
mkdir my-registry && cd my-registry
git init

# Initialize registry structure
serum-registry init

# Add fingerprints
serum-registry fingerprint add ./my-fingerprint --name "Internal Docs" --type technical
```

### Configure Serum to Use It

```bash
# Set custom registry URL
serum registry config set-url https://github.com/myorg/my-registry

# Sync from your registry
serum registry sync
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `SERUM_REGISTRY_URL` | Registry repository URL |
| `SERUM_REGISTRY_BRANCH` | Git branch (default: main) |
| `SERUM_CACHE_DIR` | Local cache directory |

---

## Troubleshooting

### Sync Failures

```bash
# Check network connectivity
curl https://github.com

# Force re-sync
serum registry sync --force

# Check registry URL
serum registry config show
```

### Pull Failures

```bash
# Verify fingerprint exists
serum registry search "fingerprint_id"

# Check available versions
serum registry info fp_abc123

# Clear cache and retry
serum registry cache clear --fingerprint fp_abc123
serum registry pull fp_abc123
```

### Cache Issues

```bash
# View cache status
serum registry cache status

# Clear all cache
serum registry cache clear

# Manually inspect cache
ls -la ~/.serum/fingerprints/
```
