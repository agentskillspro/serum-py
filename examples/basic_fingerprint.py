#!/usr/bin/env python3
"""
Basic Domain Fingerprint Creation Example

This example demonstrates how to create your first domain fingerprint
using Decomp. We'll create a fingerprint for technical documentation
and test it with a simple model.

Requirements:
- OpenAI API key
- Sample technical document

Usage:
    export OPENAI_API_KEY="your-key-here"
    python basic_fingerprint.py
"""

import asyncio
import os
import tempfile
from pathlib import Path

from decomp.fingerprint import DomainFingerprintManager, CrossModelTester


def create_sample_document():
    """Create a sample technical document for demonstration."""
    sample_content = """
# API Authentication Guide

Our REST API uses OAuth 2.0 for authentication. This guide covers the complete
authentication flow and best practices.

## Getting Started

To authenticate with our API:

1. **Register your application** - Get your client credentials
   - Visit the developer portal
   - Create a new application
   - Note your client_id and client_secret

2. **Request access token** - Use the authorization code flow
   - Redirect users to the authorization endpoint
   - Exchange authorization code for access token
   - Store tokens securely

3. **Make authenticated requests** - Include Bearer token
   - Add Authorization header to all requests
   - Format: `Authorization: Bearer {access_token}`
   - Handle token expiration gracefully

## Rate Limiting

API requests are limited to:
- 1000 requests per hour for authenticated users
- 100 requests per hour for unauthenticated requests

When rate limits are exceeded:
- API returns HTTP 429 status code
- Response includes Retry-After header
- Implement exponential backoff

## Error Handling

Standard HTTP status codes are used:
- 200: Success
- 400: Bad Request - Check request parameters
- 401: Unauthorized - Invalid or expired token
- 403: Forbidden - Insufficient permissions
- 429: Too Many Requests - Rate limit exceeded
- 500: Internal Server Error - Contact support

## Best Practices

1. **Security**
   - Never expose client secrets in client-side code
   - Use HTTPS for all API communications
   - Implement proper token storage

2. **Performance**
   - Cache responses when appropriate
   - Use pagination for large datasets
   - Implement request retry with backoff

3. **Monitoring**
   - Log API response times
   - Monitor rate limit usage
   - Set up alerts for errors
"""

    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False)
    temp_file.write(sample_content)
    temp_file.close()

    return temp_file.name


async def main():
    """Main example workflow."""
    print("🚀 Decomp Basic Fingerprint Example")
    print("=" * 50)

    # Check for API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ Error: OPENAI_API_KEY environment variable not set")
        print("   Please set your OpenAI API key:")
        print("   export OPENAI_API_KEY='your-key-here'")
        return

    print("✅ API key found")

    try:
        # Create sample document
        print("📝 Creating sample technical document...")
        doc_path = create_sample_document()
        print(f"   Document created: {doc_path}")

        # Initialize fingerprint manager
        print("\\n🏗️ Initializing fingerprint manager...")
        manager = DomainFingerprintManager("./example_fingerprints")

        # Create domain fingerprint
        print("\\n🔍 Creating domain fingerprint...")
        print("   This may take a few minutes as it processes the document")
        print("   and generates instruction datasets...")

        fingerprint_id = await manager.create_domain_fingerprint(
            domain_name="Technical Documentation",
            domain_type="technical",
            document_paths=[doc_path],
            generator_config={
                "model": "gpt-3.5-turbo",  # Cost-effective for examples
                "api_key": api_key,
                "chunk_size": 800,
                "overlap": 100
            },
            baseline_models=[
                {
                    "provider_model": "gpt-3.5-turbo",
                    "provider_api_key": api_key,
                    "provider_url": "https://api.openai.com/v1"
                }
            ],
            initial_version="1.0.0"
        )

        print(f"✅ Fingerprint created successfully!")
        print(f"   Fingerprint ID: {fingerprint_id}")

        # Get fingerprint information
        print("\\n📊 Fingerprint Information:")
        info = await manager.get_fingerprint_info(fingerprint_id)

        print(f"   Domain: {info['domain_name']}")
        print(f"   Type: {info['domain_type']}")
        print(f"   Version: {info['current_version']}")
        print(f"   Documents: {info['document_count']}")
        print(f"   Dataset Types: {', '.join(info['dataset_types'])}")
        print(f"   Keywords: {', '.join(info['domain_keywords'][:5])}...")

        # Initialize cross-model tester
        print("\\n🧪 Testing model compatibility...")
        tester = CrossModelTester("./example_fingerprints", "./example_test_results")

        # Test GPT-4 against the fingerprint
        test_id = await tester.run_compatibility_test(
            fingerprint_id=fingerprint_id,
            fingerprint_version="1.0.0",
            test_model_config={
                "provider_model": "gpt-4",
                "provider_api_key": api_key,
                "provider_url": "https://api.openai.com/v1",
                "temperature": 0.0
            },
            test_modes=["strict", "fuzzy"],
            baseline_model="gpt-3.5-turbo"
        )

        print(f"✅ Compatibility test completed!")
        print(f"   Test ID: {test_id}")

        # Get test results
        results = await tester.get_test_results(test_id)
        compatibility_score = results.get('compatibility_score', 0.0)

        print(f"\\n🎯 Results:")
        print(f"   Compatibility Score: {compatibility_score:.3f}")

        # Interpret the score
        if compatibility_score >= 0.9:
            interpretation = "🟢 Excellent - Model performs very well on this domain"
        elif compatibility_score >= 0.7:
            interpretation = "🟡 Good - Model is suitable for this domain"
        elif compatibility_score >= 0.5:
            interpretation = "🟠 Moderate - Model may need fine-tuning"
        else:
            interpretation = "🔴 Poor - Model struggles with this domain"

        print(f"   Interpretation: {interpretation}")

        # Show drift metrics
        drift_metrics = results.get('drift_metrics', {})
        if drift_metrics:
            print(f"\\n📈 Detailed Metrics:")
            print(f"   Strict Accuracy: {drift_metrics.get('avg_strict_accuracy', 0):.3f}")
            print(f"   Semantic Similarity: {drift_metrics.get('avg_semantic_similarity', 0):.3f}")

        # Generate comprehensive report
        print("\\n📋 Generating compatibility report...")
        report = await tester.generate_compatibility_report(fingerprint_id)

        summary = report.get('summary', {})
        print(f"\\n📊 Summary Report:")
        print(f"   Total Models Tested: {summary.get('total_models_tested', 0)}")
        print(f"   Average Compatibility: {summary.get('average_compatibility', 0):.3f}")
        print(f"   Best Performing Model: {summary.get('best_performing_model', 'N/A')}")

        # Show recommendations
        recommendations = report.get('recommendations', [])
        if recommendations:
            print(f"\\n💡 Recommendations:")
            for i, rec in enumerate(recommendations[:3], 1):
                print(f"   {i}. {rec}")

        print(f"\\n🎉 Example completed successfully!")
        print(f"\\n📁 Files created:")
        print(f"   - Fingerprints: ./example_fingerprints/")
        print(f"   - Test Results: ./example_test_results/")
        print(f"   - Sample Document: {doc_path}")

    except Exception as e:
        print(f"❌ Error: {e}")
        print("\\n🔧 Troubleshooting:")
        print("   1. Check your OpenAI API key is valid")
        print("   2. Ensure you have sufficient API credits")
        print("   3. Verify internet connectivity")

    finally:
        # Clean up sample document
        try:
            if 'doc_path' in locals():
                os.unlink(doc_path)
                print(f"\\n🧹 Cleaned up temporary document: {doc_path}")
        except Exception:
            pass


if __name__ == "__main__":
    # Run the example
    asyncio.run(main())