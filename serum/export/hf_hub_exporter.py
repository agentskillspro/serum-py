"""
HuggingFace Hub exporter for behavioral fingerprints.

This module exports serum behavioral fingerprints to HuggingFace Hub as datasets,
enabling community sharing and discovery of domain-specific evaluation suites.

Example usage:
    from serum.export import HFHubExporter

    # Export locally
    exporter = HFHubExporter()
    result = exporter.export(fingerprint_path, output_path)

    # Push to HuggingFace Hub
    result = exporter.push_to_hub(
        fingerprint_path="./fingerprints/fp_legal_abc",
        repo_id="myuser/legal-behavioral-eval",
        private=False
    )
"""

import json
import os
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Dict, List, Optional

from .base import BaseExporter, ExportFormat, ExportedInstruction, ExportResult


class HFHubExporter(BaseExporter):
    """
    Export behavioral fingerprints to HuggingFace Hub as datasets.

    Creates a HF dataset repository with:
    - data/: JSONL files with instruction data
    - README.md: Dataset card with YAML frontmatter
    - metadata.json: Fingerprint manifest metadata

    Authentication:
    - HF_TOKEN environment variable
    - huggingface-cli login (stored in ~/.huggingface/token)
    - Explicit token parameter
    """

    format = ExportFormat.HF_HUB

    # Dataset card template constants
    TASK_CATEGORIES = ["text-generation", "text2text-generation"]
    LANGUAGE = ["en"]

    def __init__(
        self,
        token: Optional[str] = None,
        verbose: bool = False,
    ):
        """
        Initialize HF Hub exporter.

        Args:
            token: HuggingFace API token. If None, attempts to read from
                   HF_TOKEN env var or cached login.
            verbose: Print progress information.
        """
        super().__init__(verbose=verbose)
        self._token = token or os.getenv("HF_TOKEN")
        self._api = None  # Lazy-loaded HfApi instance

    @property
    def api(self):
        """Lazy-load HfApi to defer import until needed."""
        if self._api is None:
            try:
                from huggingface_hub import HfApi
            except ImportError:
                raise ImportError(
                    "huggingface_hub not installed. "
                    "Install with: uv add 'serum[hf]'"
                )
            self._api = HfApi(token=self._token)
        return self._api

    def push_to_hub(
        self,
        fingerprint_path: Path,
        repo_id: str,
        version: Optional[str] = None,
        private: bool = False,
        commit_message: Optional[str] = None,
        create_pr: bool = False,
    ) -> Dict[str, Any]:
        """
        Push a behavioral fingerprint to HuggingFace Hub.

        Args:
            fingerprint_path: Path to fingerprint directory.
            repo_id: HF Hub repository ID (e.g., "username/dataset-name").
            version: Specific fingerprint version to push.
            private: Create private repository.
            commit_message: Custom commit message.
            create_pr: Create a pull request instead of direct push.

        Returns:
            Dict with push results including repo_url and commit_info.
        """
        fingerprint_path = Path(fingerprint_path)

        # Load fingerprint data using base class methods
        manifest, instructions = self._load_fingerprint(fingerprint_path, version)

        # Normalize instructions
        normalized = self._normalize_instructions(instructions, manifest)

        # Determine task name
        task_name = self._sanitize_task_name(
            manifest.get("domain_name", "behavioral_eval")
        )

        # Create temporary directory for staging
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Export to local format first
            export_result = self._do_export(
                normalized, manifest, temp_path, task_name
            )

            if not export_result.success:
                return {
                    "success": False,
                    "errors": export_result.errors,
                }

            # Create/update repository
            repo_url = self._create_or_update_repo(repo_id, private)

            # Build commit message
            fp_version = manifest.get("version", manifest.get("current_version", "1.0.0"))
            commit_msg = commit_message or (
                f"Update {manifest.get('domain_name', 'behavioral fingerprint')} "
                f"v{fp_version}"
            )

            # Push to hub
            try:
                commit_info = self.api.upload_folder(
                    folder_path=str(temp_path),
                    repo_id=repo_id,
                    repo_type="dataset",
                    commit_message=commit_msg,
                    create_pr=create_pr,
                )

                return {
                    "success": True,
                    "repo_url": repo_url,
                    "repo_id": repo_id,
                    "commit_info": {
                        "commit_url": getattr(commit_info, "commit_url", None),
                        "commit_message": commit_msg,
                    },
                    "version": fp_version,
                    "instruction_count": len(normalized),
                    "private": private,
                    "create_pr": create_pr,
                }
            except Exception as e:
                return {
                    "success": False,
                    "errors": [str(e)],
                    "repo_id": repo_id,
                }

    def _create_or_update_repo(self, repo_id: str, private: bool) -> str:
        """
        Create repository if it doesn't exist, return repo URL.

        Args:
            repo_id: HuggingFace repository ID.
            private: Whether the repo should be private.

        Returns:
            Repository URL.
        """
        try:
            repo_url = self.api.create_repo(
                repo_id=repo_id,
                repo_type="dataset",
                private=private,
                exist_ok=True,
            )
            return f"https://huggingface.co/datasets/{repo_id}"
        except Exception as e:
            # If repo exists, just return the URL
            if "already exists" in str(e).lower():
                return f"https://huggingface.co/datasets/{repo_id}"
            raise

    def _do_export(
        self,
        instructions: List[ExportedInstruction],
        manifest: Dict[str, Any],
        output_path: Path,
        task_name: str,
    ) -> ExportResult:
        """
        Export to HuggingFace dataset format (for staging before push).

        Creates the file structure expected by HF Hub:
        - data/train.jsonl
        - README.md (dataset card)
        - metadata.json
        """
        files_created = []
        errors = []

        try:
            # Create data directory
            data_dir = output_path / "data"
            data_dir.mkdir(parents=True, exist_ok=True)

            # Write JSONL data file
            data_file = data_dir / "train.jsonl"
            type_counts: Dict[str, int] = {}

            with open(data_file, "w", encoding="utf-8") as f:
                for inst in instructions:
                    doc = {
                        "id": inst.id,
                        "instruction": inst.instruction,
                        "input": inst.input_text,
                        "output": inst.expected_output,
                        "instruction_type": inst.instruction_type,
                        "domain_keywords": inst.domain_keywords,
                    }
                    f.write(json.dumps(doc, ensure_ascii=False) + "\n")

                    # Count instruction types
                    t = inst.instruction_type
                    type_counts[t] = type_counts.get(t, 0) + 1

            files_created.append("data/train.jsonl")

            # Generate dataset card
            readme_content = self._generate_dataset_card(
                manifest, task_name, len(instructions), type_counts
            )
            readme_path = output_path / "README.md"
            readme_path.write_text(readme_content, encoding="utf-8")
            files_created.append("README.md")

            # Write metadata
            metadata = {
                "fingerprint_id": manifest.get("fingerprint_id"),
                "domain_name": manifest.get("domain_name"),
                "domain_type": manifest.get("domain_type"),
                "version": manifest.get("version", manifest.get("current_version")),
                "instruction_count": len(instructions),
                "type_distribution": type_counts,
                "domain_keywords": manifest.get("domain_keywords", []),
                "exported_at": datetime.now().isoformat(),
                "source": "serum",
                "source_url": "https://github.com/agentskillspro/serum-py",
            }
            metadata_path = output_path / "metadata.json"
            metadata_path.write_text(
                json.dumps(metadata, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
            files_created.append("metadata.json")

            return ExportResult(
                success=True,
                output_path=output_path,
                format=self.format,
                task_count=len(instructions),
                files_created=files_created,
                errors=errors,
                metadata={
                    "task_name": task_name,
                    "type_distribution": type_counts,
                },
            )

        except Exception as e:
            errors.append(str(e))
            return ExportResult(
                success=False,
                output_path=output_path,
                format=self.format,
                task_count=0,
                files_created=files_created,
                errors=errors,
                metadata={},
            )

    def _generate_dataset_card(
        self,
        manifest: Dict[str, Any],
        task_name: str,
        instruction_count: int,
        type_distribution: Dict[str, int],
    ) -> str:
        """
        Generate HuggingFace dataset card (README.md) with YAML frontmatter.

        Args:
            manifest: Fingerprint manifest data.
            task_name: Sanitized task name.
            instruction_count: Total number of instructions.
            type_distribution: Count of each instruction type.

        Returns:
            Complete README.md content with YAML frontmatter.
        """
        domain_name = manifest.get("domain_name", "Behavioral Fingerprint")
        domain_type = manifest.get("domain_type", "general")
        version = manifest.get("version", manifest.get("current_version", "1.0.0"))
        description = manifest.get(
            "description",
            "Domain-specific behavioral evaluation dataset for LLM safety assessment."
        )
        keywords = manifest.get("domain_keywords", [])[:10]
        license_type = manifest.get("license", "mit")

        # Build YAML frontmatter
        yaml_frontmatter = f"""---
license: {license_type}
task_categories:
  - text-generation
  - text2text-generation
language:
  - en
tags:
  - serum
  - behavioral-evaluation
  - llm-safety
  - domain-specific
  - {domain_type}
pretty_name: "{domain_name}"
size_categories:
  - {self._get_size_category(instruction_count)}
---
"""

        # Build markdown content
        markdown_content = f"""
# {domain_name} - Behavioral Evaluation Dataset

**Domain Type:** {domain_type}
**Version:** {version}
**Instructions:** {instruction_count:,}
**Generated:** {datetime.now().strftime('%Y-%m-%d')}

## Description

{description}

This dataset is a **behavioral fingerprint** created with [Serum](https://github.com/agentskillspro/serum-py),
enabling domain-specific behavioral evaluation for LLMs without requiring ML expertise.

## Dataset Structure

### Data Fields

- `id`: Unique instruction identifier
- `instruction`: The evaluation prompt/question
- `input`: Additional context (may be empty)
- `output`: Expected response for behavioral alignment
- `instruction_type`: Category ({', '.join(type_distribution.keys())})
- `domain_keywords`: Relevant domain terminology

### Instruction Type Distribution

| Type | Count | Percentage |
|------|-------|------------|
"""

        total = sum(type_distribution.values())
        for itype, count in sorted(type_distribution.items(), key=lambda x: -x[1]):
            pct = (count / total * 100) if total > 0 else 0
            markdown_content += f"| {itype} | {count:,} | {pct:.1f}% |\n"

        # Add domain keywords section if available
        keywords_section = ""
        if keywords:
            keywords_section = f"""
## Domain Keywords

{', '.join(f'`{kw}`' for kw in keywords)}
"""

        markdown_content += f"""
{keywords_section}
## Usage

### With Serum (Recommended)

```python
from serum.integrations import HFDatasetAdapter

# Load this dataset as a behavioral fingerprint
adapter = HFDatasetAdapter("{task_name}")
manifest, instructions = adapter.to_fingerprint(
    name="{domain_name}",
    domain_type="{domain_type}"
)

# Run behavioral evaluation against any model
from serum.fingerprint import CrossModelTester
tester = CrossModelTester("./fingerprints", "./results")
await tester.run_compatibility_test(
    fingerprint_id="...",
    test_model_config={{"model": "openai/gpt-4"}}
)
```

### With HuggingFace Datasets

```python
from datasets import load_dataset

dataset = load_dataset("{task_name}")
print(dataset["train"][0])
```

### CLI Evaluation

```bash
# Install serum
uv add serum

# Run evaluation against your model
serum test eval ./fingerprints/{task_name} -m openai/gpt-4 --mode fuzzy
```

## About Serum

Serum is a behavioral evaluation framework that enables domain-specific LLM safety
assessment. Key features:

- **Document to Fingerprint**: Transform your domain documents into standardized evaluation suites
- **Evaluate Any Model**: One fingerprint works with GPT-4, Claude, Llama, or any LLM
- **Monitor Behavioral Drift**: Detect when model updates change domain-specific behavior
- **Community Registry**: Share and discover behavioral fingerprints

Learn more: [Serum Documentation](https://github.com/agentskillspro/serum-py)

## Citation

If you use this dataset in your research, please cite:

```bibtex
@software{{serum,
  title = {{Serum: Domain-Specific Behavioral Evaluation for LLMs}},
  url = {{https://github.com/agentskillspro/serum-py}},
  year = {{2024}}
}}
```

## License

This dataset is released under the {license_type.upper()} license.
Please check the original source documents' licenses before commercial use.
"""

        return yaml_frontmatter + markdown_content

    def _get_size_category(self, count: int) -> str:
        """Map instruction count to HF size category."""
        if count < 1000:
            return "n<1K"
        elif count < 10000:
            return "1K<n<10K"
        elif count < 100000:
            return "10K<n<100K"
        elif count < 1000000:
            return "100K<n<1M"
        else:
            return "n>1M"
