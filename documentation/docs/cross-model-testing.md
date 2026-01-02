# Cross-Model Testing

Evaluate LLMs against behavioral fingerprints to measure alignment and detect drift.

---

## Overview

Cross-model testing evaluates how well a target LLM aligns with the behavioral expectations defined in a fingerprint. This enables:

- **Model selection**: Choose the best model for your domain
- **Regression detection**: Catch behavioral changes after model updates
- **Comparative analysis**: Understand differences between models
- **Safety verification**: Ensure domain-appropriate behavior

---

## Evaluation Modes

### Strict Mode

Exact matching for deterministic validation.

```bash
decomp test run \
  --fingerprint fp_legal_contracts_abc123 \
  --model gpt-4o \
  --mode strict
```

**Metrics calculated:**

| Metric | Description |
|--------|-------------|
| Exact Match | Percentage of responses matching exactly |
| Token Overlap | Shared tokens between response and expected |
| Precision | Accuracy of generated content |

**Best for:**

- Factual accuracy testing
- Terminology consistency
- Format compliance

---

### Fuzzy Mode

Semantic similarity with LLM-as-judge evaluation.

```bash
decomp test run \
  --fingerprint fp_legal_contracts_abc123 \
  --model gpt-4o \
  --mode fuzzy
```

**Metrics calculated:**

| Metric | Description |
|--------|-------------|
| Semantic Similarity | Embedding-based similarity score |
| LLM Judge Score | AI evaluation of response quality |
| Consistency Score | Stability across similar prompts |

**Best for:**

- Behavioral alignment
- Response quality assessment
- Paraphrase tolerance

---

## Running Tests

### Basic Test

=== "CLI"

    ```bash
    decomp test run \
      --fingerprint fp_medical_qa_xyz \
      --model claude-3-sonnet \
      --mode fuzzy
    ```

=== "Python"

    ```python
    from decomp.fingerprint import CrossModelTester

    tester = CrossModelTester("./fingerprints", "./results")

    test_id = await tester.run_compatibility_test(
        fingerprint_id="fp_medical_qa_xyz",
        fingerprint_version="1.0.0",
        test_model_config={
            "provider_model": "claude-3-sonnet",
            "provider_api_key": os.environ["ANTHROPIC_API_KEY"],
            "provider_url": "https://api.anthropic.com"
        },
        test_modes=["fuzzy"]
    )
    ```

### With Baseline Comparison

Compare against a baseline model's responses:

```bash
decomp test run \
  --fingerprint fp_medical_qa_xyz \
  --model claude-3-sonnet \
  --baseline gpt-4 \
  --mode fuzzy
```

### Multiple Modes

Run both strict and fuzzy evaluation:

```python
test_id = await tester.run_compatibility_test(
    fingerprint_id="fp_medical_qa_xyz",
    fingerprint_version="1.0.0",
    test_model_config={...},
    test_modes=["strict", "fuzzy"]  # Both modes
)
```

### Sampled Testing

Test a subset of scenarios for faster iteration:

```bash
decomp test run \
  --fingerprint fp_legal_contracts_abc123 \
  --model gpt-4o \
  --sample-size 100
```

---

## Understanding Results

### Alignment Score

The overall alignment score (0-1) indicates how well the model matches domain expectations:

| Score Range | Interpretation |
|-------------|----------------|
| 0.90 - 1.00 | Excellent alignment |
| 0.80 - 0.89 | Good alignment |
| 0.70 - 0.79 | Acceptable alignment |
| 0.60 - 0.69 | Marginal alignment |
| < 0.60 | Poor alignment |

### Breakdown by Evaluation Type

Results are broken down by scenario type:

```
╭─────────────────────────────────────────────────────────────────╮
│                    Behavioral Alignment Report                   │
├─────────────────────────────────────────────────────────────────┤
│ By Evaluation Type:                                             │
│   • Compression:         89.2%                                  │
│   • Decompression:       85.4%                                  │
│   • Q&A:                 88.1%                                  │
│   • Concept Explanation: 86.5%                                  │
╰─────────────────────────────────────────────────────────────────╯
```

### Drift Metrics

Drift metrics identify specific behavioral changes:

```python
results = await tester.get_test_results(test_id)

print(results.drift_metrics)
# {
#     "terminology_drift": 0.05,      # 5% of responses used incorrect terms
#     "verbosity_variance": 0.12,     # Response length differs by 12%
#     "format_deviation": 0.03,       # 3% of responses had format issues
#     "semantic_drift": 0.08          # 8% semantic distance from baseline
# }
```

### Error Patterns

Common issues identified during evaluation:

```python
print(results.error_patterns)
# [
#     "Terminology drift in confidentiality clauses",
#     "Overly verbose responses for compression tasks",
#     "Missing key terms: 'injunctive relief', 'proprietary'"
# ]
```

---

## Comparing Multiple Models

### Running Comparative Tests

Test multiple models against the same fingerprint:

```bash
# Run tests for each model
decomp test run --fingerprint fp_legal_abc --model gpt-4o
decomp test run --fingerprint fp_legal_abc --model claude-3-opus
decomp test run --fingerprint fp_legal_abc --model llama-3.1-70b

# Generate comparison matrix
decomp test compare --fingerprint fp_legal_abc
```

### Alignment Matrix

```
Model Alignment Matrix for: Legal Contracts v1.0.0

                  Compression  Decompression  Q&A    Concept   Overall
gpt-4o            92.1%        88.7%          91.3%  89.2%     90.3%
claude-3-opus     89.5%        90.2%          88.9%  91.1%     89.9%
llama-3.1-70b     85.2%        82.1%          84.7%  83.5%     83.9%
```

### Programmatic Comparison

```python
# Get all test results for a fingerprint
all_results = await tester.list_test_results(
    fingerprint_id="fp_legal_abc"
)

# Build comparison
comparison = {}
for result in all_results:
    model = result.test_model.model_name
    comparison[model] = {
        "overall": result.compatibility_score,
        "by_type": result.drift_metrics.get("by_type", {})
    }

print(comparison)
```

---

## Drift Detection

### What is Behavioral Drift?

Behavioral drift occurs when a model's responses change over time, potentially due to:

- Model updates or fine-tuning
- API changes
- Prompt sensitivity shifts

### Detecting Drift

Run periodic evaluations to track drift:

```python
# Run test now
test_id_1 = await tester.run_compatibility_test(...)

# ... time passes, model is updated ...

# Run test again
test_id_2 = await tester.run_compatibility_test(...)

# Compare results
results_1 = await tester.get_test_results(test_id_1)
results_2 = await tester.get_test_results(test_id_2)

drift = results_2.compatibility_score - results_1.compatibility_score
if abs(drift) > 0.05:  # 5% threshold
    print(f"Significant drift detected: {drift:+.2%}")
```

### Drift Alerts

Set up automated monitoring:

```python
async def check_for_drift(
    fingerprint_id: str,
    model_config: dict,
    threshold: float = 0.05
):
    tester = CrossModelTester("./fingerprints", "./results")

    # Get previous test
    previous = await tester.get_latest_test(
        fingerprint_id=fingerprint_id,
        model=model_config["provider_model"]
    )

    # Run new test
    new_test_id = await tester.run_compatibility_test(
        fingerprint_id=fingerprint_id,
        test_model_config=model_config,
        ...
    )
    new_results = await tester.get_test_results(new_test_id)

    # Check for drift
    if previous:
        drift = new_results.compatibility_score - previous.compatibility_score
        if abs(drift) > threshold:
            return {
                "alert": True,
                "drift": drift,
                "previous_score": previous.compatibility_score,
                "current_score": new_results.compatibility_score
            }

    return {"alert": False, "current_score": new_results.compatibility_score}
```

---

## Evaluation Engines

Decomp supports multiple evaluation engines:

### Native Engine (Default)

Built-in Decomp evaluation with embedding similarity and LLM-as-judge.

```bash
decomp test run --fingerprint fp_abc --model gpt-4o --engine native
```

### Inspect AI

Use the [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) framework:

```bash
# Export fingerprint to Inspect format
decomp export inspect fp_abc --output ./inspect-tasks/

# Run with Inspect
inspect eval ./inspect-tasks/task.py --model openai/gpt-4o
```

### lm-evaluation-harness

Use [lm-eval](https://github.com/EleutherAI/lm-evaluation-harness):

```bash
# Export to lm-eval format
decomp export lm-eval fp_abc --output ./lm-eval-tasks/

# Run with lm-eval
lm_eval --model hf --model_args pretrained=meta-llama/Llama-3.1-8B \
  --tasks ./lm-eval-tasks/
```

---

## Reports

### Text Report

```bash
decomp test report test_xyz123
```

### JSON Export

```bash
decomp test report test_xyz123 --format json --output results.json
```

### HTML Report

```bash
decomp test report test_xyz123 --format html --output report.html
```

### Programmatic Report Generation

```python
report = await tester.generate_compatibility_report(
    test_id="test_xyz123",
    format="text"
)
print(report)
```

---

## Best Practices

### Test Regularly

!!! tip "Continuous Evaluation"
    Run evaluations after any model update or at regular intervals (weekly/monthly).

### Use Multiple Baselines

Having multiple baseline models provides:

- Consensus scoring (agreement = confidence)
- Fallback comparisons
- Reduced single-model bias

### Start with Fuzzy Mode

!!! recommendation "Recommended Approach"
    Begin with fuzzy mode for behavioral alignment, then add strict mode for critical accuracy requirements.

### Sample First, Full Later

```bash
# Quick validation with 50 samples
decomp test run --fingerprint fp_abc --model gpt-4o --sample-size 50

# If looks good, run full evaluation
decomp test run --fingerprint fp_abc --model gpt-4o
```

### Track History

Keep all test results for historical analysis:

```python
# List historical tests
history = await tester.list_test_results(
    fingerprint_id="fp_legal_abc",
    model="gpt-4o"
)

# Plot trend
scores = [r.compatibility_score for r in history]
dates = [r.created_at for r in history]
```
