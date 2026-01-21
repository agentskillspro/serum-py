# CLI Reference

Complete reference for the Serum command-line interface.

---

## Global Options

These options are available for all commands:

```bash
serum [OPTIONS] COMMAND [ARGS]...
```

| Option | Description |
|--------|-------------|
| `--version` | Show version and exit |
| `--help` | Show help message and exit |

---

## Fingerprint Commands

Manage behavioral fingerprints.

### `serum fingerprint create`

Create a new behavioral fingerprint from documents.

```bash
serum fingerprint create [OPTIONS]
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
serum fingerprint create \
  --name "Medical Terminology" \
  --type medical \
  --documents ./medical-docs/ \
  --model gpt-4
```

---

### `serum fingerprint list`

List all fingerprints in a directory.

```bash
serum fingerprint list [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Fingerprint directory (default: ./fingerprints) |
| `--format TEXT` | Output format: table, json (default: table) |

**Example:**

```bash
serum fingerprint list --path ./fingerprints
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

### `serum fingerprint info`

Show detailed information about a fingerprint.

```bash
serum fingerprint info [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Fingerprint directory |
| `--version TEXT` | Specific version to display |

**Example:**

```bash
serum fingerprint info fp_legal_contracts_abc123
```

---

## Test Commands

Run behavioral alignment evaluations.

### `serum test run`

Evaluate a model against a fingerprint.

```bash
serum test run [OPTIONS]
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
serum test run \
  --fingerprint fp_legal_contracts_abc123 \
  --model claude-3-sonnet \
  --mode fuzzy \
  --baseline gpt-4
```

---

### `serum test compare`

Generate cross-model comparison matrix.

```bash
serum test compare [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--fingerprint TEXT` | Yes | Fingerprint ID |
| `--results-path PATH` | No | Results directory |
| `--format TEXT` | No | Output format: table, json, csv |

**Example:**

```bash
serum test compare --fingerprint fp_legal_contracts_abc123
```

---

### `serum test eval`

Run evaluation using a specific engine.

```bash
serum test eval [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--fingerprint TEXT` | Yes | Fingerprint ID or path |
| `--model TEXT` | Yes | Model to evaluate |
| `--engine TEXT` | No | Evaluation engine: native, inspect, lm-eval |

---

### `serum test engines`

List available evaluation engines.

```bash
serum test engines
```

**Output:**

```
Available Evaluation Engines:

  native    Built-in Serum evaluation engine
  inspect   Inspect AI framework (if installed)
  lm-eval   lm-evaluation-harness (if installed)
```

---

### `serum test list`

List test results for a fingerprint.

```bash
serum test list [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--fingerprint TEXT` | Filter by fingerprint ID |
| `--model TEXT` | Filter by model |
| `--results-path PATH` | Results directory |

---

### `serum test report`

Generate detailed report for a test run.

```bash
serum test report [OPTIONS] TEST_ID
```

| Option | Description |
|--------|-------------|
| `--format TEXT` | Output format: text, json, html |
| `--output PATH` | Save report to file |

---

## Registry Commands

Interact with the fingerprint registry.

### `serum registry sync`

Sync registry metadata from remote.

```bash
serum registry sync [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--force` | Force re-download even if cached |
| `--url TEXT` | Custom registry URL |

**Example:**

```bash
serum registry sync
```

---

### `serum registry search`

Search for fingerprints in the registry.

```bash
serum registry search [OPTIONS] QUERY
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
serum registry search "legal contracts" --type legal --verified
```

**Output:**

```
Search Results for "legal contracts":

  fp_legal_contracts_xyz    Legal Contracts      v1.2.0  ✓ verified
  fp_nda_templates_abc      NDA Templates        v1.0.0
  fp_contract_analysis_123  Contract Analysis    v2.0.0  ✓ verified
```

---

### `serum registry pull`

Download a fingerprint from the registry.

```bash
serum registry pull [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--version TEXT` | Specific version to pull |
| `--output PATH` | Output directory |
| `--export-format TEXT` | Convert to format: inspect, lm-eval |

**Example:**

```bash
serum registry pull fp_legal_contracts_xyz --version 1.2.0
```

---

### `serum registry cache`

Manage local fingerprint cache.

```bash
serum registry cache COMMAND
```

**Subcommands:**

| Command | Description |
|---------|-------------|
| `status` | Show cache statistics |
| `clear` | Clear all cached fingerprints |
| `clear --fingerprint ID` | Clear specific fingerprint |

---

### `serum registry push`

Push a fingerprint to the Serum registry.

```bash
serum registry push [OPTIONS] FINGERPRINT_PATH
```

| Option | Description |
|--------|-------------|
| `--name TEXT` | Override fingerprint name |
| `--description TEXT` | Description for registry |
| `--tags TEXT` | Comma-separated tags |
| `--private` | Mark as private (requires authentication) |
| `--force` | Overwrite existing entry |

**Example:**

```bash
serum registry push ./fingerprints/fp_legal_abc \
  --name "Legal Contracts" \
  --tags "legal,contracts,nda" \
  --description "Behavioral evaluation for legal contract analysis"
```

---

### `serum registry config`

Configure registry settings.

```bash
serum registry config [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--url TEXT` | Set registry URL |
| `--token TEXT` | Set authentication token |
| `--show` | Show current configuration |

**Examples:**

```bash
# Show current config
serum registry config --show

# Set custom registry URL
serum registry config --url https://my-registry.example.com
```

---

## Dashboard Commands

Web-based UI for managing fingerprints and evaluations.

### `serum dashboard start`

Start the dashboard server.

```bash
serum dashboard start [OPTIONS]
```

| Option | Description | Default |
|--------|-------------|---------|
| `--port, -p` | Port to listen on | 8000 |
| `--host, -h` | Host to bind to | 127.0.0.1 |
| `--fingerprints, -f` | Fingerprints directory | ./fingerprints |
| `--results, -r` | Test results directory | ./test_results |
| `--reload` | Enable hot reload (development) | False |

**Examples:**

```bash
# Start on default port
serum dashboard start

# Start on custom port with specific directories
serum dashboard start \
  --port 3000 \
  --fingerprints ./my-fingerprints \
  --results ./my-results

# Development mode with auto-reload
serum dashboard start --reload
```

---

### `serum dashboard info`

Show current dashboard configuration.

```bash
serum dashboard info
```

**Output:**

```
Dashboard Configuration

API Settings:
  Host: 127.0.0.1
  Port: 8000
  Prefix: /api/v1

Paths:
  Fingerprints: ./fingerprints
  Results: ./test_results

Features:
  Auth: Disabled
  Rate Limit: Disabled
```

---

## Export Commands

Export fingerprints to other formats.

### `serum export huggingface`

Push a behavioral fingerprint to HuggingFace Hub.

```bash
serum export huggingface [OPTIONS] FINGERPRINT_PATH
```

| Option | Description |
|--------|-------------|
| `--repo, -r` | HuggingFace repo ID (e.g., `username/dataset-name`) (required) |
| `--version, -v` | Specific fingerprint version to push |
| `--private` | Create private repository |
| `--token` | HuggingFace API token (or use `HF_TOKEN` env var) |
| `--message, -m` | Custom commit message |
| `--create-pr` | Create pull request instead of direct push |
| `--local-only` | Export locally without pushing |
| `--output, -o` | Output directory for local export |

**Examples:**

```bash
# Push to HuggingFace Hub
serum export huggingface ./fingerprints/fp_legal_abc -r myuser/legal-eval

# Push as private dataset
serum export huggingface ./fingerprints/fp_legal_abc -r myuser/legal-eval --private

# Export locally first (for review)
serum export huggingface ./fingerprints/fp_legal_abc --local-only -o ./hf_export

# Create PR instead of direct push
serum export huggingface ./fingerprints/fp_legal_abc -r myorg/legal-eval --create-pr
```

---

### `serum push-hf`

Shorthand for pushing to HuggingFace Hub.

```bash
serum push-hf [OPTIONS] FINGERPRINT_PATH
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
serum push-hf ./fingerprints/fp_legal_abc -r myuser/legal-eval
serum push-hf ./fingerprints/fp_legal_abc -r myuser/legal-eval --private
```

---

### `serum export inspect`

Export fingerprint to Inspect AI format.

```bash
serum export inspect [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--output PATH` | Output directory |
| `--version TEXT` | Fingerprint version |

**Example:**

```bash
serum export inspect fp_legal_contracts_abc123 --output ./inspect-tasks/
```

Generates:

```
inspect-tasks/
├── task.py           # Inspect AI task definition
└── dataset.jsonl     # Evaluation data
```

---

### `serum export lm-eval`

Export fingerprint to lm-evaluation-harness format.

```bash
serum export lm-eval [OPTIONS] FINGERPRINT_ID
```

| Option | Description |
|--------|-------------|
| `--output PATH` | Output directory |
| `--version TEXT` | Fingerprint version |

**Example:**

```bash
serum export lm-eval fp_legal_contracts_abc123 --output ./lm-eval-tasks/
```

---

### `serum export list-formats`

List available export formats.

```bash
serum export list-formats
```

---

## Dataset Commands (Legacy)

These commands use the legacy workspace system.

### `serum dataset generate`

Generate evaluation dataset from documents.

```bash
serum dataset generate [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--workspace-path PATH` | Yes | Workspace directory |
| `--document-path PATH` | Yes | Path to source document |
| `--dataset-name TEXT` | Yes | Name for the dataset |
| `--model TEXT` | Yes | LLM model for generation |
| `--api-key TEXT` | No | API key |

---

### `serum dataset list`

List datasets in a workspace.

```bash
serum dataset list --workspace-path PATH
```

---

## Utility Commands

### `serum init`

Initialize a new workspace.

```bash
serum init [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--path PATH` | Directory to initialize |
| `--name TEXT` | Workspace name |

---

### `serum models`

Show supported model formats.

```bash
serum models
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

### `serum from-hf`

Create fingerprint from HuggingFace dataset.

```bash
serum from-hf [OPTIONS]
```

| Option | Required | Description |
|--------|----------|-------------|
| `--dataset TEXT` | Yes | HuggingFace dataset ID |
| `--name TEXT` | Yes | Fingerprint name |
| `--max-samples INT` | No | Maximum samples (default: 2000) |
| `--output PATH` | No | Output directory |

**Example:**

```bash
serum from-hf \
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
| `HF_TOKEN` | HuggingFace Hub API token |
| `SERUM_REGISTRY_URL` | Custom registry URL |
| `SERUM_CACHE_DIR` | Cache directory (default: ~/.serum) |
| `SERUM_FINGERPRINT_ROOT` | Default fingerprints directory |
| `SERUM_TEST_RESULTS_ROOT` | Default test results directory |
| `SERUM_API_HOST` | Dashboard API host (default: 127.0.0.1) |
| `SERUM_API_PORT` | Dashboard API port (default: 8000) |

---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Invalid arguments |
| 3 | API error |
| 4 | File not found |
