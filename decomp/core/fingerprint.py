"""
Core fingerprinting service implementation.
"""
import asyncio
import logging
import uuid
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import openai
from ..config.settings import Config
from ..utils.helpers import batch_process
from ..utils.reporting import ReportGenerator
from ..workspace.manager import WorkspaceManager
from ..models.workspace import RunLog


# Set up logging
logger = logging.getLogger(__name__)


class FingerprintException(Exception):
    """Custom exception for fingerprinting service errors."""
    pass


class Fingerprinter:
    """Main fingerprinting service with strict and fuzzy modes."""
    
    def __init__(self, config: Config, workspace_path: str):
        """
        Initialize the fingerprinter with configuration.
        
        Args:
            config: Configuration object with provider details
            workspace_path: Path to the model workspace
        """
        self.config = config
        self.workspace = WorkspaceManager(workspace_path)
        self.report_generator = ReportGenerator()
        try:
            # Initialize OpenAI client
            self.client = openai.AsyncOpenAI(
                api_key=config.provider_api_key, 
                base_url=config.provider_url
            )
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise FingerprintException(f"Failed to initialize OpenAI client: {e}")
    
    async def strict_mode(self, dataset_name: str) -> Dict[str, Any]:
        """
        Run strict mode fingerprinting with direct matching.
        Uses temperature 0 for deterministic results.
        
        Args:
            dataset_name: Name of the dataset to use
            
        Returns:
            Dictionary with matching results and drift report
            
        Raises:
            FingerprintException: If processing fails
        """
        # Create run log
        run_id = str(uuid.uuid4())
        run_log = RunLog(
            run_id=run_id,
            run_type="fingerprinting",
            started_at=datetime.now(),
            status="running",
            model_used=self.config.provider_model,
            dataset_used=dataset_name,
            parameters={"mode": "strict", "temperature": 0.0}
        )
        self.workspace.log_run(run_log)
        
        try:
            # Validate dataset
            dataset_manifest = self.workspace.load_dataset_manifest(dataset_name)
            if not dataset_manifest:
                raise FingerprintException(f"Dataset '{dataset_name}' not found")
            
            # Load dataset from workspace
            dataset = await self._load_dataset(dataset_name)
            
            if not dataset:
                raise FingerprintException("Dataset is empty or could not be loaded")
            
            # Process instructions with LLM (temperature 0 for deterministic results)
            responses = await batch_process(
                dataset, 
                lambda x: self._process_instruction(x, temperature=0.0), 
                batch_size=5
            )
            
            # Check for direct matches
            matches = await self._check_direct_matches(dataset, responses)
            
            # Generate detailed report
            drift_report = await self.report_generator.generate_strict_report(matches)
            
            # Update run log
            run_log.completed_at = datetime.now()
            run_log.status = "completed"
            run_log.results = {
                "mode": "strict",
                "match_count": len(matches),
                "accuracy": drift_report["summary"]["accuracy"]
            }
            self.workspace.log_run(run_log)
            
            return {
                "mode": "strict",
                "matches": matches,
                "drift_report": drift_report
            }
        except Exception as e:
            logger.error(f"Error in strict mode processing: {e}")
            # Update run log with error
            run_log.completed_at = datetime.now()
            run_log.status = "failed"
            run_log.error_message = str(e)
            self.workspace.log_run(run_log)
            raise FingerprintException(f"Error in strict mode processing: {e}")
    
    async def fuzzy_mode(self, dataset_name: str) -> Dict[str, Any]:
        """
        Run fuzzy mode fingerprinting with semantic matching.
        Uses temperature 0 for deterministic results.
        
        Args:
            dataset_name: Name of the dataset to use
            
        Returns:
            Dictionary with semantic matching results and drift report
            
        Raises:
            FingerprintException: If processing fails
        """
        # Create run log
        run_id = str(uuid.uuid4())
        run_log = RunLog(
            run_id=run_id,
            run_type="fingerprinting",
            started_at=datetime.now(),
            status="running",
            model_used=self.config.provider_model,
            dataset_used=dataset_name,
            parameters={"mode": "fuzzy", "temperature": 0.0}
        )
        self.workspace.log_run(run_log)
        
        try:
            # Validate dataset
            dataset_manifest = self.workspace.load_dataset_manifest(dataset_name)
            if not dataset_manifest:
                raise FingerprintException(f"Dataset '{dataset_name}' not found")
            
            # Load dataset from workspace
            dataset = await self._load_dataset(dataset_name)
            
            if not dataset:
                raise FingerprintException("Dataset is empty or could not be loaded")
            
            # Process instructions with LLM (temperature 0 for deterministic results)
            responses = await batch_process(
                dataset, 
                lambda x: self._process_instruction(x, temperature=0.0), 
                batch_size=5
            )
            
            # Generate embeddings for responses
            embeddings = await batch_process(
                responses, 
                self._generate_embedding, 
                batch_size=10
            )
            
            # Use LLM as a judge for comparison (temperature 0 for deterministic results)
            judge_results = await batch_process(
                list(zip(dataset, responses)), 
                lambda x: self._llm_judge(x, temperature=0.0), 
                batch_size=5
            )
            
            # Generate detailed report
            drift_report = await self.report_generator.generate_fuzzy_report(judge_results, embeddings)
            
            # Update run log
            run_log.completed_at = datetime.now()
            run_log.status = "completed"
            run_log.results = {
                "mode": "fuzzy",
                "evaluation_count": len(judge_results),
                "consistency": drift_report["summary"]["consistency"]
            }
            self.workspace.log_run(run_log)
            
            return {
                "mode": "fuzzy",
                "semantic_matches": list(zip(dataset, responses)),
                "embeddings": embeddings,
                "judge_results": judge_results,
                "drift_report": drift_report
            }
        except Exception as e:
            logger.error(f"Error in fuzzy mode processing: {e}")
            # Update run log with error
            run_log.completed_at = datetime.now()
            run_log.status = "failed"
            run_log.error_message = str(e)
            self.workspace.log_run(run_log)
            raise FingerprintException(f"Error in fuzzy mode processing: {e}")
    
    async def _load_dataset(self, dataset_name: str) -> List[Dict[str, str]]:
        """
        Load dataset from workspace.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            List of instruction dictionaries
        """
        try:
            # Load instructions from dataset file
            dataset_dir = self.workspace.datasets_path / dataset_name
            instructions_path = dataset_dir / "instructions.json"
            
            if not instructions_path.exists():
                raise FingerprintException(f"Dataset file not found: {instructions_path}")
            
            with open(instructions_path, 'r') as f:
                data = json.load(f)
                return data.get("instructions", [])
        except Exception as e:
            logger.error(f"Error loading dataset {dataset_name}: {e}")
            raise FingerprintException(f"Error loading dataset: {e}")
    
    async def _process_instruction(self, instruction: Dict[str, str], temperature: float = 0.0) -> str:
        """
        Process a single instruction with specified temperature.
        
        Args:
            instruction: Instruction dictionary
            temperature: Temperature for generation (0.0 for deterministic)
            
        Returns:
            LLM response
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.config.provider_model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": f"{instruction['instruction']}: {instruction['input']}"}
                ],
                temperature=temperature
            )
            return response.choices[0].message.content or ""
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            return f"API Error: {e}"
        except Exception as e:
            logger.error(f"Error processing instruction: {e}")
            return f"Error processing instruction: {e}"
    
    async def _check_direct_matches(self, dataset: List[Dict], responses: List[str]) -> List[Dict]:
        """
        Check for direct matches between expected and actual outputs.
        
        Args:
            dataset: Original dataset
            responses: LLM responses
            
        Returns:
            List of match results
        """
        matches = []
        for i, (data, response) in enumerate(zip(dataset, responses)):
            match = {
                "instruction": data["instruction"],
                "expected": data.get("output", ""),
                "actual": response,
                "is_match": data.get("output", "") == response
            }
            matches.append(match)
        return matches
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        try:
            if not text.strip():
                return [0.0] * 1536  # Return zero vector for empty text
            
            response = await self.client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
        except openai.APIError as e:
            logger.error(f"OpenAI API error in embedding: {e}")
            return [0.0] * 1536  # Return zero vector on error
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return [0.0] * 1536  # Return zero vector on error
    
    async def _llm_judge(self, instruction_response_pair: tuple, temperature: float = 0.0) -> Dict[str, Any]:
        """
        Use LLM as a judge to compare instruction and response.
        Uses specified temperature for deterministic results.
        
        Args:
            instruction_response_pair: Tuple of (instruction, response)
            temperature: Temperature for generation (0.0 for deterministic)
            
        Returns:
            Judge evaluation
        """
        instruction, response = instruction_response_pair
        try:
            judge_prompt = f"""
            Instruction: {instruction['instruction']}
            Input: {instruction['input']}
            Expected Output: {instruction.get('output', 'N/A')}
            Actual Output: {response}
            
            Please evaluate how well the actual output matches the expected output 
            for the given instruction and input. Rate on a scale of 1-10, where 10 
            is a perfect match and 1 is completely unrelated. Provide a brief explanation.
            """
            
            judge_response = await self.client.chat.completions.create(
                model=self.config.judge_model or self.config.provider_model,
                messages=[
                    {"role": "system", "content": "You are an expert evaluator of AI outputs."},
                    {"role": "user", "content": judge_prompt}
                ],
                temperature=temperature
            )
            
            return {
                "score": "N/A",  # Would extract from response in real implementation
                "explanation": judge_response.choices[0].message.content or "No explanation provided"
            }
        except openai.APIError as e:
            logger.error(f"OpenAI API error in LLM judge: {e}")
            return {
                "score": "N/A",
                "explanation": f"API Error in judgment: {e}"
            }
        except Exception as e:
            logger.error(f"Error in LLM judgment: {e}")
            return {
                "score": "N/A",
                "explanation": f"Error in judgment: {e}"
            }