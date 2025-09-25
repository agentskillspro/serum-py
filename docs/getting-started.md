# Getting Started Guide

This guide will walk you through setting up Decomp and creating your first domain fingerprint.

## Prerequisites

- Python 3.8 or higher
- OpenAI API key (or other LLM provider keys)
- Basic familiarity with async/await Python syntax

## Installation

### 1. Install Decomp

```bash
pip install decomp
```

### 2. Install SpaCy Model

```bash
python -m spacy download en_core_web_sm
```

### 3. Verify Installation

```python
import asyncio
from decomp import Fingerprinter, DatasetGenerator

print("✅ Decomp installed successfully!")
```

## Your First Domain Fingerprint

Let's create a fingerprint for technical documentation:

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

### Step 2: Create the Fingerprint

```python
import asyncio
from decomp.fingerprint import DomainFingerprintManager

async def create_technical_fingerprint():
    # Initialize the fingerprint manager
    manager = DomainFingerprintManager("./fingerprints")

    # Create the fingerprint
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

    print(f"✅ Created fingerprint: {fingerprint_id}")
    return fingerprint_id

# Run the function
fingerprint_id = asyncio.run(create_technical_fingerprint())
```

### Step 3: Inspect Your Fingerprint

```python
async def inspect_fingerprint():
    manager = DomainFingerprintManager("./fingerprints")

    # Get fingerprint information
    info = await manager.get_fingerprint_info(fingerprint_id)

    print("📊 Fingerprint Information:")
    print(f"Domain: {info['domain_name']}")
    print(f"Type: {info['domain_type']}")
    print(f"Version: {info['current_version']}")
    print(f"Documents: {info['document_count']}")
    print(f"Keywords: {', '.join(info['domain_keywords'])}")

asyncio.run(inspect_fingerprint())
```

Expected output:
```
📊 Fingerprint Information:
Domain: Technical Documentation
Type: technical
Version: 1.0.0
Documents: 1
Keywords: authentication, oauth, requests, token, rate
```

## Test a Model Against Your Fingerprint

Now let's test how well different models perform on your domain:

```python
from decomp.fingerprint import CrossModelTester

async def test_model_compatibility():
    # Initialize the tester
    tester = CrossModelTester("./fingerprints", "./test_results")

    # Test GPT-4 against your fingerprint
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

    print(f"✅ Test completed: {test_id}")

    # Get results
    results = await tester.get_test_results(test_id)
    print(f"🎯 Compatibility Score: {results['compatibility_score']:.3f}")

    return test_id

test_id = asyncio.run(test_model_compatibility())
```

## Generate a Comprehensive Report

```python
async def generate_report():
    tester = CrossModelTester("./fingerprints", "./test_results")

    # Generate comprehensive compatibility report
    report = await tester.generate_compatibility_report(fingerprint_id)

    print("📈 Compatibility Report:")
    print(f"Average Compatibility: {report['summary']['average_compatibility']:.3f}")
    print(f"Best Model: {report['summary']['best_performing_model']}")

    print("\n💡 Recommendations:")
    for rec in report['recommendations']:
        print(f"  {rec}")

asyncio.run(generate_report())
```

## Understanding Your Results

### Compatibility Scores
- **0.9-1.0**: Excellent compatibility - model performs very well on this domain
- **0.7-0.9**: Good compatibility - model is suitable with minor considerations
- **0.5-0.7**: Moderate compatibility - model may need fine-tuning or prompt engineering
- **0.0-0.5**: Poor compatibility - model struggles with this domain

### Evaluation Modes
- **Strict Mode**: Tests exact output matching - good for deterministic tasks
- **Fuzzy Mode**: Tests semantic similarity - good for creative or varied responses

## Next Steps

1. **Add More Documents**: Update your fingerprint with additional domain documents
2. **Test More Models**: Compare performance across different LLM providers
3. **Version Management**: Learn about updating fingerprints as your domain evolves
4. **Advanced Analytics**: Explore detailed drift analysis and error patterns

## Troubleshooting

### Common Issues

**ImportError: No module named 'spacy'**
```bash
pip install spacy
python -m spacy download en_core_web_sm
```

**OpenAI API Error**
- Verify your API key is correct
- Check you have sufficient API credits
- Ensure you're using the correct API endpoint

**Empty Fingerprint Results**
- Verify your documents have readable text content
- Check that chunk_size is appropriate for your document length
- Ensure the document path is correct and accessible

**Low Compatibility Scores**
- This is normal! Different models excel in different domains
- Use the recommendations to understand model strengths/weaknesses
- Consider the specific requirements of your use case

## Complete Example Script

Here's a complete working example you can run:

```python
import asyncio
from decomp.fingerprint import DomainFingerprintManager, CrossModelTester

async def main():
    # Initialize managers
    fp_manager = DomainFingerprintManager("./fingerprints")
    tester = CrossModelTester("./fingerprints", "./test_results")

    try:
        # Create fingerprint
        print("📝 Creating domain fingerprint...")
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
        print(f"✅ Fingerprint created: {fp_id}")

        # Test compatibility
        print("🧪 Testing model compatibility...")
        test_id = await tester.run_compatibility_test(
            fingerprint_id=fp_id,
            fingerprint_version="1.0.0",
            test_model_config={
                "provider_model": "gpt-4",
                "provider_api_key": "your-api-key-here",
                "provider_url": "https://api.openai.com/v1"
            }
        )
        print(f"✅ Test completed: {test_id}")

        # Generate report
        print("📊 Generating compatibility report...")
        report = await tester.generate_compatibility_report(fp_id)

        print(f"\n🎯 Results:")
        print(f"Compatibility: {report['summary']['average_compatibility']:.3f}")
        print(f"Best Model: {report['summary']['best_performing_model']}")

    except Exception as e:
        print(f"❌ Error: {e}")
        print("Please check your API keys and document paths")

if __name__ == "__main__":
    asyncio.run(main())
```

You're now ready to create domain-specific fingerprints and test LLM compatibility! Continue with the [Fingerprint Management Guide](./fingerprint-management.md) to learn about versioning and updates.