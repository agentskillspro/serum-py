# CLI Reference

Complete reference for the Decomp command-line interface.

---

## Global Options

These options are available for all commands:

```bash
decomp [OPTIONS] COMMAND [ARGS]...
```

| Option | Description |
|--------|-------------|
| `--version` | Show version and exit |
| `--help` | Show help message and exit |

---

## Fingerprint Commands

Manage behavioral fingerprints.

### `decomp fingerprint create`

Create a new behavioral fingerprint from documents.

```bash
decomp fingerprint create [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--name TEXT` | Yes | Human-readable name for the fingerprint |
| `--type TEXT` | Yes | Domain type (legal, medical, technical, general) |
| `--documents PATH` | Yes | Path to documents directory or file |
| `--model TEXT` | Yes | LLM model for generating evaluation scenarios |
| `--api-key TEXT` | No | API key (uses env var if not provided) |
| `--output PATH` | No | Output directory (default: ./fingerprints) |
| `--chunk-size INT` | No | Document chunk size (default: 1200) |
| `--overlap INT` | No | Chunk overlap (default: 150) |
| `--version TEXT` | No | Initial version (default: 1.0.0) |

**Example:**

```bash
decomp fingerprint create \
  --name "Medical Terminology" \
  --type medical \
  --documents ./medical-docs/ \
  --model gpt-4
```

---

### `decomp fingerprint list`

List all fingerprints in a directory.

```bash
decomp fingerprint list [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Fingerprint directory (default: ./fingerprints) |
| `--format TEXT` | Output format: table, json (default: table) |

**Example:**

```bash
decomp fingerprint list --path ./fingerprints
```

**Output:**

```
╭─────────────────────────────────────────────────────────────────╮
│                      Available Fingerprints                      │
├──────────────────────────┬─────────┬─────────┬──────────────────┤
│ ID                       │ Domain  │ Version │ Documents        │
├──────────────────────────┼─────────┼─────────┼──────────────────┤
│ fp_legal_contracts_abc   │ Legal   │ 1.0.0   │ 5                │
│ fp_medical_qa_xyz        │ Medical │ 2.1.0   │ 12               │
╰──────────────────────────┴─────────┴─────────┴──────────────────╯
```

---

### `decomp fingerprint info`

Show detailed information about a fingerprint.

```bash
decomp fingerprint info [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Fingerprint directory |
| `--version TEXT` | Specific version to display |

**Example:**

```bash
decomp fingerprint info fp_legal_contracts_abc123
```

---

## Test Commands

Run behavioral alignment evaluations.

### `decomp test run`

Evaluate a model against a fingerprint.

```bash
decomp test run [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--fingerprint TEXT` | Yes | Fingerprint ID or path |
| `--model TEXT` | Yes | Model to evaluate |
| `--mode TEXT` | No | Evaluation mode: strict, fuzzy (default: fuzzy) |
| `--api-key TEXT` | No | API key for the model |
| `--provider-url TEXT` | No | Custom provider URL |
| `--output PATH` | No | Results output directory |
| `--version TEXT` | No | Fingerprint version to use |
| `--baseline TEXT` | No | Baseline model for comparison |

**Example:**

```bash
decomp test run \
  --fingerprint fp_legal_contracts_abc123 \
  --model claude-3-sonnet \
  --mode fuzzy \
  --baseline gpt-4
```

---

### `decomp test compare`

Generate cross-model comparison matrix.

```bash
decomp test compare [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--fingerprint TEXT` | Yes | Fingerprint ID |
| `--results-path PATH` | No | Results directory |
| `--format TEXT` | No | Output format: table, json, csv |

**Example:**

```bash
decomp test compare --fingerprint fp_legal_contracts_abc123
```

---

### `decomp test eval`

Run evaluation using a specific engine.

```bash
decomp test eval [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--fingerprint TEXT` | Yes | Fingerprint ID or path |
| `--model TEXT` | Yes | Model to evaluate |
| `--engine TEXT` | No | Evaluation engine: native, inspect, lm-eval |

---

### `decomp test engines`

List available evaluation engines.

```bash
decomp test engines
```

**Output:**

```
Available Evaluation Engines:

  native    Built-in Decomp evaluation engine
  inspect   Inspect AI framework (if installed)
  lm-eval   lm-evaluation-harness (if installed)
```

---

### `decomp test list`

List test results for a fingerprint.

```bash
decomp test list [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--fingerprint TEXT` | Filter by fingerprint ID |
| `--model TEXT` | Filter by model |
| `--results-path PATH` | Results directory |

---

### `decomp test report`

Generate detailed report for a test run.

```bash
decomp test report [OPTIONS] TEST_ID
```

| Option | Description |
|--------|-------------|
| `--format TEXT` | Output format: text, json, html |
| `--output PATH` | Save report to file |

---

## Registry Commands

Interact with the fingerprint registry.

### `decomp registry sync`

Sync registry metadata from remote.

```bash
decomp registry sync [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--force` | Force re-download even if cached |
| `--url TEXT` | Custom registry URL |

**Example:**

```bash
decomp registry sync
```

---

### `decomp registry search`

Search for fingerprints in the registry.

```bash
decomp registry search [OPTIONS] QUERY
```

| Option | Description |
|--------|-------------|
| `--type TEXT` | Filter by domain type |
| `--tag TEXT` | Filter by tag |
| `--verified` | Show only verified fingerprints |
| `--remote` | Search remote registry |
| `--limit INT` | Maximum results (default: 20) |

**Example:**

```bash
decomp registry search "legal contracts" --type legal --verified
```

**Output:**

```
Search Results for "legal contracts":

  fp_legal_contracts_xyz    Legal Contracts      v1.2.0  ✓ verified
  fp_nda_templates_abc      NDA Templates        v1.0.0
  fp_contract_analysis_123  Contract Analysis    v2.0.0  ✓ verified
```

---

### `decomp registry pull`

Download a fingerprint from the registry.

```bash
decomp registry pull [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--version TEXT` | Specific version to pull |
| `--output PATH` | Output directory |
| `--export-format TEXT` | Convert to format: inspect, lm-eval |

**Example:**

```bash
decomp registry pull fp_legal_contracts_xyz --version 1.2.0
```

---

### `decomp registry cache`

Manage local fingerprint cache.

```bash
decomp registry cache COMMAND
```

**Subcommands:**

| Command | Description |
|---------|-------------|
| `status` | Show cache statistics |
| `clear` | Clear all cached fingerprints |
| `clear --fingerprint ID` | Clear specific fingerprint |

---

## Export Commands

Export fingerprints to other formats.

### `decomp export inspect`

Export fingerprint to Inspect AI format.

```bash
decomp export inspect [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--output PATH` | Output directory |
| `--version TEXT` | Fingerprint version |

**Example:**

```bash
decomp export inspect fp_legal_contracts_abc123 --output ./inspect-tasks/
```

Generates:

```
inspect-tasks/
├── task.py           # Inspect AI task definition
└── dataset.jsonl     # Evaluation data
```

---

### `decomp export lm-eval`

Export fingerprint to lm-evaluation-harness format.

```bash
decomp export lm-eval [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--output PATH` | Output directory |
| `--version TEXT` | Fingerprint version |

**Example:**

```bash
decomp export lm-eval fp_legal_contracts_abc123 --output ./lm-eval-tasks/
```

---

### `decomp export list-formats`

List available export formats.

```bash
decomp export list-formats
```

---

## Dataset Commands (Legacy)

These commands use the legacy workspace system.

### `decomp dataset generate`

Generate evaluation dataset from documents.

```bash
decomp dataset generate [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--workspace-path PATH` | Yes | Workspace directory |
| `--document-path PATH` | Yes | Path to source document |
| `--dataset-name TEXT` | Yes | Name for the dataset |
| `--model TEXT` | Yes | LLM model for generation |
| `--api-key TEXT` | No | API key |

---

### `decomp dataset list`

List datasets in a workspace.

```bash
decomp dataset list --workspace-path PATH
```

---

## Utility Commands

### `decomp init`

Initialize a new workspace.

```bash
decomp init [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Directory to initialize |
| `--name TEXT` | Workspace name |

---

### `decomp models`

Show supported model formats.

```bash
decomp models
```

**Output:**

```
Supported Model Formats:

Provider       Example Models
────────────────────────────────────────
OpenAI         gpt-4, gpt-4o, gpt-3.5-turbo
Anthropic      claude-3-opus, claude-3-sonnet
Ollama         ollama/llama3, ollama/mistral
Groq           groq/llama-3.1-70b
Together       together/mixtral-8x7b
```

---

### `decomp from-hf`

Create fingerprint from HuggingFace dataset.

```bash
decomp from-hf [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--dataset TEXT` | Yes | HuggingFace dataset ID |
| `--name TEXT` | Yes | Fingerprint name |
| `--max-samples INT` | No | Maximum samples (default: 2000) |
| `--output PATH` | No | Output directory |

**Example:**

```bash
decomp from-hf \
  --dataset tatsu-lab/alpaca \
  --name "Alpaca Instructions" \
  --max-samples 1000
```

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI API key |
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `GROQ_API_KEY` | Groq API key |
| `TOGETHER_API_KEY` | Together AI API key |
| `DECOMP_REGISTRY_URL` | Custom registry URL |
| `DECOMP_CACHE_DIR` | Cache directory (default: ~/.decomp) |

---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Invalid arguments |
| 3 | API error |
| 4 | File not found |
