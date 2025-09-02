"""
Workspace manager for model workspaces.
"""
import json
import os
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
from ..models.workspace import ModelManifest, DatasetManifest, RunLog


class WorkspaceManager:
    """Manager for model workspaces with manifests and logs."""
    
    def __init__(self, workspace_path: str):
        """
        Initialize workspace manager.
        
        Args:
            workspace_path: Path to the workspace directory
        """
        self.workspace_path = Path(workspace_path)
        self.manifest_path = self.workspace_path / "manifest.json"
        self.datasets_path = self.workspace_path / "datasets"
        self.logs_path = self.workspace_path / "logs"
        self.docs_path = self.workspace_path / "docs"
        
        # Create workspace directories if they don't exist
        self.workspace_path.mkdir(parents=True, exist_ok=True)
        self.datasets_path.mkdir(exist_ok=True)
        self.logs_path.mkdir(exist_ok=True)
        self.docs_path.mkdir(exist_ok=True)
        
        # Load or create manifest
        if self.manifest_path.exists():
            self.manifest = self._load_manifest()
        else:
            self.manifest = ModelManifest(
                name=self.workspace_path.name,
                version="0.1.0",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            self._save_manifest()
    
    def _load_manifest(self) -> ModelManifest:
        """Load manifest from file."""
        with open(self.manifest_path, 'r') as f:
            data = json.load(f)
            # Convert datetime strings back to datetime objects
            data['created_at'] = datetime.fromisoformat(data['created_at'])
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
            return ModelManifest(**data)
    
    def _save_manifest(self):
        """Save manifest to file."""
        # Convert datetime objects to strings for JSON serialization
        data = self.manifest.model_dump()
        data['created_at'] = data['created_at'].isoformat()
        data['updated_at'] = data['updated_at'].isoformat()
        
        with open(self.manifest_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def store_document(self, document_path: str, document_name: Optional[str] = None) -> str:
        """
        Store a raw document in the workspace.
        
        Args:
            document_path: Path to the source document
            document_name: Optional name for the stored document
            
        Returns:
            Name of the stored document
        """
        if document_name is None:
            document_name = Path(document_path).name
            
        # Copy document to workspace docs directory
        stored_path = self.docs_path / document_name
        shutil.copy2(document_path, stored_path)
        
        return document_name
    
    def create_dataset_manifest(self, name: str, generated_by: str, 
                              source_documents: List[str], 
                              generation_params: Dict[str, Any]) -> DatasetManifest:
        """
        Create a new dataset manifest.
        
        Args:
            name: Name of the dataset
            generated_by: Model used to generate the dataset
            source_documents: List of source document paths
            generation_params: Parameters used for generation
            
        Returns:
            DatasetManifest object
        """
        dataset_manifest = DatasetManifest(
            name=name,
            version="0.1.0",
            created_at=datetime.now(),
            generated_by=generated_by,
            source_documents=source_documents,
            generation_params=generation_params
        )
        
        # Save dataset manifest
        dataset_dir = self.datasets_path / name
        dataset_dir.mkdir(exist_ok=True)
        manifest_path = dataset_dir / "manifest.json"
        
        # Convert datetime objects to strings for JSON serialization
        data = dataset_manifest.model_dump()
        data['created_at'] = data['created_at'].isoformat()
        
        with open(manifest_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Update model manifest
        if name not in self.manifest.datasets:
            self.manifest.datasets.append(name)
            self.manifest.updated_at = datetime.now()
            self._save_manifest()
        
        return dataset_manifest
    
    def load_dataset_manifest(self, name: str) -> Optional[DatasetManifest]:
        """
        Load a dataset manifest.
        
        Args:
            name: Name of the dataset
            
        Returns:
            DatasetManifest object or None if not found
        """
        manifest_path = self.datasets_path / name / "manifest.json"
        if not manifest_path.exists():
            return None
        
        with open(manifest_path, 'r') as f:
            data = json.load(f)
            # Convert datetime strings back to datetime objects
            data['created_at'] = datetime.fromisoformat(data['created_at'])
            return DatasetManifest(**data)
    
    def log_run(self, run_log: RunLog):
        """
        Log a run (dataset generation or fingerprinting).
        
        Args:
            run_log: RunLog object to log
        """
        # Save run log
        log_file = self.logs_path / f"{run_log.run_id}.json"
        
        # Convert datetime objects to strings for JSON serialization
        data = run_log.model_dump()
        data['started_at'] = data['started_at'].isoformat()
        if data['completed_at']:
            data['completed_at'] = data['completed_at'].isoformat()
        
        with open(log_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_run_log(self, run_id: str) -> Optional[RunLog]:
        """
        Get a run log by ID.
        
        Args:
            run_id: ID of the run log
            
        Returns:
            RunLog object or None if not found
        """
        log_file = self.logs_path / f"{run_id}.json"
        if not log_file.exists():
            return None
        
        with open(log_file, 'r') as f:
            data = json.load(f)
            # Convert datetime strings back to datetime objects
            data['started_at'] = datetime.fromisoformat(data['started_at'])
            if data['completed_at']:
                data['completed_at'] = datetime.fromisoformat(data['completed_at'])
            return RunLog(**data)