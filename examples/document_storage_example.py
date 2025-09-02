"""
Example demonstrating raw document storage in the Decomp workspace.
"""
import asyncio
import tempfile
import os
from decomp import DatasetGenerator, DatasetConfig


async def example_document_storage():
    """Example of storing raw documents in the workspace."""
    # Create a workspace
    workspace_path = "./example_workspace"
    
    # Configure dataset generation
    dataset_config = DatasetConfig(
        model="gpt-3.5-turbo",
        api_key="your-openai-api-key"
    )
    
    # Create a temporary document for testing
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("""
This is a sample document that we'll use to demonstrate the raw document storage feature.
The document will be stored in the workspace's docs directory when we create a dataset.

This ensures that we have a portable and reproducible environment for our fingerprinting work.
        """.strip())
        temp_doc_path = f.name
    
    try:
        # Initialize the generator with workspace
        generator = DatasetGenerator(dataset_config, workspace_path)
        
        # Create a dataset from the document
        # This will automatically store the raw document in the workspace
        dataset_name = await generator.create_dataset(temp_doc_path, "example_dataset")
        
        print(f"Created dataset: {dataset_name}")
        print(f"Raw document stored in workspace")
        
        # Show the workspace structure
        print("\nWorkspace structure:")
        print(f"  {workspace_path}/")
        print(f"  ├── manifest.json")
        print(f"  ├── docs/")
        print(f"  │   └── {os.path.basename(temp_doc_path)}")
        print(f"  ├── datasets/")
        print(f"  │   └── {dataset_name}/")
        print(f"  │       ├── manifest.json")
        print(f"  │       └── instructions.json")
        print(f"  └── logs/")
        
    finally:
        # Clean up temporary file
        os.unlink(temp_doc_path)


if __name__ == "__main__":
    print("=== Decomp Raw Document Storage Example ===")
    asyncio.run(example_document_storage())
