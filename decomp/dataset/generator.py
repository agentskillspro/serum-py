"""
Dataset generation module for creating instruction datasets from documents.
"""
import asyncio
import logging
import uuid
from typing import List, Dict, Any
from datetime import datetime
import spacy
from ..config.settings import DatasetConfig
from ..utils.helpers import batch_process
from ..workspace.manager import WorkspaceManager
from ..models.workspace import RunLog


# Set up logging
logger = logging.getLogger(__name__)


class DatasetException(Exception):
    """Custom exception for dataset generation errors."""
    pass


class DatasetGenerator:
    """Generator for creating instruction datasets from documents."""
    
    def __init__(self, config: DatasetConfig, workspace_path: str):
        """
        Initialize the dataset generator with configuration.
        
        Args:
            config: Configuration object for dataset generation
            workspace_path: Path to the model workspace
        """
        self.config = config
        self.workspace = WorkspaceManager(workspace_path)
        # Load SpaCy model (would need to be installed separately)
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("SpaCy model 'en_core_web_sm' not found. Using fallback chunking method.")
            self.nlp = None
        except Exception as e:
            logger.error(f"Error loading SpaCy model: {e}")
            self.nlp = None
    
    async def create_dataset(self, document_path: str, dataset_name: str, 
                           compression_prompt: str = "Summarize the following text",
                           decompression_prompt: str = "Expand on the following summary") -> str:
        """
        Create instruction dataset from a document and save to workspace.
        
        Args:
            document_path: Path to the source document
            dataset_name: Name for the new dataset
            compression_prompt: Prompt to use for compression tasks
            decompression_prompt: Prompt to use for decompression tasks
            
        Returns:
            Name of the created dataset
            
        Raises:
            DatasetException: If dataset creation fails
        """
        # Create run log
        run_id = str(uuid.uuid4())
        run_log = RunLog(
            run_id=run_id,
            run_type="dataset_generation",
            started_at=datetime.now(),
            status="running",
            model_used=self.config.model,
            parameters={
                "chunk_size": self.config.chunk_size,
                "overlap": self.config.overlap,
                "compression_prompt": compression_prompt,
                "decompression_prompt": decompression_prompt
            }
        )
        self.workspace.log_run(run_log)
        
        try:
            if not document_path:
                raise DatasetException("Document path cannot be empty")
            
            if not dataset_name:
                raise DatasetException("Dataset name cannot be empty")
            
            # Store raw document in workspace
            stored_doc_name = self.workspace.store_document(document_path)
            
            # Load document content
            document_content = await self._load_document(document_path)
            
            if not document_content.strip():
                raise DatasetException("Document is empty")
            
            # Chunk document using SpaCy
            chunks = await self._chunk_document(document_content)
            
            if not chunks:
                raise DatasetException("No chunks generated from document")
            
            # Generate instruction pairs for each chunk
            summary_tasks = [
                self._generate_summary_instruction(chunk, compression_prompt) 
                for chunk in chunks
            ]
            expand_tasks = [
                self._generate_expand_instruction(chunk, decompression_prompt) 
                for chunk in chunks
            ]
            
            summary_instructions = await asyncio.gather(*summary_tasks)
            expand_instructions = await asyncio.gather(*expand_tasks)
            
            # Combine all instructions
            all_instructions = summary_instructions + expand_instructions
            
            # Create dataset manifest with configurable prompts
            dataset_manifest = self.workspace.create_dataset_manifest(
                name=dataset_name,
                generated_by=self.config.model,
                source_documents=[stored_doc_name],  # Reference stored document
                generation_params={
                    "chunk_size": self.config.chunk_size,
                    "overlap": self.config.overlap
                }
            )
            dataset_manifest.instruction_count = len(all_instructions)
            dataset_manifest.compression_prompt = compression_prompt
            dataset_manifest.decompression_prompt = decompression_prompt
            
            # Save updated dataset manifest
            dataset_dir = self.workspace.datasets_path / dataset_name
            manifest_path = dataset_dir / "manifest.json"
            
            # Convert datetime objects to strings for JSON serialization
            data = dataset_manifest.model_dump()
            data['created_at'] = data['created_at'].isoformat()
            
            with open(manifest_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            # Save instructions to dataset directory
            dataset_dir = self.workspace.datasets_path / dataset_name
            instructions_path = dataset_dir / "instructions.json"
            
            # Save instructions to file
            instructions_data = {
                "instructions": all_instructions
            }
            
            import json
            with open(instructions_path, 'w') as f:
                json.dump(instructions_data, f, indent=2)
            
            # Update run log
            run_log.completed_at = datetime.now()
            run_log.status = "completed"
            run_log.results = {
                "dataset_name": dataset_name,
                "instruction_count": len(all_instructions),
                "stored_document": stored_doc_name
            }
            self.workspace.log_run(run_log)
            
            return dataset_name
        except Exception as e:
            logger.error(f"Error creating dataset: {e}")
            # Update run log with error
            run_log.completed_at = datetime.now()
            run_log.status = "failed"
            run_log.error_message = str(e)
            self.workspace.log_run(run_log)
            raise DatasetException(f"Error creating dataset: {e}")
    
    async def _load_document(self, document_path: str) -> str:
        """
        Load document content from file.
        
        Args:
            document_path: Path to the document
            
        Returns:
            Document content as string
            
        Raises:
            DatasetException: If document loading fails
        """
        try:
            with open(document_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error loading document from {document_path}: {e}")
            raise DatasetException(f"Error loading document: {e}")
    
    async def _chunk_document(self, text: str) -> List[str]:
        """
        Chunk document using SpaCy.
        
        Args:
            text: Document text to chunk
            
        Returns:
            List of text chunks
        """
        try:
            if not text.strip():
                return []
            
            if not self.nlp:
                # Fallback if SpaCy model is not available
                chunk_size = self.config.chunk_size
                overlap = self.config.overlap
                chunks = []
                for i in range(0, len(text), chunk_size - overlap):
                    chunk = text[i:i + chunk_size]
                    if chunk.strip():
                        chunks.append(chunk)
                return chunks
            
            # Process with SpaCy
            doc = self.nlp(text)
            chunks = []
            current_chunk = ""
            
            for sent in doc.sents:
                if len(current_chunk) + len(str(sent)) > self.config.chunk_size and current_chunk:
                    chunks.append(current_chunk.strip())
                    # Include overlap
                    current_chunk = current_chunk[-self.config.overlap:] + str(sent)
                else:
                    current_chunk += str(sent)
            
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
                
            return chunks
        except Exception as e:
            logger.error(f"Error chunking document: {e}")
            # Fallback to simple chunking
            chunk_size = self.config.chunk_size
            chunks = []
            for i in range(0, len(text), chunk_size):
                chunk = text[i:i + chunk_size]
                if chunk.strip():
                    chunks.append(chunk)
            return chunks
    
    async def _generate_summary_instruction(self, chunk: str, compression_prompt: str = "Summarize the following text") -> Dict[str, str]:
        """
        Generate summary instruction from a text chunk.
        
        Args:
            chunk: Text chunk to summarize
            compression_prompt: Prompt to use for compression task
            
        Returns:
            Instruction-response pair for summary
        """
        # In a real implementation, this would use the LLM to generate a summary
        # For now, we'll use a placeholder
        return {
            "instruction": compression_prompt,
            "input": chunk,
            "output": f"Summary of the provided text: {chunk[:100]}..."  # Placeholder
        }
    
    async def _generate_expand_instruction(self, chunk: str, decompression_prompt: str = "Expand on the following summary") -> Dict[str, str]:
        """
        Generate expansion instruction from a text chunk.
        
        Args:
            chunk: Text chunk to expand
            decompression_prompt: Prompt to use for decompression task
            
        Returns:
            Instruction-response pair for expansion
        """
        # In a real implementation, this would use the LLM to generate an expansion
        # For now, we'll use a placeholder
        return {
            "instruction": decompression_prompt,
            "input": chunk,
            "output": f"Expanded version of: {chunk}. This is an expanded explanation..."  # Placeholder
        }