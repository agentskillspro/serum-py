"""
Dataset generation module for creating instruction datasets from documents.
"""
import asyncio
import logging
import uuid
import json
from typing import List, Dict, Any
from datetime import datetime
import spacy
import openai
from ..config.settings import DatasetConfig
from ..utils.helpers import batch_process, identify_domain_keywords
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

        # Initialize OpenAI client for instruction generation
        try:
            self.client = openai.AsyncOpenAI(
                api_key=config.api_key
            )
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise DatasetException(f"Failed to initialize OpenAI client: {e}")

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
                           decompression_prompt: str = "Expand on the following summary",
                           include_domain_specific: bool = True,
                           domain_type: str = "general") -> str:
        """
        Create instruction dataset from a document and save to workspace.

        Args:
            document_path: Path to the source document
            dataset_name: Name for the new dataset
            compression_prompt: Prompt to use for compression tasks
            decompression_prompt: Prompt to use for decompression tasks
            include_domain_specific: Whether to include additional domain-specific instructions
            domain_type: Type of domain for specialized instructions (general, technical, legal, etc.)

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

            # Generate domain-specific instructions if requested
            domain_tasks = []
            if include_domain_specific:
                # Limit domain-specific instructions to a subset of chunks to avoid API quota issues
                sample_chunks = chunks[:min(len(chunks), 3)]  # Use first 3 chunks
                for chunk in sample_chunks:
                    domain_tasks.append(self._generate_domain_specific_instructions(chunk, domain_type))

            # Execute all tasks concurrently
            summary_instructions = await asyncio.gather(*summary_tasks)
            expand_instructions = await asyncio.gather(*expand_tasks)

            domain_instructions_nested = []
            if domain_tasks:
                domain_instructions_nested = await asyncio.gather(*domain_tasks)

            # Flatten domain-specific instructions
            domain_instructions = []
            for instruction_list in domain_instructions_nested:
                domain_instructions.extend(instruction_list)

            # Combine all instructions
            all_instructions = summary_instructions + expand_instructions + domain_instructions

            logger.info(f"Generated {len(summary_instructions)} compression instructions, "
                       f"{len(expand_instructions)} decompression instructions, "
                       f"and {len(domain_instructions)} domain-specific instructions")
            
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
        Generate summary instruction from a text chunk using LLM.

        Args:
            chunk: Text chunk to summarize
            compression_prompt: Prompt to use for compression task

        Returns:
            Instruction-response pair for summary
        """
        try:
            # Extract domain keywords to inform the instruction
            keywords = identify_domain_keywords(chunk, top_k=5)
            keyword_context = f" Focus on these key concepts: {', '.join(keywords)}." if keywords else ""

            # Generate the summary using the LLM with temperature 0 for consistency
            system_prompt = (
                f"You are a domain expert. {compression_prompt} concisely while preserving "
                f"all critical information and technical accuracy.{keyword_context} "
                f"Respond only with the summary, no additional commentary."
            )

            response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,  # Deterministic generation
                max_tokens=min(len(chunk.split()) // 2, 500)  # Roughly half the input length
            )

            summary = response.choices[0].message.content or ""

            if not summary.strip():
                raise DatasetException("Empty summary generated")

            return {
                "instruction": compression_prompt,
                "input": chunk,
                "output": summary.strip(),
                "instruction_type": "compression",
                "domain_keywords": keywords
            }

        except openai.APIError as e:
            logger.error(f"OpenAI API error in summary generation: {e}")
            # Fallback to a simple truncation
            return {
                "instruction": compression_prompt,
                "input": chunk,
                "output": f"[API Error] Truncated content: {chunk[:200]}...",
                "instruction_type": "compression",
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"Error generating summary instruction: {e}")
            raise DatasetException(f"Failed to generate summary: {e}")

    async def _generate_expand_instruction(self, chunk: str, decompression_prompt: str = "Expand on the following summary") -> Dict[str, str]:
        """
        Generate expansion instruction from a text chunk using LLM.

        Args:
            chunk: Text chunk to create expansion from
            decompression_prompt: Prompt to use for decompression task

        Returns:
            Instruction-response pair for expansion
        """
        try:
            # First, create a summary of the chunk to use as input for expansion
            summary_response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": "Create a brief, dense summary of the following text. Include only key points."},
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,
                max_tokens=min(len(chunk.split()) // 4, 200)  # Quarter of original length
            )

            summary = summary_response.choices[0].message.content or ""

            if not summary.strip():
                # Fallback: create a simple summary
                summary = f"Key points from: {chunk[:150]}..."

            # Extract domain keywords from the original chunk
            keywords = identify_domain_keywords(chunk, top_k=5)
            keyword_context = f" Make sure to elaborate on: {', '.join(keywords)}." if keywords else ""

            # Generate the expansion using the summary as input
            system_prompt = (
                f"You are a domain expert. {decompression_prompt} into a detailed, "
                f"comprehensive explanation that covers all relevant aspects.{keyword_context} "
                f"Provide thorough coverage of the topic while maintaining accuracy."
            )

            expansion_response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": summary}
                ],
                temperature=0.0,  # Deterministic generation
                max_tokens=min(len(chunk.split()) * 2, 1000)  # Up to double the original length
            )

            expansion = expansion_response.choices[0].message.content or ""

            if not expansion.strip():
                raise DatasetException("Empty expansion generated")

            return {
                "instruction": decompression_prompt,
                "input": summary.strip(),  # Use the summary as input
                "output": expansion.strip(),
                "instruction_type": "decompression",
                "domain_keywords": keywords,
                "original_chunk": chunk  # Keep reference to original for validation
            }

        except openai.APIError as e:
            logger.error(f"OpenAI API error in expansion generation: {e}")
            # Fallback to simple expansion
            return {
                "instruction": decompression_prompt,
                "input": f"Brief summary: {chunk[:100]}...",
                "output": f"[API Error] Expanded content based on: {chunk}",
                "instruction_type": "decompression",
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"Error generating expansion instruction: {e}")
            raise DatasetException(f"Failed to generate expansion: {e}")

    async def _generate_domain_specific_instructions(self, chunk: str, domain_type: str = "general") -> List[Dict[str, str]]:
        """
        Generate domain-specific instruction types beyond compression/decompression.

        Args:
            chunk: Text chunk to create instructions from
            domain_type: Type of domain (technical, legal, medical, etc.)

        Returns:
            List of domain-specific instruction-response pairs
        """
        instructions = []

        try:
            # Extract domain keywords
            keywords = identify_domain_keywords(chunk, top_k=10)

            # Question-Answer instruction
            qa_response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"Based on the following text, create a specific, answerable question that tests understanding of the key concepts. Then provide a complete, accurate answer. Format: Q: [question] A: [answer]"
                    },
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,
                max_tokens=400
            )

            qa_content = qa_response.choices[0].message.content or ""
            if "Q:" in qa_content and "A:" in qa_content:
                try:
                    question_part = qa_content.split("A:")[0].replace("Q:", "").strip()
                    answer_part = qa_content.split("A:", 1)[1].strip()

                    instructions.append({
                        "instruction": "Answer the following question based on the provided context",
                        "input": f"Context: {chunk[:300]}...\n\nQuestion: {question_part}",
                        "output": answer_part,
                        "instruction_type": "question_answer",
                        "domain_keywords": keywords
                    })
                except:
                    logger.warning("Failed to parse Q&A format")

            # Concept Explanation instruction
            if keywords:
                main_concept = keywords[0] if keywords else "main concept"
                concept_response = await self.client.chat.completions.create(
                    model=self.config.model,
                    messages=[
                        {
                            "role": "system",
                            "content": f"Explain the concept of '{main_concept}' as it appears in the following text. Provide a clear, comprehensive explanation."
                        },
                        {"role": "user", "content": chunk}
                    ],
                    temperature=0.0,
                    max_tokens=300
                )

                concept_explanation = concept_response.choices[0].message.content or ""
                if concept_explanation.strip():
                    instructions.append({
                        "instruction": f"Explain the concept of '{main_concept}' in the given context",
                        "input": chunk,
                        "output": concept_explanation.strip(),
                        "instruction_type": "concept_explanation",
                        "domain_keywords": keywords,
                        "target_concept": main_concept
                    })

        except Exception as e:
            logger.error(f"Error generating domain-specific instructions: {e}")

        return instructions