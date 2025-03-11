"""
Module: librarian_agent.py

Overview:
This module implements the LibrarianAgent class, which extends autogen.AssistantAgent to provide 
advanced research, knowledge retrieval, and analysis capabilities for the AI Business Analyzer platform.
It serves as the primary agent responsible for gathering, analyzing, and synthesizing information 
from multiple sources including vector databases, OpenAI assistants, and structured data.

Key functionalities include:
- Breaking down complex project briefs into focused research questions
- Interfacing with vector databases (Weaviate, Airweave) for semantic search capabilities
- Managing and querying OpenAI assistants for specialized knowledge processing
- Handling citation tracking and evidence-based response generation
- Parallelizing research queries for efficient information retrieval
- Monitoring and logging the research process with detailed metrics
- Processing and formatting responses with proper citation and evidence formatting

The LibrarianAgent acts as a knowledge orchestrator within the multi-agent system, retrieving contextually
relevant information that other specialized agents can use for business analysis, strategic planning,
risk assessment, and more. It implements a sophisticated question decomposition approach that breaks
complex inquiries into manageable sub-questions for more accurate and comprehensive responses.

Integration points:
- Leverages vector database connectors for semantic search capabilities
- Interfaces with OpenAI's API for advanced language model interactions
- Coordinates with other agents in the business analysis workflow
- Provides structured, evidence-based responses with proper citations

This agent is central to the system's ability to conduct comprehensive research and provide
evidence-backed business analysis and recommendations.
"""

from core import *
import logging
logger = logging.getLogger(__name__)
import traceback
import random
import string
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from openai import OpenAI
from services.utils.markdown_converter import *
from services.vector_db import get_connector, parse_vector_store_ids
import asyncio
from concurrent.futures import ThreadPoolExecutor
import os

logger = logging.getLogger(__name__)

class LibrarianAgent(autogen.AssistantAgent):
    """
    LibrarianAgent provides advanced research and analysis capabilities using OpenAI's API and vector databases.

    Attributes:
        name (str): Identifier for the agent.
        llm_config (Dict): Configuration for the language model.
        system_message (str): Base system message for the agent.
        openai_assistant (Optional[Any]): Instance of OpenAI assistant.
        assistant_id (str): Identifier for the OpenAI assistant.
        vector_store_ids (List[str]): Identifiers for vector stores.
        config (Config): Application configuration object.

    Methods:
        enable_file_search(): Enables file search capabilities.
        break_down_brief_to_questions(project_brief): Decomposes a complex brief into focused questions.
        process_message(message): Processes an incoming message to provide a researched response.
        search(query, vector_store_type, collection, limit, filter_dict): Searches vector databases.
        query(question, context, vector_store_type, collection): Queries the agent with a specific question.
        get_available_vector_stores(): Returns information about available vector stores.
    """
    
    def __init__(self, name: str, llm_config: Dict = None, system_message: str = None,
                 openai_assistant: Any = None, assistant_id: str = None,
                 vector_store_ids: List[str] = None, config: Any = None):
        """
        Initializes the LibrarianAgent with necessary configurations and connections.
        """
        super().__init__(name=name, llm_config=llm_config, system_message=system_message)
        
        self.openai_assistant = openai_assistant
        self.assistant_id = assistant_id
        self.vector_store_ids = vector_store_ids or []
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._executor = ThreadPoolExecutor(max_workers=5)
        
        # Initialize OpenAI client if assistant_id is provided
        if self.assistant_id:
            self.client = OpenAI()
            
        # Set up vector store connections
        self.vector_db_connectors = {}
        
        # Handle vector store connections differently
        if vector_store_ids:
            try:
                # Get DB configuration
                vector_db_config = getattr(config, 'VECTOR_DB_CONFIG', {}) if config else {}
                
                # Log available configuration
                self.logger.info(f"Vector DB config: {vector_db_config.keys() if vector_db_config else 'None'}")
                
                # Connect to defined databases, not vector store IDs
                if vector_db_config:
                    for db_type, db_config in vector_db_config.items():
                        try:
                            self.logger.info(f"Connecting to vector database: {db_type}")
                            connector = get_connector(db_type, db_config)
                            self.vector_db_connectors[db_type] = connector
                            self.logger.info(f"Successfully connected to {db_type}")
                        except Exception as e:
                            self.logger.error(f"Error connecting to vector store {db_type}: {str(e)}")
                else:
                    self.logger.warning("No vector database configuration found. Vector search capabilities will be limited.")
                    
            except Exception as e:
                self.logger.error(f"Error initializing vector database connections: {str(e)}")
                

    def _initialize_vector_db_connectors(self):
        """Initialize vector database connectors from configuration."""
        if not hasattr(self.config, 'VECTOR_DB_CONFIG'):
            self.logger.info("No vector database configuration found, using provided vector_store_ids directly")
            return
            
        vector_db_config = getattr(self.config, 'VECTOR_DB_CONFIG', {})
        if not vector_db_config:
            self.logger.info("Empty vector database configuration, using provided vector_store_ids directly")
            return
            
        self.logger.info(f"Initializing vector database connectors from config: {list(vector_db_config.keys())}")
        
        # Initialize connectors for each configured database
        for db_type, db_config in vector_db_config.items():
            try:
                self.logger.info(f"Initializing {db_type} connector")
                connector = get_connector(db_type, db_config)
                self.vector_db_connectors[db_type] = connector
                
                # Connect and verify
                if connector.connect():
                    self.logger.info(f"Successfully connected to {db_type}")
                    collections = connector.list_collections()
                    self.logger.info(f"Available collections in {db_type}: {collections}")
                    
                    # Register collections with OpenAI if needed
                    if db_config.get('auto_register', False):
                        self._register_collections_with_openai(connector, collections)
                else:
                    self.logger.warning(f"Failed to connect to {db_type}")
                    
            except Exception as e:
                self.logger.error(f"Error initializing {db_type} connector: {str(e)}")
                
    def _register_collections_with_openai(self, connector, collections):
        """Register collections with OpenAI and add their IDs to vector_store_ids."""
        for collection in collections:
            try:
                vector_store_id = connector.get_vector_store_id(collection)
                if vector_store_id and vector_store_id not in self.vector_store_ids:
                    self.vector_store_ids.append(vector_store_id)
                    self.logger.info(f"Added vector store ID for collection {collection}: {vector_store_id}")
            except Exception as e:
                self.logger.error(f"Error registering collection {collection}: {str(e)}")

    def enable_file_search(self) -> None:
        """
        Enables the file search tool and attaches vector stores to the assistant.

        Raises:
            Exception: If enabling file search fails.
        """
        try:
            # Ensure we have the latest vector store IDs
            self._refresh_vector_store_ids()
            
            # Update the assistant with the vector store IDs
            self.client.beta.assistants.update(
                assistant_id=self.assistant_id,
                tools=[{"type": "file_search"}],
                tool_resources={"file_search": {"vector_store_ids": self.vector_store_ids}}
            )
            self.logger.info(f"File Search tool enabled successfully with {len(self.vector_store_ids)} vector stores")
            self.logger.info(f"Vector store IDs: {self.vector_store_ids}")
        except Exception as e:
            self.logger.error(f"Failed to enable file_search tool: {str(e)}")
            raise
            
    def _refresh_vector_store_ids(self):
        """Refresh vector store IDs from all connected vector databases."""
        if not self.vector_db_connectors:
            self.logger.info("No vector database connectors initialized, using existing vector_store_ids")
            return
            
        for db_type, connector in self.vector_db_connectors.items():
            try:
                if not connector.is_connected and not connector.connect():
                    self.logger.warning(f"Failed to connect to {db_type}")
                    continue
                    
                collections = connector.list_collections()
                self.logger.info(f"Refreshing vector store IDs from {db_type}, collections: {collections}")
                
                for collection in collections:
                    try:
                        vector_store_id = connector.get_vector_store_id(collection)
                        if vector_store_id and vector_store_id not in self.vector_store_ids:
                            self.vector_store_ids.append(vector_store_id)
                            self.logger.info(f"Added vector store ID for collection {collection}: {vector_store_id}")
                    except Exception as e:
                        self.logger.error(f"Error getting vector store ID for collection {collection}: {str(e)}")
                        
            except Exception as e:
                self.logger.error(f"Error refreshing vector store IDs from {db_type}: {str(e)}")

    def break_down_brief_to_questions(self, project_brief: str) -> List[str]:
        """
        Breaks down a project brief into targeted research questions.

        Args:
            project_brief (str): The project brief to analyze.

        Returns:
            List[str]: Generated research questions.

        Raises:
            ValueError: If the project brief is empty.
        """
        request_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.logger.info(f"\n=== Starting Question Generation [{request_id}] ===")
        self.log_message(f"Processing brief: {project_brief[:100]}...")

        try:
            if not project_brief or not project_brief.strip():
                raise ValueError("Project brief cannot be empty")

            system_prompt = {
                "role": "system",
                "content": """You are an expert research librarian. Your task is to analyze the given project brief
                and generate 5 specific, focused questions that would help gather comprehensive information from a
                research database. The questions should:
                1. Cover different aspects of the business
                2. Be specific enough for targeted database searches
                3. Focus on factual and analytical aspects
                4. Avoid yes/no questions
                5. Be formulated to extract detailed responses and recommendations"""
            }
            
            user_prompt = {
                "role": "user",
                "content": f"""Generate 5 focused research questions based on this project brief:
                {project_brief}
                Format each question as a clear, direct inquiry suitable for database search."""
            }

            start_time = datetime.now()
            response = self.client.chat.completions.create(
                model=self.llm_config["config_list"][0]["model"],
                messages=[system_prompt, user_prompt],
                temperature=self.llm_config.get("temperature", 0.6),
                max_tokens=self.llm_config.get("max_tokens", 400)
            )
            
            duration = (datetime.now() - start_time).total_seconds()
            self.logger.info(f"OpenAI response received in {duration:.2f} seconds")

            questions = [
                q.strip() for q in response.choices[0].message.content.split('\n')
                if q.strip() and '?' in q
            ][:5]

            self._validate_and_log_questions(questions, request_id)
            return questions

        except Exception as e:
            self._log_question_generation_error(e, request_id, project_brief)
            return []

    def _validate_and_log_questions(self, questions: List[str], request_id: str) -> None:
        """Validate and log generated questions."""
        if not questions:
            self.logger.warning("No valid questions were generated")
            return

        if len(questions) < 5:
            self.logger.warning(f"Only generated {len(questions)} questions (expected 5)")

        for i, question in enumerate(questions, 1):
            self.logger.info(f"Q{i}: {question}")
            self.log_message(f"Generated Question: {question}")

        self.logger.info(f"\n=== Question Generation Complete [{request_id}] ===")

    def _log_question_generation_error(self, error: Exception, request_id: str, brief: str) -> None:
        """Log detailed error information for question generation failures."""
        error_msg = f"""
        === Question Generation Error [{request_id}] ===
        Error: {str(error)}
        Brief length: {len(brief)}
        Traceback: {traceback.format_exc()}
        ============================
        """
        self.logger.error(error_msg)
        self.log_message(error_msg)

    async def process_message_async(self, message: Dict) -> Dict:
        """
        Process a message asynchronously with improved error handling, timeouts, and progress tracking.
        
        Args:
            message (Dict): Message to process
            
        Returns:
            Dict: Response with processed content
        """
        start_time = time.time()
        request_id = os.urandom(8).hex()
        metrics = self._initialize_metrics(request_id, start_time)
        tasks = []

        try:
            content = message.get('content', '')
            if not content:
                return {"error": "No content provided", "status": "error"}

            # Break down brief into research questions with timeout
            async with asyncio.timeout(30):  # 30 second timeout for question generation
                questions = await asyncio.to_thread(
                    self.break_down_brief_to_questions,
                    content
                )
                self._validate_and_log_questions(questions, request_id)

            # Initialize progress tracking
            total_questions = len(questions)
            progress_increment = 100.0 / (total_questions if total_questions > 0 else 1)
            total_progress = 0

            # Create thread with timeout
            async with asyncio.timeout(60):  # 1 minute timeout for thread creation
                thread = await self._create_thread_async(content, questions)
                if not thread:
                    raise ValueError("Failed to create thread")

            # Process questions with proper task management and progress tracking
            try:
                async with asyncio.timeout(300):  # 5 minute timeout for all processing
                    for i, question in enumerate(questions):
                        task = asyncio.create_task(
                            self._process_single_question_async(
                                thread, question, i, metrics
                            ),
                            name=f"question_{i}_{question[:30]}"
                        )
                        tasks.append(task)

                    # Process questions concurrently with progress tracking
                    for task in asyncio.as_completed(tasks):
                        try:
                            await task
                            total_progress += progress_increment
                            self.event_system.emit(
                                EventType.PROGRESS,
                                f"Research progress: {min(total_progress, 100):.1f}%",
                                source="LibrarianAgent"
                            )
                        except Exception as e:
                            logger.error(f"Error in question task {task.get_name()}: {str(e)}")
                            metrics['errors'].append(str(e))

            except TimeoutError:
                logger.error("Timeout while processing questions")
                metrics['errors'].append("Processing timeout")
            finally:
                # Cancel any remaining tasks
                for task in tasks:
                    if not task.done():
                        task.cancel()

            # Format final response with timeout
            async with asyncio.timeout(30):  # 30 second timeout for response formatting
                response = await asyncio.to_thread(
                    self._format_final_response,
                    thread, questions, metrics
                )
                
            return response

        except TimeoutError as e:
            logger.error(f"Operation timeout in LibrarianAgent: {str(e)}")
            return self._handle_processing_error(e, request_id, start_time)
        except Exception as e:
            logger.error(f"Error in LibrarianAgent: {str(e)}")
            return self._handle_processing_error(e, request_id, start_time)
        finally:
            # Ensure all tasks are cleaned up
            for task in tasks:
                if not task.done():
                    task.cancel()

    async def _create_thread_async(self, content: str, questions: List[str]) -> Any:
        """Create a thread asynchronously with retries."""
        retries = 3
        backoff = 1

        for attempt in range(retries):
            try:
                return await asyncio.to_thread(
                    self._create_thread,
                    content,
                    questions
                )
            except Exception as e:
                if attempt == retries - 1:
                    raise
                logger.warning(f"Thread creation attempt {attempt + 1} failed: {str(e)}")
                await asyncio.sleep(backoff)
                backoff *= 2

    async def _process_single_question_async(
        self, thread: Any, question: str, 
        index: int, metrics: Dict
    ) -> None:
        """Process a single question asynchronously with retries and timeouts."""
        retries = 2
        backoff = 1

        for attempt in range(retries):
            try:
                async with asyncio.timeout(60):  # 1 minute timeout per question
                    start_time = time.time()
                    
                    # Create message
                    message = await asyncio.to_thread(
                        self._create_message,
                        thread.id,
                        question
                    )

                    # Create and monitor run
                    run = await asyncio.to_thread(
                        self._create_run,
                        thread.id,
                        self.assistant_id
                    )

                    # Monitor run completion with timeout
                    await self._monitor_run_completion_async(
                        run, thread.id, index, start_time
                    )

                    metrics['questions_processed'] += 1
                    return

            except TimeoutError:
                if attempt == retries - 1:
                    raise
                logger.warning(f"Question processing attempt {attempt + 1} timed out")
                await asyncio.sleep(backoff)
                backoff *= 2
            except Exception as e:
                if attempt == retries - 1:
                    raise
                logger.warning(f"Question processing attempt {attempt + 1} failed: {str(e)}")
                await asyncio.sleep(backoff)
                backoff *= 2

    async def _monitor_run_completion_async(
        self, run: Any, thread_id: str, 
        question_index: int, start_time: float
    ) -> None:
        """Monitor run completion asynchronously with timeout."""
        async with asyncio.timeout(120):  # 2 minute timeout for run completion
            while True:
                run = await asyncio.to_thread(
                    self._check_run_status,
                    run.id,
                    thread_id
                )
                
                if run.status == "completed":
                    duration = time.time() - start_time
                    logger.info(f"Question {question_index + 1} completed in {duration:.2f}s")
                    return
                elif run.status in ["failed", "cancelled", "expired"]:
                    raise ValueError(f"Run failed with status: {run.status}")
                    
                await asyncio.sleep(1)  # Poll every second

    def search(self, query: str, vector_store_type: str = None, collection: str = None, 
              limit: int = 10, filter_dict: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Searches vector stores based on the provided query and parameters.
        Uses async functionality internally for better performance.

        Args:
            query (str): Search query text.
            vector_store_type (Optional[str]): Type of vector store to search.
            collection (Optional[str]): Specific collection to search within.
            limit (int): Maximum number of results.
            filter_dict (Optional[Dict[str, Any]]): Filter criteria.

        Returns:
            List[Dict[str, Any]]: Search results with metadata.
        """
        # Create or get an event loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            # No event loop exists in current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        # Run the async implementation in the event loop
        return loop.run_until_complete(
            self._search_impl(query, vector_store_type, collection, limit, filter_dict)
        )
    
    async def _search_impl(self, query: str, vector_store_type: str = None, collection: str = None, 
                         limit: int = 10, filter_dict: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Async implementation of search method.
        """
        self.logger.info(f"Vector store search: {query} in {vector_store_type}/{collection}")
        
        # Default to OpenAI search
        if not vector_store_type or vector_store_type == 'openai':
            try:
                self.logger.info(f"Would search OpenAI vector store: {query}")
                return [{"source": "openai", "message": "OpenAI vector search not implemented directly"}]
            except Exception as e:
                self.logger.error(f"Error in OpenAI vector search: {str(e)}")
                return []
        
        # Use a specific vector database connector
        if vector_store_type in self.vector_db_connectors:
            connector = self.vector_db_connectors[vector_store_type]
            
            try:
                if not connector.is_connected and not connector.connect():
                    self.logger.error(f"Failed to connect to {vector_store_type}")
                    return []
                
                # Get embedding for query - this can be made async if the embedding service has async API
                from services.utils.embeddings import get_embedding
                # This would be better as get_embedding_async if available
                
                # Run the embedding generation in a thread pool to avoid blocking
                with ThreadPoolExecutor() as executor:
                    query_embedding = await asyncio.get_event_loop().run_in_executor(
                        executor, 
                        lambda: get_embedding(query)
                    )
                
                # If connector provides async search method
                if hasattr(connector, 'search_async'):
                    results = await connector.search_async(
                        collection_name=collection,
                        query_vector=query_embedding,
                        limit=limit,
                        filter_dict=filter_dict
                    )
                else:
                    # Fall back to synchronous method if async not available
                    # Run in a thread pool to avoid blocking
                    loop = asyncio.get_event_loop()
                    results = await loop.run_in_executor(
                        None,
                        lambda: connector.search(
                            collection_name=collection,
                            query_vector=query_embedding,
                            limit=limit,
                            filter_dict=filter_dict
                        )
                    )
                
                return results
                
            except Exception as e:
                self.logger.error(f"Error searching in {vector_store_type}: {str(e)}")
                return []
        
        return []
        
    def query(self, question: str, context: str = None, vector_store_type: str = None, 
             collection: str = None) -> Dict[str, Any]:
        """
        Performs a query operation, combining context with AI processing.
        Uses async functionality internally for better performance.

        Args:
            question (str): The question to be answered.
            context (Optional[str]): Contextual information to aid in answering.
            vector_store_type (Optional[str]): Type of vector store to use.
            collection (Optional[str]): Collection to search within.

        Returns:
            Dict[str, Any]: Query results with metadata.
        """
        # Create or get an event loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            # No event loop exists in current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        # Run the async implementation in the event loop
        return loop.run_until_complete(
            self._query_impl(question, context, vector_store_type, collection)
        )
    
    async def _query_impl(self, question: str, context: str = None, vector_store_type: str = None, 
                        collection: str = None) -> Dict[str, Any]:
        """
        Async implementation of query method.
        """
        # First retrieve context if not provided
        if not context and (vector_store_type and collection):
            search_results = await self._search_impl(
                query=question,
                vector_store_type=vector_store_type,
                collection=collection,
                limit=5
            )
            
            context = "\n\n".join([
                f"Source {i+1}: {result.get('content', '')}" 
                for i, result in enumerate(search_results)
            ])
        
        # Now we can process the query with context
        try:
            # Use an executor to run the AI processing asynchronously if it's a blocking operation
            loop = asyncio.get_event_loop()
            # This is a placeholder for actual AI processing - modify based on your actual implementation
            result = await loop.run_in_executor(
                None, 
                lambda: {"answer": "Answer would be processed here with the context", "context": context}
            )
            return result
        except Exception as e:
            self.logger.error(f"Error in async query processing: {str(e)}")
            return {"error": str(e)}
            
    def batch_search(self, queries: List[str], vector_store_type: str = None, 
                    collection: str = None, limit: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """
        Executes multiple search queries in parallel efficiently.
        
        This is particularly useful when breaking down a complex question into multiple sub-queries
        and wanting to retrieve relevant information for all of them efficiently.
        
        Args:
            queries (List[str]): List of search queries to execute in parallel
            vector_store_type (Optional[str]): Type of vector store to search
            collection (Optional[str]): Specific collection to search within
            limit (int): Maximum number of results per query
            
        Returns:
            Dict[str, List[Dict[str, Any]]]: Dictionary mapping each query to its search results
        """
        # Create or get an event loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            # No event loop exists in current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        # Run the async implementation in the event loop
        return loop.run_until_complete(
            self._batch_search_impl(queries, vector_store_type, collection, limit)
        )
        
    async def _batch_search_impl(self, queries: List[str], vector_store_type: str = None, 
                               collection: str = None, limit: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """
        Async implementation of batch_search.
        """
        self.logger.info(f"Running batch search for {len(queries)} queries in parallel")
        tasks = {}
        
        # Create a task for each query
        for query in queries:
            task = asyncio.create_task(
                self._search_impl(
                    query=query,
                    vector_store_type=vector_store_type,
                    collection=collection,
                    limit=limit
                )
            )
            tasks[query] = task
        
        # Wait for all tasks to complete
        results = {}
        for query, task in tasks.items():
            try:
                results[query] = await task
            except Exception as e:
                self.logger.error(f"Error processing query '{query}': {str(e)}")
                results[query] = []
                
        return results
        
    def process_project_brief(self, project_brief: str) -> Dict[str, Any]:
        """
        Process a project brief by breaking it down into questions,
        searching for relevant information, and assembling a comprehensive response.
        
        Uses async functionality internally for better performance.
        
        Args:
            project_brief (str): The project brief text to process
            
        Returns:
            Dict[str, Any]: Structured response with retrieved information
        """
        # Create or get an event loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            # No event loop exists in current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        # Run the async implementation in the event loop
        return loop.run_until_complete(
            self._process_project_brief_impl(project_brief)
        )
    
    async def _process_project_brief_impl(self, project_brief: str) -> Dict[str, Any]:
        """
        Async implementation of process_project_brief.
        """
        start_time = time.time()
        
        try:
            # Break down the brief into specific questions
            questions = self.break_down_brief_to_questions(project_brief)
            
            if not questions:
                self.logger.warning("No questions generated from project brief")
                return {
                    "status": "warning",
                    "message": "Could not generate research questions from the project brief",
                    "content": "No specific questions could be identified in the brief."
                }
            
            # For each question, search across all available vector stores
            available_stores = self.get_available_vector_stores()
            
            # Track results per store
            all_results = {}
            
            # For each vector store type and collection, run parallel search
            search_tasks = []
            
            for store_type, collections in available_stores.items():
                for collection in collections:
                    task = asyncio.create_task(
                        self._batch_search_impl(
                            queries=questions,
                            vector_store_type=store_type,
                            collection=collection,
                            limit=3  # Limit per query to avoid overwhelming results
                        )
                    )
                    search_tasks.append((store_type, collection, task))
            
            # Wait for all search tasks to complete
            for store_type, collection, task in search_tasks:
                try:
                    store_key = f"{store_type}/{collection}"
                    all_results[store_key] = await task
                except Exception as e:
                    self.logger.error(f"Error searching {store_type}/{collection}: {str(e)}")
            
            # Process and organize the results
            organized_results = self._organize_search_results(questions, all_results)
            
            # Create a final response
            return {
                "status": "success", 
                "message": "Research completed successfully",
                "execution_time": time.time() - start_time,
                "questions": questions,
                "results": organized_results,
                "summary": self._generate_research_summary(organized_results)
            }
            
        except Exception as e:
            self.logger.error(f"Error in async project brief processing: {str(e)}")
            return {
                "status": "error",
                "message": f"Research failed: {str(e)}",
                "execution_time": time.time() - start_time
            }
    
    def _organize_search_results(self, questions: List[str], all_results: Dict[str, Dict[str, List[Dict[str, Any]]]]) -> Dict[str, Any]:
        """Organize search results by question"""
        organized = {}
        
        for question in questions:
            question_results = []
            
            # Gather results from all stores for this question
            for store_key, store_results in all_results.items():
                if question in store_results:
                    # Add store information to each result
                    for result in store_results[question]:
                        result["source_store"] = store_key
                        question_results.append(result)
            
            # Sort by relevance if available
            question_results.sort(
                key=lambda x: x.get("relevance", 0) if isinstance(x.get("relevance"), (int, float)) else 0, 
                reverse=True
            )
            
            organized[question] = question_results
            
        return organized
    
    def _generate_research_summary(self, organized_results: Dict[str, List[Dict[str, Any]]]) -> str:
        """Generate a summary of the research findings"""
        summary_parts = []
        
        summary_parts.append("# Research Summary\n")
        
        for question, results in organized_results.items():
            summary_parts.append(f"## {question}\n")
            
            if not results:
                summary_parts.append("No relevant information found.\n\n")
                continue
                
            # Add a brief summary of top findings
            summary_parts.append("Key findings:\n")
            
            for i, result in enumerate(results[:3], 1):  # Just use top 3 results
                content = result.get("content", "").strip()
                if content:
                    # Truncate long content
                    if len(content) > 200:
                        content = content[:197] + "..."
                    
                    summary_parts.append(f"{i}. {content}\n")
            
            summary_parts.append("\n")
            
        return "\n".join(summary_parts)

    def get_available_vector_stores(self) -> Dict[str, List[str]]:
        """
        Get all available vector stores and their collections.
        
        Returns:
            Dict[str, List[str]]: Mapping of vector store types to their collections
        """
        result = {}
        
        # First include all OpenAI vector stores
        result["openai"] = self.vector_store_ids
        
        # Then add all custom vector stores
        for db_type, connector in self.vector_db_connectors.items():
            try:
                if not connector.is_connected and not connector.connect():
                    continue
                    
                collections = connector.list_collections()
                result[db_type] = collections
                
            except Exception as e:
                self.logger.error(f"Error listing collections for {db_type}: {str(e)}")
                
        return result

    def _create_enhanced_prompt(self, content: str, questions: List[str]) -> str:
        """Create enhanced prompt for analysis."""
        return f"""Analyze the following project brief and research questions:

        PROJECT BRIEF:
        {content}

        RESEARCH QUESTIONS:
        {chr(10).join(f'- {q}' for q in questions)}

        Please provide a comprehensive analysis incorporating findings from the research database.
        Focus on specific insights, data-driven observations, and practical implications."""

    def _format_final_response(self, thread: Any, questions: List[str], metrics: Dict) -> Dict:
        """Format the final response with optional citations."""
        messages = list(self.client.beta.threads.messages.list(
            thread_id=thread.id,
            order="asc"
        ))
        
        if not messages:
            return {'role': 'assistant', 'content': "No information retrieved."}

        final_response = []
        final_response.extend(self._format_research_questions(questions))
        final_response.extend(self._format_message_content(messages, metrics))

        return {
            'role': 'assistant',
            'content': "\n\n".join(final_response)
        }

    def _format_research_questions(self, questions: List[str]) -> List[str]:
        """Format research questions section."""
        formatted = ["## Research Focus Areas\n"]
        formatted.extend(f"{question}\n" for i, question in enumerate(questions, 1))
        formatted.append("\n## Analysis and Findings\n")
        return formatted

    def _format_message_content(self, messages: List[Any], metrics: Dict) -> List[str]:
        """Format message content with optional citations."""
        formatted_content = []
        citation_index = 1
        citations = []

        for msg in messages:
            if msg.role == "assistant":
                for content_item in msg.content:
                    if hasattr(content_item, 'text'):
                        formatted_content.extend(
                            self._process_content_item(content_item, citation_index, citations, metrics)
                        )

        if citations:
            formatted_content.append("\n## Sources and Citations\n\n")
            formatted_content.extend(citations)

        return formatted_content

    def _process_content_item(self, content_item: Any, citation_index: int, citations: List[str], metrics: Dict) -> List[str]:
        formatted_item = []

        # Log all available attributes for troubleshooting
        try:
            attributes = vars(content_item)
        except Exception as e:
            attributes = str(content_item)
        # print("Content item attributes for troubleshooting:", attributes)

        # Attempt to extract text content
        text_attr = getattr(content_item, 'text', None)
        if text_attr is None:
            # Fall back to the 'value' attribute if 'text' is missing.
            text_attr = getattr(content_item, 'value', '')
        elif not isinstance(text_attr, str):
            # If 'text' isn't a string, check if it has a 'value' attribute.
            if hasattr(text_attr, 'value'):
                text_attr = text_attr.value
            else:
                text_attr = str(text_attr)
        raw_markdown = str(text_attr).strip()
        # print("Extracted raw markdown:", raw_markdown)

        # Fallback: if raw_markdown is empty, try converting the entire content_item to a string.
        if not raw_markdown:
            raw_markdown = str(content_item).strip()
            # print("Fallback raw markdown:", raw_markdown)

        # Append annotation markers if annotations exist.
        if hasattr(content_item, 'annotations'):
            for annotation in content_item.annotations:
                if hasattr(annotation, 'file_citation'):
                    metrics['citations_processed'] += 1
                    raw_markdown += f" [{citation_index}]"
                    citations.append(f"[{citation_index}] {annotation.file_citation.file_path}")
                    citation_index += 1

        # Convert the final markdown content to HTML.
        html_output = raw_markdown
        formatted_item.append(html_output)
    
        return formatted_item

    def _initialize_metrics(self, request_id: str, start_time: float) -> Dict:
        """Initialize metrics tracking dictionary."""
        return {
            'request_id': request_id,
            'start_time': start_time,
            'questions_generated': 0,
            'questions_processed': 0,
            'citations_processed': 0,
            'total_messages': 0,
            'errors': []
        }

    def _handle_processing_error(self, error: Exception, request_id: str, start_time: float) -> Dict:
        """Handle and log processing errors with detailed information."""
        error_msg = f"Error processing message: {str(error)}"
        self.log_message(f"""
        === Processing Error [{request_id}] ===
        Error: {error_msg}
        Traceback: {traceback.format_exc()}
        Duration: {time.time() - start_time:.2f}s
        ============================
        """)
        return {
            'role': 'assistant',
            'content': f"An error occurred while processing your request: {str(error)}"
        }

    def log_message(self, message: str) -> None:
        """Log a message with both print and logger."""
        print(message)
        self.logger.info(message)