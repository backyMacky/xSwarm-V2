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
    
    def __init__(
        self,
        name: str,
        llm_config: Dict,
        system_message: str,
        openai_assistant: None,
        assistant_id: str,
        vector_store_ids: List[str],
        config: Config
    ):
        """
        Initializes the LibrarianAgent with necessary configurations and connections.

        Args:
            name (str): Identifier for the agent.
            llm_config (Dict): Configuration for the language model.
            system_message (str): Base system message for the agent.
            openai_assistant (Optional[Any]): Instance of OpenAI assistant.
            assistant_id (str): Identifier for the OpenAI assistant.
            vector_store_ids (List[str]): Identifiers for vector stores.
            config (Config): Application configuration object.

        Raises:
            ValueError: If the OpenAI client or assistant verification fails.
        """
        super().__init__(name=name, llm_config=llm_config, system_message=system_message)
        
        # Store base configuration
        self.llm_config = llm_config
        self.openai_assistant = openai_assistant
        self.assistant_id = assistant_id
        self.vector_store_ids = parse_vector_store_ids(vector_store_ids)
        self.logger = logging.getLogger(__name__)
        self.config = config
        self.vector_db_connectors = {}

        # Initialize OpenAI client
        try:
            api_key = llm_config["config_list"][0]["api_key"]
            self.client = OpenAI(api_key=api_key)
            self.logger.info("OpenAI client initialized successfully.")
        except (KeyError, IndexError) as e:
            self.logger.error(f"Failed to initialize OpenAI client: {str(e)}")
            raise ValueError("Invalid LLM configuration provided")

        # Verify assistant exists
        try:
            assistant_info = self.client.beta.assistants.retrieve(
                assistant_id=self.assistant_id
            )
            self.logger.info(f"Assistant verified: {assistant_info}")
        except Exception as e:
            # Don't reference 'assistant_info' here since it may not be assigned
            self.logger.error(f"Assistant verification failed: {str(e)}")
            raise ValueError("Invalid or unregistered ASSISTANT_ID provided in configuration")
            
        # Initialize vector database connectors if configured
        self._initialize_vector_db_connectors()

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

    def process_message(self, message: Dict) -> Dict:
        """
        Processes incoming messages and generates responses.

        Args:
            message (Dict): Input message containing content to process.

        Returns:
            Dict: Processed response.

        Raises:
            Exception: If message processing fails.
        """
        request_id = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        start_time = time.time()
        metrics = self._initialize_metrics(request_id, start_time)

        self.log_message(f"\n=== Starting Message Processing [{request_id}] ===")
        
        if not self.config.LIBRARIAN_ENABLED:
            return {'role': 'assistant', 'content': "Librarian agent is disabled."}

        try:
            content = message.get('content', '').strip()
            questions = self.break_down_brief_to_questions(content)
            metrics['questions_generated'] = len(questions)

            thread = self._create_and_process_thread(content, questions, metrics)
            return self._format_final_response(thread, questions, metrics)

        except Exception as e:
            return self._handle_processing_error(e, request_id, start_time)

    def _create_and_process_thread(self, content: str, questions: List[str], metrics: Dict) -> Any:
        """Create and process analysis thread with comprehensive error handling."""
        enhanced_prompt = self._create_enhanced_prompt(content, questions)
        thread = self.client.beta.threads.create(
            messages=[{"role": "user", "content": enhanced_prompt}]
        )

        self._process_questions_in_thread(thread, questions, metrics)
        return thread

    def _create_enhanced_prompt(self, content: str, questions: List[str]) -> str:
        """Create enhanced prompt for analysis."""
        return f"""Analyze the following project brief and research questions:

        PROJECT BRIEF:
        {content}

        RESEARCH QUESTIONS:
        {chr(10).join(f'- {q}' for q in questions)}

        Please provide a comprehensive analysis incorporating findings from the research database.
        Focus on specific insights, data-driven observations, and practical implications."""

    def _process_questions_in_thread(self, thread: Any, questions: List[str], metrics: Dict) -> None:
        """Process each question in the thread with detailed progress tracking."""
        for i, question in enumerate(questions, 1):
            try:
                self._process_single_question(thread, question, i, metrics)
            except Exception as e:
                self.logger.error(f"Error processing question {i}: {str(e)}")
                continue

    def _process_single_question(self, thread: Any, question: str, index: int, metrics: Dict) -> None:
        """Process a single question with comprehensive error handling and logging."""
        question_start = time.time()
        
        message = self.client.beta.threads.messages.create(
            thread_id=thread.id,
            role="user",
            content=f"Research Focus {index}: {question}"
        )

        run = self.client.beta.threads.runs.create(
            thread_id=thread.id,
            assistant_id=self.assistant_id
        )

        self._monitor_run_completion(run, thread.id, index, question_start)
        metrics['questions_processed'] += 1

    def _monitor_run_completion(self, run: Any, thread_id: str, question_index: int, start_time: float) -> None:
        """Monitor the completion of a run with detailed status tracking."""
        polling_count = 0
        while run.status in ["queued", "in_progress"]:
            polling_count += 1
            run = self.client.beta.threads.runs.retrieve(
                thread_id=thread_id,
                run_id=run.id
            )
            
            if polling_count % 5 == 0:
                elapsed = time.time() - start_time
                self.log_message(f"Status update - Question {question_index}: {run.status} ({elapsed:.2f}s elapsed)")
            
            time.sleep(1)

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
            'total_messages': 0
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

    # Methods for other agents to use specific vector stores
    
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
    
    def search(self, query: str, vector_store_type: str = None, collection: str = None, 
              limit: int = 10, filter_dict: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Searches vector stores based on the provided query and parameters.

        Args:
            query (str): Search query text.
            vector_store_type (Optional[str]): Type of vector store to search.
            collection (Optional[str]): Specific collection to search within.
            limit (int): Maximum number of results.
            filter_dict (Optional[Dict[str, Any]]): Filter criteria.

        Returns:
            List[Dict[str, Any]]: Search results with metadata.
        """
        self.logger.info(f"Vector store search: {query} in {vector_store_type}/{collection}")
        
        # Default to OpenAI search
        if not vector_store_type or vector_store_type == 'openai':
            # Use OpenAI's vector search if no specific vector store was requested
            try:
                # This would need to be implemented to search using the OpenAI API
                # For now, we'll just log that it would happen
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
                
                # Get embedding for query
                # This is a simplified example - in practice, you would need to generate embeddings
                # using the same model that was used to create the vector database
                from services.utils.embeddings import get_embedding
                query_embedding = get_embedding(query)
                
                # Search the database
                results = connector.search(
                    collection_name=collection,
                    query_vector=query_embedding,
                    limit=limit,
                    filter_dict=filter_dict
                )
                
                return results
                
            except Exception as e:
                self.logger.error(f"Error searching in {vector_store_type}: {str(e)}")
                return []
        
        self.logger.warning(f"Vector store type {vector_store_type} not available")
        return []
        
    def query(self, question: str, context: str = None, vector_store_type: str = None, 
             collection: str = None) -> Dict[str, Any]:
        """
        Queries vector stores using Retrieval-Augmented Generation (RAG).

        Args:
            question (str): The question to answer.
            context (Optional[str]): Additional context.
            vector_store_type (Optional[str]): Type of vector store to use.
            collection (Optional[str]): Specific collection to query.

        Returns:
            Dict[str, Any]: Answer with sources and confidence.
        """
        self.logger.info(f"Vector store query: {question} in {vector_store_type}/{collection}")
        
        # Step 1: Search for relevant documents
        search_results = self.search(
            query=question,
            vector_store_type=vector_store_type,
            collection=collection,
            limit=5
        )
        
        if not search_results:
            return {
                "answer": "I couldn't find relevant information to answer this question.",
                "sources": [],
                "confidence": 0.0
            }
        
        # Step 2: Build context from search results
        documents = []
        sources = []
        
        for result in search_results:
            if "content" in result:
                documents.append(result["content"])
            elif "text" in result:
                documents.append(result["text"])
                
            if "source" in result:
                sources.append(result["source"])
            elif "id" in result:
                sources.append(result["id"])
        
        # Combine documents into context
        combined_context = "\n\n".join(documents)
        
        # Step 3: Answer the question using the context
        # For a real implementation, you would use the LLM to generate an answer
        # This is a placeholder
        answer = f"Based on the retrieved documents, I would answer: This is a placeholder answer. In a real implementation, the answer would be generated by an LLM using the context from {vector_store_type}/{collection}."
        
        return {
            "answer": answer,
            "sources": sources,
            "confidence": 0.7,  # Placeholder confidence score
            "context_used": combined_context[:200] + "..." if len(combined_context) > 200 else combined_context
        }