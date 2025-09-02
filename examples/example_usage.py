"""
Example usage of the Decomp fingerprinting service with workspace.
"""
import asyncio
from decomp import Fingerprinter, DatasetGenerator, Config, DatasetConfig


async def example_workflow():
    \"\"\"Example of using the fingerprinting service with workspace.\"\"\"
    # Create a workspace for your model
    workspace_path = \"./example_workspace\"
    
    # Configure the fingerprinting service
    config = Config(
        provider_url=\"https://api.openai.com/v1\",
        provider_model=\"gpt-3.5-turbo\",
        provider_api_key=\"your-openai-api-key\"
    )
    
    # Initialize the fingerprinter with workspace
    fingerprinter = Fingerprinter(config, workspace_path)
    
    # Configure dataset generation
    dataset_config = DatasetConfig(
        model=\"gpt-3.5-turbo\",
        api_key=\"your-openai-api-key\"
    )
    
    # Initialize the generator with workspace
    generator = DatasetGenerator(dataset_config, workspace_path)
    
    # Generate a dataset from a document
    print(\"Generating dataset...\")
    try:
        dataset_name = await generator.create_dataset(\"path/to/document.txt\", \"example_dataset\")
        print(f\"Generated dataset: {dataset_name}\")
    except Exception as e:
        print(f\"Error generating dataset: {e}\")
        return
    
    # Run strict mode fingerprinting
    print(\"\\nRunning strict mode...\")
    try:
        results = await fingerprinter.strict_mode(\"example_dataset\")
        print(\"Strict mode results:\")
        print(f\"Accuracy: {results['drift_report']['summary']['accuracy']}\")
    except Exception as e:
        print(f\"Error in strict mode: {e}\")
    
    # Run fuzzy mode fingerprinting
    print(\"\\nRunning fuzzy mode...\")
    try:
        results = await fingerprinter.fuzzy_mode(\"example_dataset\")
        print(\"Fuzzy mode results:\")
        print(f\"Consistency: {results['drift_report']['summary']['consistency']}\")
    except Exception as e:
        print(f\"Error in fuzzy mode: {e}\")


if __name__ == \"__main__\":
    print(\"=== Decomp Fingerprinting Example with Workspace ===\")
    asyncio.run(example_workflow())