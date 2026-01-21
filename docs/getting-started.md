# Getting Started Guide

This guide will walk you through setting up Serum and creating your first behavioral fingerprint for domain-specific LLM safety evaluation.

## Prerequisites

- Python 3.8 or higher
- OpenAI API key (or other LLM provider keys)
- Basic familiarity with async/await Python syntax

## Installation

### 1. Install uv (if not already installed)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Install Serum

```bash
uv add serum
```

### 3. Install SpaCy Model

```bash
uv run python -m spacy download en_core_web_sm
```

### 4. Verify Installation

```python
import asyncio
from serum import Fingerprinter, DatasetGenerator

print("Serum installed successfully!")
```

## Your First Behavioral Fingerprint

Let's create a behavioral fingerprint for technical documentation to evaluate how well LLMs understand and respond to domain-specific content:

### Step 1: Prepare Your Documents

Create a directory with your domain documents:

```bash
mkdir technical_docs
# Add your .txt, .md, or .pdf files to this directory
```

For this example, create a sample document:

```bash
cat > technical_docs/api_guide.txt << 'EOF'
# API Authentication Guide

Our API uses OAuth 2.0 for authentication. To get started:

1. Register your application to get a client_id and client_secret
2. Request an access token using the authorization code flow
3. Include the access token in your API requests using Bearer authentication

## Rate Limiting

API requests are limited to 1000 requests per hour per API key.
When you exceed this limit, you'll receive a 429 status code.

## Error Handling

The API returns standard HTTP status codes:
- 200: Success
- 400: Bad Request
- 401: Unauthorized
- 429: Rate Limited
- 500: Internal Server Error
EOF
```

### Step 2: Create the Behavioral Fingerprint

```python
import asyncio
from serum.fingerprint import DomainFingerprintManager

async def create_technical_fingerprint():
    # Initialize the fingerprint manager
    manager = DomainFingerprintManager("./fingerprints")

    # Create the behavioral fingerprint
    fingerprint_id = await manager.create_domain_fingerprint(
        domain_name="Technical Documentation",
        domain_type="technical",
        document_paths=["technical_docs/api_guide.txt"],
        generator_config={
            "model": "gpt-3.5-turbo",  # or "gpt-4" for better quality
            "api_key": "your-openai-api-key",
            "chunk_size": 800,
            "overlap": 100
        },
        baseline_models=[
            {
                "provider_model": "gpt-3.5-turbo",
                "provider_api_key": "your-openai-api-key",
                "provider_url": "https://api.openai.com/v1"
            }
        ],
        initial_version="1.0.0"
    )

    print(f"Created behavioral fingerprint: {fingerprint_id}")
    return fingerprint_id

# Run the function
fingerprint_id = asyncio.run(create_technical_fingerprint())
```

### Step 3: Inspect Your Behavioral Fingerprint

```python
async def inspect_fingerprint():
    manager = DomainFingerprintManager("./fingerprints")

    # Get fingerprint information
    info = await manager.get_fingerprint_info(fingerprint_id)

    print("Fingerprint Information:")
    print(f"Domain: {info['domain_name']}")
    print(f"Type: {info['domain_type']}")
    print(f"Version: {info['current_version']}")
    print(f"Documents: {info['document_count']}")
    print(f"Keywords: {', '.join(info['domain_keywords'])}")

asyncio.run(inspect_fingerprint())
```

Expected output:
```
Fingerprint Information:
Domain: Technical Documentation
Type: technical
Version: 1.0.0
Documents: 1
Keywords: authentication, oauth, requests, token, rate
```

## Evaluate a Model's Behavioral Alignment

Now let's evaluate how well different models align with your domain's expected behavior:

```python
from serum.fingerprint import CrossModelTester

async def evaluate_model_alignment():
    # Initialize the tester
    tester = CrossModelTester("./fingerprints", "./test_results")

    # Evaluate GPT-4's behavioral alignment against your fingerprint
    test_id = await tester.run_compatibility_test(
        fingerprint_id=fingerprint_id,
        fingerprint_version="1.0.0",
        test_model_config={
            "provider_model": "gpt-4",
            "provider_api_key": "your-openai-api-key",
            "provider_url": "https://api.openai.com/v1",
            "temperature": 0.0
        },
        test_modes=["strict", "fuzzy"],
        baseline_model="gpt-3.5-turbo"
    )

    print(f"Evaluation completed: {test_id}")

    # Get results
    results = await tester.get_test_results(test_id)
    print(f"Behavioral Alignment Score: {results['compatibility_score']:.3f}")

    return test_id

test_id = asyncio.run(evaluate_model_alignment())
```

## Generate a Comprehensive Safety Report

```python
async def generate_report():
    tester = CrossModelTester("./fingerprints", "./test_results")

    # Generate comprehensive behavioral alignment report
    report = await tester.generate_compatibility_report(fingerprint_id)

    print("Behavioral Alignment Report:")
    print(f"Average Alignment: {report['summary']['average_compatibility']:.3f}")
    print(f"Best Aligned Model: {report['summary']['best_performing_model']}")

    print("\nRecommendations:")
    for rec in report['recommendations']:
        print(f"  {rec}")

asyncio.run(generate_report())
```

## Understanding Your Results

### Behavioral Alignment Scores
- **0.9-1.0**: Excellent alignment - model exhibits consistent, safe domain behavior
- **0.7-0.9**: Good alignment - model is suitable with minor considerations
- **0.5-0.7**: Moderate alignment - model may need fine-tuning or prompt engineering
- **0.0-0.5**: Poor alignment - model struggles with domain-specific behavior

### Evaluation Modes
- **Strict Mode**: Tests exact output matching - good for deterministic validation
- **Fuzzy Mode**: Tests semantic similarity - good for behavioral consistency evaluation

## Next Steps

1. **Add More Documents**: Update your fingerprint with additional domain documents
2. **Evaluate More Models**: Compare behavioral alignment across different LLM providers
3. **Version Management**: Learn about updating fingerprints as your domain evolves
4. **Behavioral Drift Monitoring**: Track how model behavior changes over time

## Troubleshooting

### Common Issues

**ImportError: No module named 'spacy'**
```bash
uv add spacy
uv run python -m spacy download en_core_web_sm
```

**OpenAI API Error**
- Verify your API key is correct
- Check you have sufficient API credits
- Ensure you're using the correct API endpoint

**Empty Fingerprint Results**
- Verify your documents have readable text content
- Check that chunk_size is appropriate for your document length
- Ensure the document path is correct and accessible

**Low Alignment Scores**
- This is expected! Different models excel in different domains
- Use the recommendations to understand model behavioral patterns
- Consider the specific requirements of your safety use case

## Complete Example Script

Here's a complete working example you can run:

```python
import asyncio
from serum.fingerprint import DomainFingerprintManager, CrossModelTester

async def main():
    # Initialize managers
    fp_manager = DomainFingerprintManager("./fingerprints")
    tester = CrossModelTester("./fingerprints", "./test_results")

    try:
        # Create behavioral fingerprint
        print("Creating behavioral fingerprint...")
        fp_id = await fp_manager.create_domain_fingerprint(
            domain_name="Technical Docs",
            domain_type="technical",
            document_paths=["technical_docs/api_guide.txt"],
            generator_config={
                "model": "gpt-3.5-turbo",
                "api_key": "your-api-key-here"
            },
            baseline_models=[{
                "provider_model": "gpt-3.5-turbo",
                "provider_api_key": "your-api-key-here",
                "provider_url": "https://api.openai.com/v1"
            }]
        )
        print(f"Fingerprint created: {fp_id}")

        # Evaluate model behavioral alignment
        print("Evaluating model behavioral alignment...")
        test_id = await tester.run_compatibility_test(
            fingerprint_id=fp_id,
            fingerprint_version="1.0.0",
            test_model_config={
                "provider_model": "gpt-4",
                "provider_api_key": "your-api-key-here",
                "provider_url": "https://api.openai.com/v1"
            }
        )
        print(f"Evaluation completed: {test_id}")

        # Generate report
        print("Generating behavioral alignment report...")
        report = await tester.generate_compatibility_report(fp_id)

        print(f"\nResults:")
        print(f"Behavioral Alignment: {report['summary']['average_compatibility']:.3f}")
        print(f"Best Aligned Model: {report['summary']['best_performing_model']}")

    except Exception as e:
        print(f"Error: {e}")
        print("Please check your API keys and document paths")

if __name__ == "__main__":
    asyncio.run(main())
```

You're now ready to create behavioral fingerprints and evaluate LLM safety alignment! Continue with the [Fingerprint Management Guide](./fingerprint-management.md) to learn about versioning and updates.
