"""
Behavioral fingerprint creation and management for domain-specific LLM safety evaluation.

This module provides the core functionality for creating versioned behavioral fingerprints
from domain documents. Behavioral fingerprints are standardized evaluation suites that
capture expected domain behavior, enabling reproducible safety evaluations across models.

Key concepts:
- Behavioral Fingerprint: A versioned evaluation suite capturing expected domain behavior
- Baseline Models: Reference models used to establish behavioral expectations
- Provenance Tracking: Complete audit trail for reproducible safety evaluations
"""
import asyncio
import logging
import uuid
import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

from ..models.fingerprint import (
    FingerprintManifest, DocumentVersion, DatasetGeneration, ModelProvenance,
    BaselineResponse, FingerprintVersionInfo, VersionType, FingerprintUpdate
)
from ..dataset.generator import DatasetGenerator
from ..core.fingerprint import Fingerprinter
from ..workspace.manager import WorkspaceManager
from ..utils.helpers import identify_domain_keywords

logger = logging.getLogger(__name__)


class DomainFingerprintManager:
    """
    Manages behavioral fingerprint lifecycle for domain-specific LLM safety evaluation.

    This class orchestrates the creation, versioning, and updating of behavioral
    fingerprints. Each fingerprint captures expected domain behavior through
    evaluation suites that can be used to assess model behavioral alignment.

    Follows a four-stage behavioral evaluation pipeline:
    - Understanding: Document processing and behavioral requirement analysis
    - Ideation: Generation of diverse behavioral evaluation scenarios
    - Rollout: Baseline model response collection
    - Judgment: Behavioral alignment scoring and drift detection
    """

    def __init__(self, fingerprint_root: str):
        """
        Initialize the behavioral fingerprint manager.

        Args:
            fingerprint_root: Root directory for all behavioral fingerprints
        """
        self.fingerprint_root = Path(fingerprint_root)
        self.fingerprint_root.mkdir(parents=True, exist_ok=True)

    async def create_domain_fingerprint(
        self,
        domain_name: str,
        domain_type: str,
        document_paths: List[str],
        generator_config: Dict[str, Any],
        baseline_models: List[Dict[str, Any]],
        initial_version: str = "1.0.0"
    ) -> str:
        """
        Create a new behavioral fingerprint with full versioning and provenance tracking.

        This method orchestrates the complete behavioral fingerprint creation pipeline:
        1. Process domain documents (Understanding stage)
        2. Generate behavioral evaluation suites (Ideation stage)
        3. Collect baseline model responses (Rollout stage)
        4. Create versioned manifest with full provenance

        Args:
            domain_name: Human-readable name for the domain
            domain_type: Type of domain (technical, legal, medical, etc.)
            document_paths: Paths to source documents for behavioral extraction
            generator_config: Configuration for evaluation suite generation
            baseline_models: List of models to establish behavioral baselines
            initial_version: Starting semantic version (default: 1.0.0)

        Returns:
            Unique fingerprint ID for future reference and evaluation
        """
        fingerprint_id = f"fp_{domain_name.lower().replace(' ', '_')}_{uuid.uuid4().hex[:8]}"
        fingerprint_path = self.fingerprint_root / fingerprint_id

        logger.info(f"Creating domain fingerprint: {fingerprint_id}")

        # Create directory structure
        await self._create_fingerprint_structure(fingerprint_path)

        # Process documents and create first version
        document_version = await self._process_documents(
            document_paths, fingerprint_path, initial_version
        )

        # Generate datasets
        dataset_generation = await self._generate_datasets(
            fingerprint_path, initial_version, generator_config, document_version
        )

        # Generate baseline responses
        baseline_responses = await self._generate_baselines(
            fingerprint_path, initial_version, baseline_models, dataset_generation
        )

        # Create manifest
        manifest = FingerprintManifest(
            fingerprint_id=fingerprint_id,
            domain_name=domain_name,
            domain_type=domain_type,
            current_version=initial_version,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            version_history=[initial_version],
            document_versions=[document_version],
            dataset_generations=[dataset_generation],
            original_generator_models=[dataset_generation.generator_model],
            baseline_models=[resp.model.model_name for resp in baseline_responses],
            domain_keywords=await self._extract_domain_keywords(document_paths)
        )

        # Save manifest
        await self._save_manifest(fingerprint_path, manifest)

        logger.info(f"Domain fingerprint created successfully: {fingerprint_id} v{initial_version}")
        return fingerprint_id

    async def update_fingerprint(
        self,
        fingerprint_id: str,
        update_type: VersionType,
        new_documents: Optional[List[str]] = None,
        removed_documents: Optional[List[str]] = None,
        regenerate_datasets: bool = False,
        update_description: str = ""
    ) -> str:
        """
        Update an existing fingerprint with new version.

        Args:
            fingerprint_id: ID of fingerprint to update
            update_type: Type of version update
            new_documents: New documents to add
            removed_documents: Documents to remove
            regenerate_datasets: Whether to regenerate instruction datasets
            update_description: Description of changes

        Returns:
            New version string
        """
        fingerprint_path = self.fingerprint_root / fingerprint_id
        manifest = await self._load_manifest(fingerprint_path)

        # Calculate new version
        current_version_info = FingerprintVersionInfo.from_string(manifest.current_version)
        new_version_info = current_version_info.increment(update_type)
        new_version = str(new_version_info)

        logger.info(f"Updating fingerprint {fingerprint_id}: {manifest.current_version} -> {new_version}")

        # Create document version
        if new_documents or removed_documents:
            document_version = DocumentVersion(
                version=new_version,
                added_documents=new_documents or [],
                removed_documents=removed_documents or [],
                timestamp=datetime.now(),
                description=update_description,
                document_hashes=await self._compute_document_hashes(new_documents or [])
            )

            # Process new documents
            if new_documents:
                await self._process_documents(
                    new_documents, fingerprint_path, new_version
                )

            manifest.document_versions.append(document_version)

        # Regenerate datasets if requested
        if regenerate_datasets:
            latest_generator = manifest.dataset_generations[-1] if manifest.dataset_generations else None
            if latest_generator:
                dataset_generation = await self._regenerate_datasets(
                    fingerprint_path, new_version, latest_generator
                )
                manifest.dataset_generations.append(dataset_generation)

        # Update manifest
        manifest.current_version = new_version
        manifest.updated_at = datetime.now()
        manifest.version_history.append(new_version)

        # Create update record
        update_record = FingerprintUpdate(
            update_id=str(uuid.uuid4()),
            fingerprint_id=fingerprint_id,
            from_version=manifest.current_version,
            to_version=new_version,
            update_type=update_type,
            timestamp=datetime.now(),
            document_changes=document_version if new_documents or removed_documents else None,
            backward_compatible=update_type != VersionType.MAJOR
        )

        # Save updated manifest and update record
        await self._save_manifest(fingerprint_path, manifest)
        await self._save_update_record(fingerprint_path, update_record)

        logger.info(f"Fingerprint updated successfully: {fingerprint_id} v{new_version}")
        return new_version

    async def get_fingerprint_info(self, fingerprint_id: str) -> Dict[str, Any]:
        """Get comprehensive fingerprint information."""
        fingerprint_path = self.fingerprint_root / fingerprint_id
        manifest = await self._load_manifest(fingerprint_path)

        return {
            "fingerprint_id": manifest.fingerprint_id,
            "domain_name": manifest.domain_name,
            "domain_type": manifest.domain_type,
            "current_version": manifest.current_version,
            "version_history": manifest.version_history,
            "created_at": manifest.created_at,
            "updated_at": manifest.updated_at,
            "document_count": self._count_documents(manifest),
            "dataset_types": self._get_dataset_types(manifest),
            "baseline_models": manifest.baseline_models,
            "domain_keywords": manifest.domain_keywords[:10]  # Top 10 keywords
        }

    async def list_fingerprints(self) -> List[Dict[str, Any]]:
        """List all available fingerprints."""
        fingerprints = []

        for fingerprint_dir in self.fingerprint_root.iterdir():
            if fingerprint_dir.is_dir():
                try:
                    info = await self.get_fingerprint_info(fingerprint_dir.name)
                    fingerprints.append(info)
                except Exception as e:
                    logger.warning(f"Failed to load fingerprint {fingerprint_dir.name}: {e}")

        return sorted(fingerprints, key=lambda x: x["updated_at"], reverse=True)

    async def _create_fingerprint_structure(self, fingerprint_path: Path):
        """Create the standardized fingerprint directory structure."""
        directories = [
            "raw_documents",
            "processed",
            "datasets",
            "baselines",
            "metadata"
        ]

        for directory in directories:
            (fingerprint_path / directory).mkdir(parents=True, exist_ok=True)

    async def _process_documents(
        self,
        document_paths: List[str],
        fingerprint_path: Path,
        version: str
    ) -> DocumentVersion:
        """Process documents for a specific version."""
        version_path = fingerprint_path / "raw_documents" / version
        version_path.mkdir(parents=True, exist_ok=True)

        processed_path = fingerprint_path / "processed" / version
        processed_path.mkdir(parents=True, exist_ok=True)

        # Copy and hash documents
        document_hashes = {}
        copied_docs = []

        for doc_path in document_paths:
            doc_path_obj = Path(doc_path)
            if doc_path_obj.exists():
                # Copy to versioned directory
                target_path = version_path / doc_path_obj.name
                target_path.write_bytes(doc_path_obj.read_bytes())

                # Calculate hash
                content_hash = hashlib.sha256(doc_path_obj.read_bytes()).hexdigest()
                document_hashes[doc_path_obj.name] = content_hash
                copied_docs.append(doc_path_obj.name)

        # Create document version record
        return DocumentVersion(
            version=version,
            added_documents=copied_docs,
            timestamp=datetime.now(),
            document_hashes=document_hashes
        )

    async def _generate_datasets(
        self,
        fingerprint_path: Path,
        version: str,
        generator_config: Dict[str, Any],
        document_version: DocumentVersion
    ) -> DatasetGeneration:
        """Generate instruction datasets for a version."""
        dataset_path = fingerprint_path / "datasets" / version
        dataset_path.mkdir(parents=True, exist_ok=True)

        # Create temporary workspace for generation
        temp_workspace = fingerprint_path / "temp_workspace"
        temp_workspace.mkdir(exist_ok=True)

        try:
            # Initialize dataset generator
            from ..config.settings import DatasetConfig
            config = DatasetConfig(**generator_config)
            generator = DatasetGenerator(config, str(temp_workspace))

            # Generate datasets for all documents in this version
            document_dir = fingerprint_path / "raw_documents" / version
            all_instructions = []

            for doc_file in document_dir.iterdir():
                if doc_file.is_file():
                    dataset_name = f"{doc_file.stem}_{version}"
                    await generator.create_dataset(
                        str(doc_file),
                        dataset_name,
                        include_domain_specific=True
                    )

                    # Move generated dataset to fingerprint structure
                    temp_dataset_path = temp_workspace / "datasets" / dataset_name
                    target_dataset_path = dataset_path / doc_file.stem

                    if temp_dataset_path.exists():
                        # Move the dataset
                        target_dataset_path.mkdir(exist_ok=True)
                        for file in temp_dataset_path.iterdir():
                            (target_dataset_path / file.name).write_text(file.read_text())

            # Create generation record
            return DatasetGeneration(
                version=version,
                generator_model=ModelProvenance(
                    model_name=config.model,
                    provider="openai",  # Could be extracted from config
                    temperature=0.0,
                    generation_timestamp=datetime.now()
                ),
                instruction_types=["compression", "decompression", "question_answer", "concept_explanation"],
                generation_strategy={"include_domain_specific": True},
                timestamp=datetime.now(),
                source_document_version=version
            )

        finally:
            # Clean up temporary workspace
            import shutil
            if temp_workspace.exists():
                shutil.rmtree(temp_workspace)

    async def _generate_baselines(
        self,
        fingerprint_path: Path,
        version: str,
        baseline_models: List[Dict[str, Any]],
        dataset_generation: DatasetGeneration
    ) -> List[BaselineResponse]:
        """Generate baseline responses from specified models."""
        baseline_responses = []

        for model_config in baseline_models:
            baseline_path = fingerprint_path / "baselines" / model_config["model_name"] / version
            baseline_path.mkdir(parents=True, exist_ok=True)

            # Create temporary workspace for fingerprinting
            temp_workspace = fingerprint_path / "temp_baseline_workspace"
            temp_workspace.mkdir(exist_ok=True)

            try:
                # Copy datasets to temp workspace
                dataset_source = fingerprint_path / "datasets" / version
                temp_datasets = temp_workspace / "datasets"
                temp_datasets.mkdir(exist_ok=True)

                import shutil
                if dataset_source.exists():
                    shutil.copytree(dataset_source, temp_datasets, dirs_exist_ok=True)

                # Run fingerprinting
                from ..config.settings import Config
                config = Config(**model_config)
                fingerprinter = Fingerprinter(config, str(temp_workspace))

                # Get first available dataset for baseline
                first_dataset = next(temp_datasets.iterdir()).name if temp_datasets.exists() else None
                if first_dataset:
                    strict_results = await fingerprinter.strict_mode(first_dataset)
                    fuzzy_results = await fingerprinter.fuzzy_mode(first_dataset)

                    # Create baseline response record
                    baseline_response = BaselineResponse(
                        fingerprint_version=version,
                        model=ModelProvenance(
                            model_name=model_config["model_name"],
                            provider=model_config.get("provider", "openai"),
                            temperature=0.0,
                            generation_timestamp=datetime.now()
                        ),
                        responses={
                            "strict": strict_results,
                            "fuzzy": fuzzy_results
                        },
                        quality_scores={
                            "strict_accuracy": strict_results.get("drift_report", {}).get("summary", {}).get("accuracy", 0),
                            "semantic_similarity": fuzzy_results.get("drift_report", {}).get("summary", {}).get("average_semantic_similarity", 0)
                        }
                    )

                    # Save baseline response
                    baseline_file = baseline_path / "baseline_response.json"
                    with open(baseline_file, 'w') as f:
                        json.dump(baseline_response.model_dump(), f, indent=2, default=str)

                    baseline_responses.append(baseline_response)

            finally:
                # Clean up
                if temp_workspace.exists():
                    shutil.rmtree(temp_workspace)

        return baseline_responses

    async def _extract_domain_keywords(self, document_paths: List[str]) -> List[str]:
        """Extract domain-specific keywords from all documents."""
        all_text = ""
        for doc_path in document_paths:
            try:
                with open(doc_path, 'r', encoding='utf-8') as f:
                    all_text += f" {f.read()}"
            except Exception as e:
                logger.warning(f"Failed to read document {doc_path}: {e}")

        return identify_domain_keywords(all_text, top_k=20)

    async def _compute_document_hashes(self, document_paths: List[str]) -> Dict[str, str]:
        """Compute SHA256 hashes for documents."""
        hashes = {}
        for doc_path in document_paths:
            try:
                with open(doc_path, 'rb') as f:
                    content = f.read()
                    hash_value = hashlib.sha256(content).hexdigest()
                    hashes[Path(doc_path).name] = hash_value
            except Exception as e:
                logger.warning(f"Failed to hash document {doc_path}: {e}")
        return hashes

    async def _save_manifest(self, fingerprint_path: Path, manifest: FingerprintManifest):
        """Save fingerprint manifest."""
        manifest_file = fingerprint_path / "fingerprint_manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(manifest.model_dump(), f, indent=2, default=str)

    async def _load_manifest(self, fingerprint_path: Path) -> FingerprintManifest:
        """Load fingerprint manifest."""
        manifest_file = fingerprint_path / "fingerprint_manifest.json"
        with open(manifest_file, 'r') as f:
            data = json.load(f)
            # Convert datetime strings back
            for field in ['created_at', 'updated_at']:
                if field in data:
                    data[field] = datetime.fromisoformat(data[field])
            return FingerprintManifest(**data)

    async def _save_update_record(self, fingerprint_path: Path, update: FingerprintUpdate):
        """Save update record."""
        updates_dir = fingerprint_path / "metadata" / "updates"
        updates_dir.mkdir(parents=True, exist_ok=True)

        update_file = updates_dir / f"{update.update_id}.json"
        with open(update_file, 'w') as f:
            json.dump(update.model_dump(), f, indent=2, default=str)

    def _count_documents(self, manifest: FingerprintManifest) -> int:
        """Count total documents across all versions."""
        total = 0
        for doc_version in manifest.document_versions:
            total += len(doc_version.added_documents)
            total -= len(doc_version.removed_documents)
        return max(0, total)

    def _get_dataset_types(self, manifest: FingerprintManifest) -> List[str]:
        """Get list of dataset types generated."""
        types = set()
        for dataset_gen in manifest.dataset_generations:
            types.update(dataset_gen.instruction_types)
        return list(types)

    async def _regenerate_datasets(
        self,
        fingerprint_path: Path,
        new_version: str,
        previous_generation: DatasetGeneration
    ) -> DatasetGeneration:
        """Regenerate datasets with same parameters but new version."""
        # This would be similar to _generate_datasets but with previous parameters
        # Implementation would reuse the previous generation configuration
        pass