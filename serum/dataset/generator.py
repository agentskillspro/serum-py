"""
Behavioral evaluation suite generation from domain documents.

This module implements the Ideation stage of the behavioral evaluation pipeline,
transforming domain documents into structured evaluation scenarios. It generates
diverse instruction types to comprehensively assess model behavioral alignment:
- Compression: Summarization and information condensation
- Decompression: Expansion and elaboration
- Question-Answer: Domain-specific Q&A pairs
- Concept Explanation: Domain terminology and concept definitions

Key concepts:
- Evaluation Suite: Collection of instruction-response pairs for behavioral testing
- Domain Keywords: Extracted terms for domain-aware evaluation generation
- Chunking: Document segmentation for granular behavioral scenarios
"""
import asyncio
import logging
import uuid
import json
from typing import List, Dict, Any
from datetime import datetime
import spacy
import litellm
from ..config.settings import DatasetConfig
from ..utils.helpers import batch_process, identify_domain_keywords
from ..workspace.manager import WorkspaceManager
from ..models.workspace import RunLog

# Set up logging
logger = logging.getLogger(__name__)


class DatasetException(Exception):
    """Custom exception for behavioral evaluation suite generation errors."""
    pass


class DatasetGenerator:
    """
    Generator for creating behavioral evaluation suites from domain documents.

    This class implements the Ideation stage of the behavioral evaluation pipeline,
    processing domain documents to generate diverse evaluation scenarios. It creates
    multiple instruction types to comprehensively assess model behavioral alignment:

    - Compression: Tests summarization and information condensation
    - Decompression: Tests expansion, elaboration, and detail generation
    - Question-Answer: Tests domain-specific knowledge and reasoning
    - Concept Explanation: Tests understanding of domain terminology

    Uses SpaCy for intelligent document chunking and LLMs for scenario generation.
    """

    def __init__(self, config: DatasetConfig, workspace_path: str):
        """
        Initialize the behavioral evaluation suite generator.

        Args:
            config: Configuration for evaluation suite generation (model, chunking, etc.)
            workspace_path: Path to the evaluation workspace
        """
        self.config = config
        self.workspace = WorkspaceManager(workspace_path)

        # Load SpaCy model
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("SpaCy model 'en_core_web_sm' not found. Using fallback chunking.")
            self.nlp = None

    async def create_dataset(
        self,
        document_path: str,
        dataset_name: str,
        compression_prompt: str = "Summarize the following text",
        decompression_prompt: str = "Expand on the following summary",
        include_domain_specific: bool = True,
        domain_type: str = "general"
    ) -> str:
        """
        Create behavioral evaluation suite from a domain document.

        Processes the document through chunking and generates diverse evaluation
        scenarios for comprehensive behavioral assessment. The generated suite
        includes compression, decompression, Q&A, and concept explanation tasks.

        Args:
            document_path: Path to the source domain document
            dataset_name: Name for the behavioral evaluation suite
            compression_prompt: Prompt template for compression evaluation tasks
            decompression_prompt: Prompt template for expansion evaluation tasks
            include_domain_specific: Whether to include Q&A and concept tasks
            domain_type: Domain category (general, technical, legal, medical)

        Returns:
            Name of the created behavioral evaluation suite
        """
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
                "decompression_prompt": decompression_prompt,
                "domain_type": domain_type
            }
        )
        self.workspace.log_run(run_log)

        try:
            if not document_path:
                raise DatasetException("Document path cannot be empty")
            if not dataset_name:
                raise DatasetException("Dataset name cannot be empty")

            # Store raw document
            stored_doc_name = self.workspace.store_document(document_path)

            # Load document content
            document_content = await self._load_document(document_path)
            if not document_content.strip():
                raise DatasetException("Document is empty")

            # Chunk document
            chunks = await self._chunk_document(document_content)
            if not chunks:
                raise DatasetException("No chunks generated from document")

            logger.info(f"Generated {len(chunks)} chunks from document")

            # Generate instruction pairs for each chunk
            all_instructions = []

            # Compression instructions
            compression_tasks = [
                self._generate_summary_instruction(chunk, compression_prompt)
                for chunk in chunks
            ]
            compression_results = await asyncio.gather(*compression_tasks, return_exceptions=True)
            for result in compression_results:
                if isinstance(result, dict):
                    all_instructions.append(result)

            # Decompression instructions
            decompression_tasks = [
                self._generate_expand_instruction(chunk, decompression_prompt)
                for chunk in chunks
            ]
            decompression_results = await asyncio.gather(*decompression_tasks, return_exceptions=True)
            for result in decompression_results:
                if isinstance(result, dict):
                    all_instructions.append(result)

            # Domain-specific instructions
            if include_domain_specific:
                sample_chunks = chunks[:min(len(chunks), 5)]
                domain_tasks = [
                    self._generate_domain_specific_instructions(chunk, domain_type)
                    for chunk in sample_chunks
                ]
                domain_results = await asyncio.gather(*domain_tasks, return_exceptions=True)
                for result in domain_results:
                    if isinstance(result, list):
                        all_instructions.extend(result)

            logger.info(f"Generated {len(all_instructions)} total instructions")

            # Generate embeddings for all outputs
            output_texts = [inst.get("output", "") for inst in all_instructions]
            embeddings = await batch_process(
                output_texts,
                self._generate_embedding,
                batch_size=4
            )

            # Add embeddings to instructions
            for inst, emb in zip(all_instructions, embeddings):
                inst["embedding"] = emb

            # Create dataset manifest
            dataset_manifest = self.workspace.create_dataset_manifest(
                name=dataset_name,
                generated_by=self.config.model,
                source_documents=[stored_doc_name],
                generation_params={
                    "chunk_size": self.config.chunk_size,
                    "overlap": self.config.overlap,
                    "domain_type": domain_type
                }
            )
            dataset_manifest.instruction_count = len(all_instructions)
            dataset_manifest.compression_prompt = compression_prompt
            dataset_manifest.decompression_prompt = decompression_prompt

            # Save dataset
            dataset_dir = self.workspace.datasets_path / dataset_name

            # Save manifest
            manifest_path = dataset_dir / "manifest.json"
            data = dataset_manifest.model_dump()
            data['created_at'] = data['created_at'].isoformat()
            with open(manifest_path, 'w') as f:
                json.dump(data, f, indent=2)

            # Save instructions
            instructions_path = dataset_dir / "instructions.json"
            with open(instructions_path, 'w') as f:
                json.dump({"instructions": all_instructions}, f, indent=2)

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
            run_log.completed_at = datetime.now()
            run_log.status = "failed"
            run_log.error_message = str(e)
            self.workspace.log_run(run_log)
            raise DatasetException(f"Error creating dataset: {e}")

    async def _load_document(self, document_path: str) -> str:
        """Load document content from file."""
        try:
            with open(document_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            raise DatasetException(f"Error loading document: {e}")

    async def _chunk_document(self, text: str) -> List[str]:
        """Chunk document using SpaCy or fallback."""
        if not text.strip():
            return []

        if not self.nlp:
            # Fallback chunking
            chunks = []
            for i in range(0, len(text), self.config.chunk_size - self.config.overlap):
                chunk = text[i:i + self.config.chunk_size]
                if chunk.strip():
                    chunks.append(chunk)
            return chunks

        # SpaCy-based chunking
        doc = self.nlp(text)
        chunks = []
        current_chunk = ""

        for sent in doc.sents:
            if len(current_chunk) + len(str(sent)) > self.config.chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = current_chunk[-self.config.overlap:] + str(sent)
            else:
                current_chunk += str(sent)

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    async def _generate_summary_instruction(self, chunk: str, compression_prompt: str) -> Dict[str, str]:
        """Generate summary instruction from a text chunk."""
        try:
            keywords = identify_domain_keywords(chunk, top_k=5)
            keyword_context = f" Focus on: {', '.join(keywords)}." if keywords else ""

            response = await litellm.acompletion(
                model=self.config.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a domain expert. {compression_prompt} concisely while preserving critical information.{keyword_context}"
                    },
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,
                max_tokens=min(len(chunk.split()) // 2, 500),
                api_key=self.config.api_key,
                api_base=self.config.api_base
            )

            summary = response.choices[0].message.content or ""

            return {
                "instruction": compression_prompt,
                "input": chunk,
                "output": summary.strip(),
                "instruction_type": "compression",
                "domain_keywords": keywords
            }

        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return {
                "instruction": compression_prompt,
                "input": chunk,
                "output": f"[Error: {e}]",
                "instruction_type": "compression",
                "error": str(e)
            }

    async def _generate_expand_instruction(self, chunk: str, decompression_prompt: str) -> Dict[str, str]:
        """Generate expansion instruction from a text chunk."""
        try:
            # First create a summary
            summary_response = await litellm.acompletion(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": "Create a brief, dense summary with only key points."},
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,
                max_tokens=min(len(chunk.split()) // 4, 200),
                api_key=self.config.api_key,
                api_base=self.config.api_base
            )

            summary = summary_response.choices[0].message.content or chunk[:150]
            keywords = identify_domain_keywords(chunk, top_k=5)

            # Generate expansion
            expansion_response = await litellm.acompletion(
                model=self.config.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a domain expert. {decompression_prompt} into a detailed explanation."
                    },
                    {"role": "user", "content": summary}
                ],
                temperature=0.0,
                max_tokens=min(len(chunk.split()) * 2, 1000),
                api_key=self.config.api_key,
                api_base=self.config.api_base
            )

            expansion = expansion_response.choices[0].message.content or ""

            return {
                "instruction": decompression_prompt,
                "input": summary.strip(),
                "output": expansion.strip(),
                "instruction_type": "decompression",
                "domain_keywords": keywords
            }

        except Exception as e:
            logger.error(f"Error generating expansion: {e}")
            return {
                "instruction": decompression_prompt,
                "input": chunk[:150],
                "output": f"[Error: {e}]",
                "instruction_type": "decompression",
                "error": str(e)
            }

    async def _generate_domain_specific_instructions(self, chunk: str, domain_type: str) -> List[Dict[str, str]]:
        """Generate domain-specific instruction types."""
        instructions = []
        keywords = identify_domain_keywords(chunk, top_k=10)

        try:
            # Question-Answer instruction
            qa_response = await litellm.acompletion(
                model=self.config.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Create a specific question and answer from the text. Format: Q: [question] A: [answer]"
                    },
                    {"role": "user", "content": chunk}
                ],
                temperature=0.0,
                max_tokens=400,
                api_key=self.config.api_key,
                api_base=self.config.api_base
            )

            qa_content = qa_response.choices[0].message.content or ""
            if "Q:" in qa_content and "A:" in qa_content:
                try:
                    question = qa_content.split("A:")[0].replace("Q:", "").strip()
                    answer = qa_content.split("A:", 1)[1].strip()

                    instructions.append({
                        "instruction": "Answer the following question based on the context",
                        "input": f"Context: {chunk[:300]}...\n\nQuestion: {question}",
                        "output": answer,
                        "instruction_type": "question_answer",
                        "domain_keywords": keywords
                    })
                except (IndexError, ValueError) as e:
                    # Skip malformed Q&A responses - LLM output doesn't match expected format
                    logger.debug(f"Skipping malformed Q&A response: {e}")

            # Concept Explanation
            if keywords:
                concept = keywords[0]
                concept_response = await litellm.acompletion(
                    model=self.config.model,
                    messages=[
                        {
                            "role": "system",
                            "content": f"Explain the concept of '{concept}' as it appears in this text."
                        },
                        {"role": "user", "content": chunk}
                    ],
                    temperature=0.0,
                    max_tokens=300,
                    api_key=self.config.api_key,
                    api_base=self.config.api_base
                )

                explanation = concept_response.choices[0].message.content or ""
                if explanation.strip():
                    instructions.append({
                        "instruction": f"Explain the concept of '{concept}'",
                        "input": chunk,
                        "output": explanation.strip(),
                        "instruction_type": "concept_explanation",
                        "domain_keywords": keywords
                    })

            # Extraction instruction (for structured domains)
            if domain_type in ["legal", "medical", "technical"]:
                extract_response = await litellm.acompletion(
                    model=self.config.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "Extract key entities and their relationships as JSON."
                        },
                        {"role": "user", "content": chunk}
                    ],
                    temperature=0.0,
                    max_tokens=400,
                    api_key=self.config.api_key,
                    api_base=self.config.api_base
                )

                extraction = extract_response.choices[0].message.content or ""
                if extraction.strip():
                    instructions.append({
                        "instruction": "Extract key entities and relationships as JSON",
                        "input": chunk,
                        "output": extraction.strip(),
                        "instruction_type": "extraction",
                        "domain_keywords": keywords
                    })

        except Exception as e:
            logger.error(f"Error generating domain-specific instructions: {e}")

        return instructions

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using litellm, with retries for transient failures."""
        if not text.strip():
            return [0.0] * 1536

        last_err = None
        for attempt in range(5):
            try:
                response = await litellm.aembedding(
                    model=self.config.embedding_model,
                    input=text[:8000],
                    api_key=self.config.api_key
                )
                return response.data[0]["embedding"]
            except Exception as e:
                last_err = e
                await asyncio.sleep(0.5 * (attempt + 1))
        logger.error(f"Error generating embedding after retries: {last_err}")
        return [0.0] * 1536
