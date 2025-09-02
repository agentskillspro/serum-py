"""
Main CLI entry point for Decomp - LLM Regression Suite
"""
import argparse
import asyncio
import sys
import os
from pathlib import Path
from typing import Optional

from .. import Fingerprinter, DatasetGenerator, Config, DatasetConfig
from ..workspace.manager import WorkspaceManager
from ..models.workspace import ModelManifest, DatasetManifest


def create_workspace(args):
    """Create a new model workspace."""
    workspace_path = Path(args.workspace_path)
    if workspace_path.exists():
        print(f"Workspace already exists at {workspace_path}")
        return

    workspace_path.mkdir(parents=True, exist_ok=True)
    
    # Create initial manifest
    manifest = ModelManifest(
        name=args.name or workspace_path.name,
        version="0.1.0",
        description=args.description or "LLM Regression Testing Workspace",
        created_at=None,  # Will be set by Pydantic
        updated_at=None,  # Will be set by Pydantic
    )
    
    # Create workspace manager and initialize
    workspace = WorkspaceManager(str(workspace_path))
    
    print(f"Created workspace at {workspace_path}")


def list_datasets(args):
    """List datasets in the workspace."""
    workspace_path = Path(args.workspace_path)
    if not workspace_path.exists():
        print(f"Workspace not found at {workspace_path}")
        return

    workspace = WorkspaceManager(str(workspace_path))
    datasets = workspace.list_datasets()
    
    if datasets:
        print("Datasets in workspace:")
        for dataset in datasets:
            print(f"  - {dataset}")
    else:
        print("No datasets found in workspace")


def generate_dataset(args):
    """Generate a new dataset from a document."""
    workspace_path = Path(args.workspace_path)
    if not workspace_path.exists():
        print(f"Workspace not found at {workspace_path}")
        return

    # Configure dataset generation
    dataset_config = DatasetConfig(
        model=args.model,
        api_key=args.api_key,
    )

    # Initialize the generator with workspace
    generator = DatasetGenerator(dataset_config, str(workspace_path))
    
    # Generate dataset
    async def _generate():
        dataset_name = await generator.create_dataset(
            args.document_path, 
            args.dataset_name,
            compression_prompt=args.compression_prompt,
            decompression_prompt=args.decompression_prompt
        )
        print(f"Generated dataset: {dataset_name}")
    
    asyncio.run(_generate())


def run_regression_test(args):
    """Run regression testing on a dataset."""
    workspace_path = Path(args.workspace_path)
    if not workspace_path.exists():
        print(f"Workspace not found at {workspace_path}")
        return

    # Configure the fingerprinting service
    config = Config(
        provider_url=args.provider_url,
        provider_model=args.model,
        provider_api_key=args.api_key
    )

    # Initialize the fingerprinter with workspace
    fingerprinter = Fingerprinter(config, str(workspace_path))
    
    # Run regression testing
    async def _test():
        if args.mode == "strict":
            results = await fingerprinter.strict_mode(args.dataset_name)
            print("Strict mode results:")
            print(results["drift_report"])
        elif args.mode == "fuzzy":
            results = await fingerprinter.fuzzy_mode(args.dataset_name)
            print("Fuzzy mode results:")
            print(results["drift_report"])
    
    asyncio.run(_test())


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        prog="decomp",
        description="Decomp - LLM Regression Suite CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  # Create a new workspace
  decomp create-workspace --name my_model --workspace-path ./my_model_workspace
  
  # Generate a dataset from documentation
  decomp generate-dataset --workspace-path ./my_model_workspace \\
    --document-path ./docs/manual.txt --dataset-name regression_v1 \\
    --model gpt-3.5-turbo --api-key YOUR_API_KEY \\
    --compression-prompt "Create a brief summary of this technical documentation" \\
    --decompression-prompt "Expand this summary into a detailed explanation"
  
  # Run strict mode regression testing
  decomp run-test --workspace-path ./my_model_workspace \\
    --dataset-name regression_v1 --mode strict \\
    --model gpt-3.5-turbo --api-key YOUR_API_KEY \\
    --provider-url https://api.openai.com/v1
  
  # List datasets in workspace
  decomp list-datasets --workspace-path ./my_model_workspace
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Create workspace command
    create_parser = subparsers.add_parser("create-workspace", help="Create a new model workspace")
    create_parser.add_argument("--name", help="Workspace name")
    create_parser.add_argument("--workspace-path", required=True, help="Path to workspace directory")
    create_parser.add_argument("--description", help="Workspace description")
    create_parser.set_defaults(func=create_workspace)
    
    # List datasets command
    list_parser = subparsers.add_parser("list-datasets", help="List datasets in workspace")
    list_parser.add_argument("--workspace-path", required=True, help="Path to workspace directory")
    list_parser.set_defaults(func=list_datasets)
    
    # Generate dataset command
    generate_parser = subparsers.add_parser("generate-dataset", help="Generate a new dataset from a document")
    generate_parser.add_argument("--workspace-path", required=True, help="Path to workspace directory")
    generate_parser.add_argument("--document-path", required=True, help="Path to source document")
    generate_parser.add_argument("--dataset-name", required=True, help="Name for the new dataset")
    generate_parser.add_argument("--model", required=True, help="Model to use for generation")
    generate_parser.add_argument("--api-key", required=True, help="API key for the provider")
    generate_parser.add_argument("--compression-prompt", default="Summarize the following text", help="Prompt for compression tasks")
    generate_parser.add_argument("--decompression-prompt", default="Expand on the following summary", help="Prompt for decompression tasks")
    generate_parser.set_defaults(func=generate_dataset)
    
    # Run regression test command
    test_parser = subparsers.add_parser("run-test", help="Run regression testing on a dataset")
    test_parser.add_argument("--workspace-path", required=True, help="Path to workspace directory")
    test_parser.add_argument("--dataset-name", required=True, help="Name of dataset to test")
    test_parser.add_argument("--mode", choices=["strict", "fuzzy"], required=True, help="Testing mode")
    test_parser.add_argument("--model", required=True, help="Model to use for testing")
    test_parser.add_argument("--api-key", required=True, help="API key for the provider")
    test_parser.add_argument("--provider-url", required=True, help="Provider API URL")
    test_parser.set_defaults(func=run_regression_test)
    
    # Parse arguments and execute
    args = parser.parse_args()
    
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()