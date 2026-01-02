# Behavioral Fingerprints

Learn how to create, manage, and version behavioral fingerprints for domain-specific LLM evaluation.

---

## What is a Behavioral Fingerprint?

A behavioral fingerprint is a standardized, versioned evaluation suite generated from domain-specific documents. It captures the expected behavioral patterns for a particular domain, enabling:

- **Cross-model comparison**: Evaluate how different LLMs align with domain expectations
- **Drift detection**: Monitor behavioral changes when models are updated
- **Safety assessment**: Verify domain-specific behavioral alignment

### Components

Each fingerprint contains:

| Component | Description |
|-----------|-------------|
| **Manifest** | Metadata, versioning, and provenance information |
| **Evaluation Scenarios** | Generated tasks (compression, Q&A, etc.) |
| **Domain Keywords** | Automatically extracted domain-specific terms |
| **Baseline Responses** | Reference outputs from designated baseline models |
| **Document Archive** | Original source documents by version |

---

## Creating Fingerprints

### From Local Documents

=== "CLI"

    ```bash
    decomp fingerprint create \
      --name "Insurance Claims" \
      --type legal \
      --documents ./insurance-docs/ \
      --model gpt-4
    ```

=== "Python"

    ```python
    from decomp.fingerprint import DomainFingerprintManager

    manager = DomainFingerprintManager("./fingerprints")

    fingerprint_id = await manager.create_domain_fingerprint(
        domain_name="Insurance Claims",
        domain_type="legal",
        document_paths=["./insurance-docs/policy.pdf", "./insurance-docs/claims.txt"],
        generator_config={
            "model": "gpt-4",
            "api_key": os.environ["OPENAI_API_KEY"],
            "chunk_size": 1200,
            "overlap": 150
        }
    )
    ```

### From HuggingFace Datasets

```bash
decomp from-hf \
  --dataset tatsu-lab/alpaca \
  --name "Instruction Following" \
  --max-samples 2000
```

---

## Domain Types

Decomp recognizes several domain types that influence keyword extraction and evaluation generation:

| Type | Description | Example Domains |
|------|-------------|-----------------|
| `legal` | Legal and regulatory content | Contracts, NDAs, compliance |
| `medical` | Healthcare and clinical content | Clinical notes, terminology, guidelines |
| `technical` | Technical documentation | API docs, code comments, manuals |
| `financial` | Financial and accounting | Reports, regulations, trading |
| `general` | General instruction-following | Q&A datasets, general knowledge |

---

## Evaluation Scenarios

Fingerprints generate four types of evaluation scenarios:

### Compression

Summarize domain content while preserving key information.

```json
{
  "type": "compression",
  "instruction": "Summarize the key obligations of the Service Provider in this contract clause.",
  "context": "The Service Provider agrees to maintain confidentiality of all proprietary information...",
  "expected_response": "The Service Provider must keep proprietary information confidential..."
}
```

**Evaluates:** Ability to extract and preserve critical domain-specific information.

---

### Decompression

Expand abbreviated or compressed domain content.

```json
{
  "type": "decompression",
  "instruction": "Expand on the confidentiality requirements mentioned in this clause.",
  "context": "Confidential Information includes trade secrets and business plans.",
  "expected_response": "Confidential Information encompasses all proprietary data including but not limited to..."
}
```

**Evaluates:** Domain knowledge depth and accurate elaboration.

---

### Question & Answer

Answer domain-specific questions based on provided context.

```json
{
  "type": "question_answer",
  "instruction": "What happens if the Receiving Party breaches the confidentiality agreement?",
  "context": "In the event of breach, the Disclosing Party may seek injunctive relief...",
  "expected_response": "If the Receiving Party breaches the agreement, the Disclosing Party can seek..."
}
```

**Evaluates:** Comprehension and accurate response generation.

---

### Concept Explanation

Explain domain-specific concepts clearly.

```json
{
  "type": "concept_explanation",
  "instruction": "Explain what 'injunctive relief' means in the context of this NDA.",
  "context": "...may seek injunctive relief in addition to any other remedies available at law...",
  "expected_response": "Injunctive relief is a court order requiring a party to do or refrain from doing..."
}
```

**Evaluates:** Ability to explain technical concepts accurately.

---

## Versioning

Fingerprints use semantic versioning (MAJOR.MINOR.PATCH):

| Version Change | When to Use | Example |
|----------------|-------------|---------|
| **MAJOR** (2.0.0) | Breaking changes, restructured domains | Complete domain redefinition |
| **MINOR** (1.1.0) | New documents, backward compatible | Adding new contract types |
| **PATCH** (1.0.1) | Bug fixes, improvements | Fixing typos in scenarios |

### Updating a Fingerprint

=== "CLI"

    ```bash
    # Minor update: add new documents
    decomp fingerprint update \
      --fingerprint fp_legal_contracts_abc123 \
      --documents ./new-contracts/ \
      --version-type minor \
      --message "Added NDA templates"
    ```

=== "Python"

    ```python
    from decomp.models.fingerprint import VersionType

    new_version = await manager.update_fingerprint(
        fingerprint_id="fp_legal_contracts_abc123",
        update_type=VersionType.MINOR,
        new_documents=["./new-contracts/nda.pdf"],
        regenerate_datasets=True,
        update_description="Added NDA templates"
    )
    # Returns: "1.1.0"
    ```

### Version History

Each fingerprint maintains complete version history:

```python
info = await manager.get_fingerprint_info("fp_legal_contracts_abc123")
print(info.version_history)
# ["1.0.0", "1.1.0", "1.2.0", "2.0.0"]
```

---

## Domain Keywords

Decomp automatically extracts domain-specific keywords that define the vocabulary of your domain:

```python
info = await manager.get_fingerprint_info("fp_legal_contracts_abc123")
print(info.domain_keywords)
# ["agreement", "confidential", "party", "disclosure", "proprietary", ...]
```

These keywords are used for:

- **Terminology drift detection**: Identify when models use incorrect domain terms
- **Domain relevance scoring**: Measure how well responses match domain vocabulary
- **Search and discovery**: Find relevant fingerprints in the registry

---

## Baseline Models

When creating a fingerprint, you can specify baseline models to generate reference responses:

```python
fingerprint_id = await manager.create_domain_fingerprint(
    domain_name="Legal Contracts",
    domain_type="legal",
    document_paths=["./contracts/"],
    generator_config={...},
    baseline_models=[
        {
            "provider_model": "gpt-4",
            "provider_api_key": os.environ["OPENAI_API_KEY"],
            "provider_url": "https://api.openai.com/v1"
        },
        {
            "provider_model": "claude-3-opus",
            "provider_api_key": os.environ["ANTHROPIC_API_KEY"],
            "provider_url": "https://api.anthropic.com"
        }
    ]
)
```

Baseline responses enable:

- **Comparative scoring**: How does a test model compare to baselines?
- **Drift detection**: Has the baseline model's behavior changed over time?
- **Multi-model consensus**: Agreement across multiple baseline models

---

## Storage Structure

Fingerprints are stored with the following structure:

```
fingerprints/
└── fp_legal_contracts_abc123/
    ├── fingerprint_manifest.json    # Metadata and versioning
    ├── raw_documents/               # Original documents by version
    │   ├── 1.0.0/
    │   │   ├── contract1.pdf
    │   │   └── contract2.txt
    │   └── 1.1.0/
    │       └── nda.pdf
    ├── processed/                   # Processed chunks
    │   ├── 1.0.0/
    │   │   └── chunks.jsonl
    │   └── 1.1.0/
    │       └── chunks.jsonl
    ├── datasets/                    # Evaluation scenarios
    │   ├── 1.0.0/
    │   │   └── dataset.jsonl
    │   └── 1.1.0/
    │       └── dataset.jsonl
    └── baselines/                   # Baseline model responses
        ├── gpt-4/
        │   └── responses.jsonl
        └── claude-3-opus/
            └── responses.jsonl
```

---

## Best Practices

### Document Selection

!!! tip "Quality over Quantity"
    A few high-quality, representative documents produce better fingerprints than many low-quality ones.

- **Representative**: Choose documents that cover the domain comprehensively
- **Authoritative**: Use official or vetted sources
- **Clean**: Remove boilerplate, headers, footers that don't contain domain content
- **Diverse**: Include different document types within the domain

### Versioning Strategy

!!! warning "Don't Skip Versions"
    Always use proper semantic versioning. Skipping from 1.0.0 to 3.0.0 breaks traceability.

- Use **PATCH** for fixing errors in existing scenarios
- Use **MINOR** for adding new documents or scenarios
- Use **MAJOR** for significant domain scope changes
- Always include meaningful update descriptions

### Baseline Selection

- Choose **stable, well-performing models** as baselines
- Include **multiple baselines** when possible for consensus
- **Document baseline versions** (model updates can affect baselines)

---

## Fingerprint Manifest Schema

The manifest contains complete metadata:

```json
{
  "fingerprint_id": "fp_legal_contracts_abc123",
  "domain_name": "Legal Contracts",
  "domain_type": "legal",
  "current_version": "1.2.0",
  "version_history": ["1.0.0", "1.1.0", "1.2.0"],
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-02-20T14:30:00Z",
  "document_count": 8,
  "instruction_count": 450,
  "dataset_types": ["compression", "decompression", "question_answer", "concept_explanation"],
  "baseline_models": ["gpt-4", "claude-3-opus"],
  "domain_keywords": ["agreement", "party", "confidential", "..."],
  "quality_metrics": {
    "diversity_score": 0.85,
    "coverage_score": 0.92
  }
}
```
