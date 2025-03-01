from core import *
import logging
import traceback
import random
import string
import time
from datetime import datetime
from typing import Dict, List, Any

import os
from dotenv import load_dotenv

# Load variables from the .env file located in the current directory
load_dotenv('.env')

# Access the environment variables
admin_password = os.getenv("ADMIN_PASSWORD")
secret_key = os.getenv("SECRET_KEY")
production_env = os.getenv("PRODUCTION_ENV")
production_uri = os.getenv("PRODUCTION_URI")
production_allowed_origins = os.getenv("PRODUCTION_ALLOWED_ORIGINS")
testing_websocket = os.getenv("TESTING_WEBSOCKET")
openai_api_key = os.getenv("OPENAI_API_KEY")
assistant_id = os.getenv("ASSISTANT_ID")
vector_store_ids = os.getenv("VECTOR_STORE_IDS")
google_api_key = os.getenv("GOOGLE_API_KEY")
google_search_engine_id = os.getenv("GOOGLE_SEARCH_ENGINE_ID")
workos_client_id = os.getenv("WORKOS_CLIENT_ID")
workos_api_key = os.getenv("WORKOS_API_KEY")
workos_cookie_password = os.getenv("WORKOS_COOKIE_PASSWORD")
financial_api_key = os.getenv("FINANCIAL_API_KEY")

# Print out the variables for debugging purposes
print("ADMIN_PASSWORD:", admin_password)
print("SECRET_KEY:", secret_key)
print("PRODUCTION_ENV:", production_env)
print("PRODUCTION_URI:", production_uri)
print("PRODUCTION_ALLOWED_ORIGINS:", production_allowed_origins)
print("TESTING_WEBSOCKET:", testing_websocket)
print("OPENAI_API_KEY:", openai_api_key)
print("ASSISTANT_ID:", assistant_id)
print("VECTOR_STORE_IDS:", vector_store_ids)
print("GOOGLE_API_KEY:", google_api_key)
print("GOOGLE_SEARCH_ENGINE_ID:", google_search_engine_id)
print("WORKOS_CLIENT_ID:", workos_client_id)
print("WORKOS_API_KEY:", workos_api_key)
print("WORKOS_COOKIE_PASSWORD:", workos_cookie_password)
print("FINANCIAL_API_KEY:", financial_api_key)


# ----- Dummy and Stub Classes -----

# Stub for the autogen.AssistantAgent base class
class AssistantAgent:
    def __init__(self, name, llm_config, system_message):
        self.name = name
        self.llm_config = llm_config
        self.system_message = system_message

# Create a dummy "core" module namespace if needed
# In this example, we simply set AssistantAgent in the global namespace.
autogen = type("autogen", (), {"AssistantAgent": AssistantAgent})

# Dummy configuration object
class Config:
    LIBRARIAN_ENABLED = True

# Dummy OpenAI client with minimal stubs for required methods
class DummyChatCompletion:
    class Choice:
        class Message:
            content = "1. What is the market share for X?\n2. How has the competition evolved?\n3. What are the key financial metrics?\n4. What customer trends are evident?\n5. What are potential growth opportunities?"
        message = Message()
    choices = [Choice()]

class DummyOpenAIChat:
    def completions_create(self, model, messages, temperature, max_tokens):
        # Return a dummy response that simulates generating questions
        return DummyChatCompletion()

    # Provide a method with the same signature as expected.
    completions = property(lambda self: self)

class DummyBetaAssistants:
    def retrieve(self, assistant_id):
        # Return a dummy assistant info dictionary
        return {"assistant_id": assistant_id, "status": "verified"}

    def update(self, assistant_id, tools, tool_resources):
        # Dummy update that does nothing
        return

class DummyBetaThreads:
    class DummyThread:
        id = "dummy_thread_id"
    def create(self, messages):
        # Return a dummy thread object
        return DummyBetaThreads.DummyThread()
    
    def messages_list(self, thread_id, order):
        # Return a list with one dummy assistant message containing a list of content items.
        class DummyContent:
            def __init__(self):
                self.text = "This is a dummy analysis response."
                self.annotations = []  # No annotations for simplicity
        class DummyMessage:
            role = "assistant"
            content = [DummyContent()]
        return [DummyMessage()]

    def messages(self):
        return self

    def create_message(self, *args, **kwargs):
        return

    def runs_create(self, thread_id, assistant_id):
        # Return a dummy run object with a fake id and status
        class DummyRun:
            id = "dummy_run_id"
            status = "completed"
        return DummyRun()

    def runs_retrieve(self, thread_id, run_id):
        # Always return a run with status completed
        class DummyRun:
            id = run_id
            status = "completed"
        return DummyRun()

class DummyBeta:
    def __init__(self):
        self.assistants = DummyBetaAssistants()
        self.threads = DummyBetaThreads()

class DummyOpenAI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.beta = DummyBeta()
        self.chat = DummyOpenAIChat()

# Dummy markdown_to_html converter
def markdown_to_html(markdown_text: str) -> str:
    # For testing, simply wrap the text in <p> tags.
    return f"<p>{markdown_text}</p>"

# ----- LibrarianAgent Class (Same as provided) -----

class LibrarianAgent(autogen.AssistantAgent):
    """
    Enhanced Librarian Agent that provides research and analysis capabilities through OpenAI.
    Handles question generation, thread management, and content processing with comprehensive logging.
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
        Initialize the LibrarianAgent with enhanced configuration management.
        """
        super().__init__(name=name, llm_config=llm_config, system_message=system_message)
        
        # Store base configuration
        self.llm_config = llm_config
        self.openai_assistant = openai_assistant
        self.assistant_id = assistant_id
        self.vector_store_ids = vector_store_ids
        self.logger = logging.getLogger(__name__)
        self.config = config

        # Initialize OpenAI client
        try:
            api_key = llm_config["config_list"][0]["api_key"]
            self.client = DummyOpenAI(api_key=api_key)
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
            self.logger.error(f"Assistant verification failed: {str(e)}")
            raise ValueError("Invalid or unregistered ASSISTANT_ID provided in configuration")

    def enable_file_search(self) -> None:
        """Enable the file_search tool and attach vector stores to the assistant."""
        try:
            self.client.beta.assistants.update(
                assistant_id=self.assistant_id,
                tools=[{"type": "file_search"}],
                tool_resources={"file_search": {"vector_store_ids": self.vector_store_ids}}
            )
            self.logger.info("File Search tool enabled successfully")
        except Exception as e:
            self.logger.error(f"Failed to enable file_search tool: {str(e)}")
            raise

    def break_down_brief_to_questions(self, project_brief: str) -> List[str]:
        """
        Break down project brief into targeted research questions with comprehensive logging.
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
            response = self.client.chat.completions_create(
                model=self.llm_config["config_list"][0]["model"],
                messages=[system_prompt, user_prompt],
                temperature=self.llm_config.get("temperature", 0.6),
                max_tokens=2500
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
        Process incoming messages with enhanced context and optional citations.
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
        
        # Simulate message creation in thread (dummy)
        message = None
        # Simulate a run in the thread (dummy)
        run = self.client.beta.threads.runs_create(thread_id=thread.id, assistant_id=self.assistant_id)

        self._monitor_run_completion(run, thread.id, index, question_start)
        metrics['questions_processed'] += 1

    def _monitor_run_completion(self, run: Any, thread_id: str, question_index: int, start_time: float) -> None:
        """Monitor the completion of a run with detailed status tracking."""
        polling_count = 0
        while run.status in ["queued", "in_progress"]:
            polling_count += 1
            run = self.client.beta.threads.runs_retrieve(
                thread_id=thread_id,
                run_id=run.id
            )
            
            if polling_count % 5 == 0:
                elapsed = time.time() - start_time
                self.log_message(f"Status update - Question {question_index}: {run.status} ({elapsed:.2f}s elapsed)")
            
            time.sleep(1)

    def _format_final_response(self, thread: Any, questions: List[str], metrics: Dict) -> Dict:
        """Format the final response with optional citations."""
        messages = self.client.beta.threads.messages_list(
            thread_id=thread.id,
            order="asc"
        )
        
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
        formatted.extend(f"{question}\n" for question in questions)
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
    
        # Extract the raw markdown content from the object
        raw_markdown = getattr(content_item, 'text', '').strip()
    
        # Optionally integrate annotations into the markdown if needed
        if hasattr(content_item, 'annotations'):
            for annotation in content_item.annotations:
                if hasattr(annotation, 'file_citation'):
                    metrics['citations_processed'] += 1
                    raw_markdown += f" [{citation_index}]"
                    citations.append(f"[{citation_index}] {annotation.file_citation.file_path}")
                    citation_index += 1
    
        html_output = markdown_to_html(raw_markdown)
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

# ----- Dummy Text Object to Trigger the Error -----
# This dummy class does NOT implement a 'strip' method.
class DummyText:
    def __init__(self, text):
        self.value = text  # stored value, but no strip method

    def __str__(self):
        return self.value

# ----- Test Execution -----

def main():
    logging.basicConfig(level=logging.INFO)
    
    # Minimal LLM configuration for testing
    llm_config = {
        "config_list": [
            {
                "api_key": "dummy_api_key",
                "model": "gpt-dummy"
            }
        ],
        "temperature": 0.6
    }
    
    # Instantiate the LibrarianAgent with dummy parameters
    agent = LibrarianAgent(
        name="TestLibrarian",
        llm_config=llm_config,
        system_message="Test system message",
        openai_assistant=None,
        assistant_id="dummy_assistant_id",
        vector_store_ids=[],
        config=Config()
    )
    
    # Prepare a message that will trigger the error.
    # Instead of a proper string, we pass a DummyText object.
    faulty_message = {"content": DummyText("This is a test project brief.")}
    
    # Process the message and print the result.
    result = agent.process_message(faulty_message)
    print("\n--- Process Message Output ---")
    print(result)

if __name__ == "__main__":
    main()