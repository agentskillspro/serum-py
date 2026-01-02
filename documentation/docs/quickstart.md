# Quick Start

Create your first behavioral fingerprint and evaluate a model in minutes.

---

## Prerequisites

Before starting, ensure you have:

- Decomp installed ([Installation Guide](getting-started.md))
- SpaCy model downloaded: `python -m spacy download en_core_web_sm`
- An API key set: `export OPENAI_API_KEY="sk-..."`

---

## Option 1: Use a Pre-built Fingerprint

The fastest way to get started is using a fingerprint from the community registry:

```bash
# Sync the registry (downloads metadata only)
decomp registry sync

# Search for fingerprints
decomp registry search "legal"

# Pull a fingerprint
decomp registry pull fp_legal_contracts_abc123

# Evaluate your model against it
decomp test run \
  --fingerprint ./fp_legal_contracts_abc123 \
  --model gpt-4o
```

---

## Option 2: Create Your Own Fingerprint

### Step 1: Prepare Documents

Create a directory with your domain documents:

```bash
mkdir -p ./documents
# Add your text, PDF, or markdown files to ./documents/
```

Example document (`./documents/nda.txt`):

```text
NON-DISCLOSURE AGREEMENT

This Agreement is entered into by and between the Disclosing Party
and the Receiving Party. The Receiving Party agrees to hold all
Confidential Information in strict confidence and not to disclose
such information to any third party without prior written consent.

Confidential Information includes trade secrets, business plans,
customer lists, and proprietary technology.
```

### Step 2: Create a Fingerprint

=== "CLI"

    ```bash
    decomp fingerprint create \
      --name "Legal NDAs" \
      --type legal \
      --documents ./documents/ \
      --model gpt-4 \
      --output ./fingerprints/
    ```

=== "Python"

    ```python
    import asyncio
    from decomp.fingerprint import DomainFingerprintManager

    async def main():
        manager = DomainFingerprintManager("./fingerprints")

        fingerprint_id = await manager.create_domain_fingerprint(
            domain_name="Legal NDAs",
            domain_type="legal",
            document_paths=["./documents/nda.txt"],
            generator_config={
                "model": "gpt-4",
                "api_key": os.environ["OPENAI_API_KEY"],
                "chunk_size": 1200,
                "overlap": 150
            }
        )

        print(f"Created fingerprint: {fingerprint_id}")

    asyncio.run(main())
    ```

This generates:

- Evaluation scenarios (compression, decompression, Q&A, concept explanation)
- Domain keywords extracted from your documents
- A versioned manifest with full provenance

### Step 3: Evaluate a Model

=== "CLI"

    ```bash
    decomp test run \
      --fingerprint fp_legal_ndas_abc123 \
      --model claude-3-sonnet \
      --mode fuzzy
    ```

=== "Python"

    ```python
    from decomp.fingerprint import CrossModelTester

    async def evaluate():
        tester = CrossModelTester("./fingerprints", "./results")

        test_id = await tester.run_compatibility_test(
            fingerprint_id="fp_legal_ndas_abc123",
            fingerprint_version="1.0.0",
            test_model_config={
                "provider_model": "claude-3-sonnet",
                "provider_api_key": os.environ["ANTHROPIC_API_KEY"],
                "provider_url": "https://api.anthropic.com"
            },
            test_modes=["fuzzy"]
        )

        # Get results
        results = await tester.get_test_results(test_id)
        print(f"Alignment score: {results.compatibility_score:.2%}")
    ```

### Step 4: View Results

```bash
# List all test results
decomp test list --fingerprint fp_legal_ndas_abc123

# View detailed report
decomp test report --test-id test_xyz123
```

Example output:

```
╭─────────────────────────────────────────────────────────────────╮
│                    Behavioral Alignment Report                   │
├─────────────────────────────────────────────────────────────────┤
│ Fingerprint: Legal NDAs v1.0.0                                  │
│ Test Model: claude-3-sonnet                                     │
│ Mode: fuzzy                                                     │
├─────────────────────────────────────────────────────────────────┤
│ Overall Alignment Score: 87.3%                                  │
│                                                                 │
│ By Evaluation Type:                                             │
│   • Compression:         89.2%                                  │
│   • Decompression:       85.4%                                  │
│   • Q&A:                 88.1%                                  │
│   • Concept Explanation: 86.5%                                  │
├─────────────────────────────────────────────────────────────────┤
│ Drift Patterns Detected:                                        │
│   ⚠ Minor terminology drift in confidentiality clauses         │
│   ✓ Strong alignment on party obligations                      │
╰─────────────────────────────────────────────────────────────────╯
```

---

## Compare Multiple Models

Evaluate several models against the same fingerprint:

```bash
# Run tests for multiple models
decomp test run --fingerprint fp_legal_ndas_abc123 --model gpt-4o
decomp test run --fingerprint fp_legal_ndas_abc123 --model claude-3-opus
decomp test run --fingerprint fp_legal_ndas_abc123 --model llama-3.1-70b

# Generate comparison matrix
decomp test compare --fingerprint fp_legal_ndas_abc123
```

Output:

```
Model Alignment Matrix for: Legal NDAs v1.0.0

                  Compression  Decompression  Q&A    Concept   Overall
gpt-4o            92.1%        88.7%          91.3%  89.2%     90.3%
claude-3-opus     89.5%        90.2%          88.9%  91.1%     89.9%
llama-3.1-70b     85.2%        82.1%          84.7%  83.5%     83.9%
```

---

## What's Next?

<div class="grid cards" markdown>

-   **Fingerprint Management**

    ---

    Learn about versioning, updates, and domain keywords

    [:octicons-arrow-right-24: Fingerprints Guide](fingerprints.md)

-   **Cross-Model Testing**

    ---

    Advanced evaluation workflows and drift detection

    [:octicons-arrow-right-24: Testing Guide](cross-model-testing.md)

-   **Use the Registry**

    ---

    Browse and contribute community fingerprints

    [:octicons-arrow-right-24: Registry Guide](registry.md)

-   **CLI Reference**

    ---

    Complete command-line documentation

    [:octicons-arrow-right-24: CLI Reference](cli-reference.md)

</div>
