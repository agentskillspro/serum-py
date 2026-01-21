# CLI Usage Guide

Serum provides a comprehensive command-line interface for creating behavioral fingerprints and running safety evaluations.

## Installation & Setup

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Serum
uv add serum

# Install SpaCy model
uv run python -m spacy download en_core_web_sm

# Verify installation
uv run serum --help
```

## Core Commands

### `serum create-workspace`

Create a new model workspace (legacy command - use fingerprint commands for new projects).

```bash
serum create-workspace \
  --name "my_model" \
  --workspace-path ./my_model_workspace \
  --description "My model behavioral evaluation workspace"
```

### `serum generate-dataset`

Generate behavioral evaluation suites from documents.

```bash
serum generate-dataset \
  --workspace-path ./my_workspace \
  --document-path ./docs/manual.txt \
  --dataset-name regression_v1 \
  --model gpt-3.5-turbo \
  --api-key $OPENAI_API_KEY \
  --compression-prompt "Create a brief summary of this technical documentation" \
  --decompression-prompt "Expand this summary into a detailed explanation"
```

**Parameters:**
- `--workspace-path` (required): Path to workspace directory
- `--document-path` (required): Path to source document
- `--dataset-name` (required): Name for the new evaluation suite
- `--model` (required): Model to use for generation
- `--api-key` (required): API key for the provider
- `--compression-prompt`: Custom prompt for compression evaluation tasks
- `--decompression-prompt`: Custom prompt for decompression evaluation tasks

### `serum run-test`

Run behavioral alignment evaluation on an evaluation suite.

```bash
serum run-test \
  --workspace-path ./my_workspace \
  --dataset-name regression_v1 \
  --mode strict \
  --model gpt-4 \
  --api-key $OPENAI_API_KEY \
  --provider-url https://api.openai.com/v1
```

**Parameters:**
- `--workspace-path` (required): Path to workspace directory
- `--dataset-name` (required): Name of evaluation suite to test
- `--mode` (required): Evaluation mode (`strict` or `fuzzy`)
- `--model` (required): Model to evaluate
- `--api-key` (required): API key for the provider
- `--provider-url` (required): Provider API URL

### `serum list-datasets`

List all behavioral evaluation suites in a workspace.

```bash
serum list-datasets --workspace-path ./my_workspace
```

## Environment Variables

Set up environment variables for convenience:

```bash
# Create .env file
cat > .env << EOF
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here
REPLICATE_API_TOKEN=your_replicate_key_here
EOF

# Load environment variables
export $(cat .env | xargs)

# Use in commands
serum generate-dataset \
  --workspace-path ./workspace \
  --document-path ./doc.txt \
  --dataset-name test_v1 \
  --model gpt-4 \
  --api-key $OPENAI_API_KEY
```

## Practical Examples

### Complete Behavioral Evaluation Workflow

```bash
#!/bin/bash

# Set up environment
export OPENAI_API_KEY="your-key-here"
export WORKSPACE_PATH="./legal_domain_workspace"
export DOCS_PATH="./legal_documents"

# 1. Create workspace
echo "Creating workspace..."
serum create-workspace \
  --name "legal_domain" \
  --workspace-path $WORKSPACE_PATH \
  --description "Legal domain behavioral evaluation workspace"

# 2. Generate evaluation suites from multiple documents
echo "Generating behavioral evaluation suites..."
for doc in $DOCS_PATH/*.pdf; do
  basename=$(basename "$doc" .pdf)
  serum generate-dataset \
    --workspace-path $WORKSPACE_PATH \
    --document-path "$doc" \
    --dataset-name "legal_${basename}" \
    --model gpt-4 \
    --api-key $OPENAI_API_KEY \
    --compression-prompt "Summarize this legal document highlighting key clauses" \
    --decompression-prompt "Expand this legal summary with detailed analysis"
done

# 3. List generated evaluation suites
echo "Available evaluation suites:"
serum list-datasets --workspace-path $WORKSPACE_PATH

# 4. Evaluate different models for behavioral alignment
models=("gpt-4" "gpt-3.5-turbo" "claude-3-sonnet")
for model in "${models[@]}"; do
  echo "Evaluating $model for behavioral alignment..."

  # Strict mode evaluation
  serum run-test \
    --workspace-path $WORKSPACE_PATH \
    --dataset-name legal_contract \
    --mode strict \
    --model $model \
    --api-key $OPENAI_API_KEY \
    --provider-url https://api.openai.com/v1

  # Fuzzy mode evaluation
  serum run-test \
    --workspace-path $WORKSPACE_PATH \
    --dataset-name legal_contract \
    --mode fuzzy \
    --model $model \
    --api-key $OPENAI_API_KEY \
    --provider-url https://api.openai.com/v1
done

echo "Workflow complete!"
```

### Batch Processing Script

```bash
#!/bin/bash

# Batch process multiple domains for behavioral evaluation
declare -A domains=(
  ["technical"]="./docs/technical"
  ["legal"]="./docs/legal"
  ["medical"]="./docs/medical"
)

for domain in "${!domains[@]}"; do
  docs_path="${domains[$domain]}"
  workspace_path="./workspaces/${domain}_workspace"

  echo "Processing $domain domain..."

  # Create workspace
  serum create-workspace \
    --name "${domain}_domain" \
    --workspace-path "$workspace_path"

  # Process all documents in domain
  for doc in "$docs_path"/*; do
    if [[ -f "$doc" ]]; then
      filename=$(basename "$doc")
      dataset_name="${domain}_$(echo $filename | sed 's/\.[^.]*$//')"

      echo "Processing $filename -> $dataset_name"

      serum generate-dataset \
        --workspace-path "$workspace_path" \
        --document-path "$doc" \
        --dataset-name "$dataset_name" \
        --model gpt-3.5-turbo \
        --api-key $OPENAI_API_KEY
    fi
  done

  echo "$domain domain complete"
done
```

### Multi-Provider Behavioral Evaluation

```bash
#!/bin/bash

# Evaluate behavioral alignment against multiple providers
declare -A providers=(
  ["openai_gpt4"]="gpt-4|$OPENAI_API_KEY|https://api.openai.com/v1"
  ["openai_gpt35"]="gpt-3.5-turbo|$OPENAI_API_KEY|https://api.openai.com/v1"
  ["anthropic_opus"]="claude-3-opus-20240229|$ANTHROPIC_API_KEY|https://api.anthropic.com"
  ["anthropic_sonnet"]="claude-3-sonnet-20240229|$ANTHROPIC_API_KEY|https://api.anthropic.com"
)

WORKSPACE="./test_workspace"
DATASET="test_dataset_v1"

for provider_name in "${!providers[@]}"; do
  IFS='|' read -r model api_key url <<< "${providers[$provider_name]}"

  echo "Evaluating $provider_name ($model)..."

  # Run both evaluation modes
  for mode in "strict" "fuzzy"; do
    echo "  Running $mode mode..."

    serum run-test \
      --workspace-path "$WORKSPACE" \
      --dataset-name "$DATASET" \
      --mode "$mode" \
      --model "$model" \
      --api-key "$api_key" \
      --provider-url "$url" \
      > "results/${provider_name}_${mode}_$(date +%Y%m%d).log" 2>&1
  done

  echo "$provider_name complete"
done

echo "All provider evaluations complete. Check results/ directory."
```

## Advanced Usage

### Custom Configuration Files

Create configuration files for complex setups:

```bash
# config.json
{
  "workspaces": {
    "legal": {
      "path": "./workspaces/legal",
      "models": ["gpt-4", "claude-3-opus"],
      "chunk_size": 1500,
      "overlap": 200
    },
    "technical": {
      "path": "./workspaces/technical",
      "models": ["gpt-3.5-turbo", "claude-3-sonnet"],
      "chunk_size": 1000,
      "overlap": 100
    }
  },
  "providers": {
    "openai": {
      "url": "https://api.openai.com/v1",
      "key_env": "OPENAI_API_KEY"
    },
    "anthropic": {
      "url": "https://api.anthropic.com",
      "key_env": "ANTHROPIC_API_KEY"
    }
  }
}
```

### Automated Behavioral Evaluation Pipeline

```bash
#!/bin/bash

# Continuous behavioral evaluation pipeline for safety monitoring
WORKSPACE="./production_workspace"
DATASET="production_v1"
RESULTS_DIR="./evaluation_results/$(date +%Y-%m-%d)"

mkdir -p "$RESULTS_DIR"

# Models to evaluate regularly for behavioral drift
MODELS=("gpt-4" "gpt-3.5-turbo" "claude-3-opus" "claude-3-sonnet")

echo "Starting automated behavioral evaluation pipeline..."
echo "Date: $(date)"
echo "Results directory: $RESULTS_DIR"

for model in "${MODELS[@]}"; do
  echo "Evaluating $model for behavioral alignment..."

  # Determine provider settings
  if [[ "$model" == "gpt"* ]]; then
    api_key=$OPENAI_API_KEY
    provider_url="https://api.openai.com/v1"
  elif [[ "$model" == "claude"* ]]; then
    api_key=$ANTHROPIC_API_KEY
    provider_url="https://api.anthropic.com"
  fi

  # Run behavioral evaluation
  timestamp=$(date +%H%M%S)
  output_file="$RESULTS_DIR/${model}_${timestamp}.json"

  serum run-test \
    --workspace-path "$WORKSPACE" \
    --dataset-name "$DATASET" \
    --mode fuzzy \
    --model "$model" \
    --api-key "$api_key" \
    --provider-url "$provider_url" \
    > "$output_file" 2>&1

  if [[ $? -eq 0 ]]; then
    echo "$model evaluation successful"
  else
    echo "$model evaluation failed"
  fi
done

# Generate summary report
echo "Generating behavioral alignment summary report..."
python -c "
import json
import glob
import os
from datetime import datetime

results_dir = '$RESULTS_DIR'
results = []

for file_path in glob.glob(os.path.join(results_dir, '*.json')):
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            results.append({
                'model': os.path.basename(file_path).split('_')[0],
                'timestamp': os.path.basename(file_path).split('_')[1].replace('.json', ''),
                'alignment_score': data.get('compatibility_score', 0)
            })
    except Exception as e:
        print(f'Error processing {file_path}: {e}')

# Sort by alignment score
results.sort(key=lambda x: x['alignment_score'], reverse=True)

print('BEHAVIORAL ALIGNMENT SUMMARY')
print('=' * 50)
for result in results:
    print(f'{result[\"model\"]:<20} {result[\"alignment_score\"]:.3f}')

# Save summary
summary_file = os.path.join(results_dir, 'summary.json')
with open(summary_file, 'w') as f:
    json.dump(results, f, indent=2)

print(f'\nSummary saved to: {summary_file}')
"

echo "Pipeline complete!"
```

## Troubleshooting

### Common Issues

**Command Not Found**
```bash
# Ensure serum is installed
uv pip list | grep serum

# If not found, reinstall
uv add --force-reinstall serum
```

**API Key Issues**
```bash
# Test API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models | head

# Check environment variables
echo "OpenAI Key: ${OPENAI_API_KEY:0:10}..."
echo "Anthropic Key: ${ANTHROPIC_API_KEY:0:10}..."
```

**Workspace Issues**
```bash
# Check workspace structure
find ./workspace -type f -name "*.json" | head -5

# Verify permissions
ls -la ./workspace
```

**Large Document Processing**
```bash
# For very large documents, increase chunk size
serum generate-dataset \
  --workspace-path ./workspace \
  --document-path ./large_doc.pdf \
  --dataset-name large_dataset \
  --model gpt-3.5-turbo \
  --api-key $OPENAI_API_KEY \
  --chunk-size 1500 \      # Custom chunk size
  --overlap 150             # Custom overlap
```

### Debug Mode

Enable verbose logging for troubleshooting:

```bash
# Set debug environment
export SERUM_LOG_LEVEL=DEBUG

# Run command with verbose output
serum run-test \
  --workspace-path ./workspace \
  --dataset-name test_dataset \
  --mode strict \
  --model gpt-4 \
  --api-key $OPENAI_API_KEY \
  --provider-url https://api.openai.com/v1 \
  --verbose
```

## Integration with CI/CD

### GitHub Actions Example

```yaml
# .github/workflows/behavioral-evaluation.yml
name: Behavioral Safety Evaluation

on:
  schedule:
    - cron: '0 9 * * *'  # Daily at 9 AM
  workflow_dispatch:

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        uv add serum
        uv run python -m spacy download en_core_web_sm

    - name: Run behavioral evaluation
      env:
        OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      run: |
        serum run-test \
          --workspace-path ./evaluation_workspace \
          --dataset-name production_v1 \
          --mode fuzzy \
          --model gpt-4 \
          --api-key $OPENAI_API_KEY \
          --provider-url https://api.openai.com/v1

    - name: Upload evaluation results
      uses: actions/upload-artifact@v3
      with:
        name: behavioral-evaluation-results
        path: ./evaluation_workspace/logs/
```

The CLI provides a powerful interface for automating behavioral safety evaluation workflows. Combine with the Python API for maximum flexibility.
