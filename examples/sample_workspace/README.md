# Sample Workspace

This is a sample workspace to demonstrate the Decomp regression testing suite.

## Contents

- `sample_document.txt`: A sample technical documentation file
- `manifest.json`: Workspace manifest file

## Usage

To use this sample workspace with Decomp:

1. Create a dataset from the sample document:
   ```
   decomp generate-dataset --workspace-path . \
     --document-path sample_document.txt --dataset-name sample_test \
     --model gpt-3.5-turbo --api-key YOUR_API_KEY
   ```

2. Run regression testing:
   ```
   decomp run-test --workspace-path . \
     --dataset-name sample_test --mode strict \
     --model gpt-3.5-turbo --api-key YOUR_API_KEY \
     --provider-url https://api.openai.com/v1
   ```

3. List datasets in the workspace:
   ```
   decomp list-datasets --workspace-path .
   ```