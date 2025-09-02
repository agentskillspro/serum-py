#!/usr/bin/env python3
"""
Example script demonstrating CLI usage of Decomp
"""
import os
import sys

def main():
    print("Decomp - LLM Regression Suite CLI Examples")
    print("=" * 40)
    
    # Example 1: Create workspace
    print("\n1. Creating a workspace:")
    print("   decomp create-workspace --name my_model --workspace-path ./my_model_workspace")
    
    # Example 2: Generate dataset
    print("\n2. Generating a dataset:")
    print("   decomp generate-dataset --workspace-path ./my_model_workspace \\")
    print("     --document-path ./docs/manual.txt --dataset-name regression_v1 \\")
    print("     --model gpt-3.5-turbo --api-key YOUR_API_KEY \\")
    print("     --compression-prompt \"Create a brief summary of this technical documentation\" \\")
    print("     --decompression-prompt \"Expand this summary into a detailed explanation\"")
    
    # Example 3: Run regression test
    print("\n3. Running regression testing:")
    print("   decomp run-test --workspace-path ./my_model_workspace \\")
    print("     --dataset-name regression_v1 --mode strict \\")
    print("     --model gpt-3.5-turbo --api-key YOUR_API_KEY \\")
    print("     --provider-url https://api.openai.com/v1")
    
    # Example 4: List datasets
    print("\n4. Listing datasets in workspace:")
    print("   decomp list-datasets --workspace-path ./my_model_workspace")

if __name__ == "__main__":
    main()