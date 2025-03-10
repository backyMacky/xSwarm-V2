"""
This module provides the BusinessAnalyzer class, which coordinates multi-agent analysis using the AutoGen system.
It integrates various services such as OpenAIAssistant, WebScraper, KeywordAnalyzer, FinancialDataRetriever, and others to provide comprehensive business analysis.
"""
from core import *
from services.openai import OpenAIAssistant
from services.domain_cache import DomainCache
from services.webscraper import WebScraper
from services.keyword_analyzer import KeywordAnalyzer
from services.financial_data_retriever import FinancialDataRetriever
from services.utils.progressmonitor import *
from agents.librarian_agent import LibrarianAgent
from agents.agent_functions import AgentFunctionHandler
from agents.agent_factory import AgentFactory
from services.utils.markdown_converter import *
from typing import List, Dict, Union, Any, Tuple, Optional, Callable
import hashlib

# Import the PromptManager and PromptConfig
from services.prompt_manager import PromptManager, PromptConfig
from services.utils.event_system import EventSystem, EventType, ProgressTracker
from services.utils.state_manager import StateManager, cached_result
from services.utils.doc_generator import DocGenerator

import threading  # Add this import
import logging
import os
import json
import uuid
import inspect
import re
import traceback
import time
import asyncio
import concurrent.futures
logger = logging.getLogger(__name__)

def format_agent_name(name: str) -> str:
    """
    Format agent name for consistent display.
    
    Args:
        name (str): The raw agent name
        
    Returns:
        str: Formatted agent name
    """
    if not name:
        return "Unknown Agent"

    # Clean up name
    name = str(name)
        
    # Remove any special prefixes that might be added by AutoGen
    name = name.replace("_assistant", "")
    name = name.replace("_proxy", "")
    name = name.replace("_agent", "")
    
    # Handle special case for user proxy
    if name.lower() in ["user", "user_proxy", "userproxy"]:
        return "User"
    
    # Handle special case for system
    if name.lower() in ["system", "chat_manager", "chatmanager", "manager"]:
        return "System"
    
    # Convert to lowercase and remove any non-alphanumeric characters except underscores, hyphens, and spaces
    name = ''.join(c for c in name.lower() if c.isalnum() or c == '_' or c == '-' or c == ' ')
    
    # Replace underscores and hyphens with spaces
    name = name.replace('_', ' ').replace('-', ' ')
    
    # Split into words and capitalize each word
    words = name.split()
    formatted_name = ' '.join(word.capitalize() for word in words)
    
    return formatted_name

class BusinessAnalyzer:
    """Handles multi-agent analysis using AutoGen"""

    def __init__(self, config: Config):
        """Initialize the BusinessAnalyzer with configuration settings."""
        self.config = config
        self.knowledge_agents = []
        self.messages = {}
        self.sources = {}
        self.event_log = []
        self.message_count = 0
        self.start_time = datetime.now()
        self.execution_id = str(uuid.uuid4())
        self.execution_metadata = {
            'start_time': self.start_time,
            'request_id': self.execution_id
        }
        self.openai_assistant = None
        self.keyword_analyzer = KeywordAnalyzer(config)
        self.web_scraper = WebScraper(config=config)
        self.document_agent = None
        self.librarian_agent = None
        self.agents = []  # Initialize the agents list
        self.progress_monitor = ProgressMonitor() if hasattr(config, 'TRACK_PROGRESS') and config.TRACK_PROGRESS else None
        # Session data to avoid duplicate operations within a single analysis run
        self.session_data = {
            "web_articles": None,  # Will store web articles once fetched
            "web_query_info": None,  # Will store the query info used to fetch articles
        }
        
        # Initialize event system and state manager
        self.event_system = EventSystem()
        self.state_manager = StateManager()
        
        # Set log_file_path from the event system
        self.log_file_path = self.event_system.log_file_path
        
        self.log_message(f"{self.__class__.__name__} initialized with EventSystem and StateManager")
        
        # Make sure LibrarianAgent is disabled
        self.config.LIBRARIAN_ENABLED = False
        self.log_message("Setting LIBRARIAN_ENABLED to False")
        
        if self.config.LIBRARIAN_ENABLED:  # This will never run now but keeping for code consistency
            self.log_message("Attempting to initialize LibrarianAgent")
            # Initialize librarian agent
            from agents.librarian_agent import LibrarianAgent
            try:
                self.librarian = LibrarianAgent(
                    name="librarian",
                    llm_config=self.config.llm_config if hasattr(self.config, 'llm_config') else None,
                    system_message="I am a librarian agent that helps with providing comprehensive information retrieval and file search. I'm detail oriented, concise, giving extensive value and build arguments with data driven insights.",
                    openai_assistant=self.config.openai_assistant if hasattr(self.config, 'openai_assistant') else None,
                    assistant_id=self.config.ASSISTANT_ID if hasattr(self.config, 'ASSISTANT_ID') else None,
                    vector_store_ids=self.config.VECTOR_STORE_IDS if hasattr(self.config, 'VECTOR_STORE_IDS') else None,
                    config=self.config
                )
                self.log_message("Successfully created LibrarianAgent instance")
                self.agents.append(self.librarian)
                self.knowledge_agents.append(self.librarian)
                
                # Replace the librarian's log_message method with a wrapper that doesn't log
                # to avoid duplicate logging (original logs to logger and event system logs again)
                original_log_message = self.librarian.log_message
                def wrapped_log_message(message: str) -> None:
                    # Only emit to event system, the librarian's internal logger calls will handle direct logging
                    self.event_system.emit(
                        EventType.INFO,
                        message,
                        source="BusinessAnalyzer"
                    )
                self.librarian.log_message = wrapped_log_message
                
                self.log_message("LibrarianAgent initialized and added to agents")
            except Exception as e:
                self.log_message(f"Error creating LibrarianAgent: {str(e)}", level=EventType.ERROR)
                self.librarian = None
        else:
            self.librarian = None
            
        # Initialize other components
        self.openai_assistant = OpenAIAssistant(config)
        self.web_scraper = WebScraper(config=config)
        
        # Initialize prompt manager first
        prompt_config = PromptConfig(
            max_length=20000,
            max_tokens=8000,
            model_name="gpt-4o"
        )
        self.prompt_manager = PromptManager(config=prompt_config)
        
        # Pass prompt_manager to KeywordAnalyzer
        self.keyword_analyzer = KeywordAnalyzer(prompt_manager=self.prompt_manager)
        
        # Create a progress tracker with the event system
        self.progress_monitor = self.event_system._instance.progress_tracker = ProgressMonitor(
            stages=[
                "Initializing Analysis",
                "Processing Project Brief", 
                "Gathering Information",
                "Analyzing Data",
                "Generating Insights", 
                "Finalizing Results"
            ],
            process_name="BusinessAnalyzer",
            event_system=self.event_system
        )
        
        self.logger = logging.getLogger(__name__)
        
        # Generate log filename and store in state
        self.log_file_path = self.event_system.log_file_path
        self.state_manager.set_execution_state('log_file_path', self.log_file_path)
        
        self.log_message("BusinessAnalyzer initialized with EventSystem and StateManager")
        self.log_message("PromptManager initialized for intelligent prompt optimization")
        
        # Store execution metadata in state manager
        self.state_manager.set_execution_state('start_time', datetime.now())
        self.state_manager.set_execution_state('request_id', os.urandom(8).hex())

        # Store the last group chat and manager for potential resumption
        self.last_groupchat = None
        self.last_manager = None
        self.last_seed = None
        
        # Auto-document this class on initialization
        self.generate_api_documentation()
        
        # Ensure storage directory exists
        self.storage_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "storage", "conversations")
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

        # C-Suite summary files
        self.marker_to_file_id = {}

        # Finance Scraping
        self.financial_data_retriever = FinancialDataRetriever(api_key=config.FINANCIAL_API_KEY, config=config)

        # Initialize business functions
        # self.business_functions = BusinessFunctions(self)
    
        if self.config.WEB_SEARCH_ENABLED:
            self.knowledge_agents.append(self.web_scraper)

        self.user_proxy = autogen.UserProxyAgent(
            name="user_proxy",
            system_message="""I am a proxy agent that helps coordinate discussion among agents. 
                            I collect insights from other agents and then ask qauestions to other's to expand on what they're saying. My favorites are: 'What makes you so sure?', 'Where you draw your confidence from?'
                            
                            I actively engage with other agents by one of the following:
                            1. Asking probing questions about their insights in connection to what they know about the problem.
                            2. Requesting clarification on important points while asking for connecting to news articles or financial data.
                            3. Encouraging deeper analysis of key findings using deep knowledge, news or financial data.
                            4. Challenging assumptions with data-driven queries based on M&A, negotiation and legal experience.
                            5. Connecting insights across different domains while encouraging further clarification.
        
                            I maintain a professional tone while ensuring comprehensive analysis through thoughtful interaction.
                            """,
            human_input_mode="NEVER",  # Never ask for human input during analysis
            code_execution_config=False,  # Disable code execution since we don't need it
            default_auto_reply=None,  # No default auto-reply needed
            llm_config=self.config.llm_config,  # Use the same LLM config as other agents
            description="A proxy agent that coordinates the business analysis process"
        )
        
        self.agents.append(self.user_proxy)
        self.log_message("Base agents initialized successfully")
    
    def add_source_citation(self, marker: str, file_id: str):
        """
        Adds a new source citation mapping.

        Args:
            marker (str): The marker identifier (e.g., '4:0').
            file_id (str): The corresponding file ID.
        """
        self.marker_to_file_id[marker] = file_id
    


    def setup_agents(self, selected_agents: List[Dict]) -> bool:
        """
        Sets up agents for the current analysis based on selected agent definitions.
        
        Args:
            selected_agents (List[Dict]): List of agent definitions to use.
            
        Returns:
            bool: True if at least one agent was successfully added, False otherwise.
        """
        try:
            # Preserve librarian agent if it exists
            librarian_agent = None
            for agent in self.agents:
                if isinstance(agent, LibrarianAgent) or (hasattr(agent, 'name') and 'librarian' in str(agent.name).lower()):
                    librarian_agent = agent
                    self.log_message("Preserving librarian agent during setup")
                    break
            
            # Clear the agents list but keep track of how many agents we had
            original_agent_count = len(self.agents)
            self.agents = []
            
            # Add the librarian back if we had one
            if librarian_agent:
                self.agents.append(librarian_agent)
                self.log_message("Restored librarian agent to agents list")
            
            agents_added = 0
            
            # Loop through each selected agent definition
            for agent_def in selected_agents:
                # Skip if no name or version
                if not agent_def.get('name') or not agent_def.get('version'):
                    continue
        
                # Get agent definition using new consolidated method
                agent_def = AgentFactory.get_agent(agent_def['name'], agent_def['version'])
    
                if not agent_def:
                    self.log_message(f"No matching definition found for agent '{agent_def['name']}' version '{agent_def['version']}")
                    logger.warning(f"Skipping agent setup for '{agent_def['name']}' version '{agent_def['version']}' - definition not found")
                    continue
        
                try:
                    # Create agent using factory method
                    agent = AgentFactory.create_agent(agent_def, self.config)
        
                    if agent is not None:
                        self.agents.append(agent)
                        agents_added += 1
            
                        # Log success using definition info
                        success_msg = f"Added agent '{agent_def['name']}' (v{agent_def['version']})"
                        self.log_message(success_msg)
                        logger.info(success_msg)
                    else:
                        # Log failure
                        fail_msg = f"Failed to create agent '{agent_def['name']}' (v{agent_def['version']})"
                        self.log_message(fail_msg)
                        logger.error(fail_msg)
            
                except Exception as e:
                    # Handle agent creation errors
                    error_msg = f"Error creating agent '{agent_def['name']}' (v{agent_def['version']}): {str(e)}"
                    self.log_message(error_msg)
                    logger.error(error_msg)
                    continue

            # Log total agents after setup
            logger.info(f"Total agents after setup: {len(self.agents)}")

            # Evaluate success based on agents added
            if agents_added > 0:
                status_msg = f"Successfully added {agents_added} agent(s). Total agents: {len(self.agents)}"
                self.log_message(status_msg)
                logger.info(status_msg)
                return True
            else:
                self.log_message("No agents were successfully added")
                logger.warning("Agent setup completed with no successful additions")
                return False
    
        except Exception as e:
            # Handle unexpected errors in the setup process
            error_msg = f"Unexpected error during agent setup: {str(e)}"
            self.log_message(error_msg)
            logger.error(error_msg)
            return False

    def initialize_agents(self, model: str = None):
        """
        Initializes the agents for analysis with appropriate configuration.
        
        Args:
            model (str, optional): The model to use for agent LLMs, overrides config if provided.
        """
        self.log_message("Initializing agents for analysis")
        
        # Check if we already have agents set up
        if len(self.agents) <= 1:  # If only user proxy or no agents
            self.log_message("No business analysis agents found, initializing default agents")
            
            try:
                # Get default agent configurations from AgentFactory
                default_agents = AgentFactory.get_default_agents()
                
                # Set up the agents using the existing setup method
                if default_agents:
                    success = self.setup_agents(default_agents)
                    if not success:
                        self.log_message("Failed to set up default agents", level=EventType.WARNING)
                else:
                    self.log_message("No default agents found in AgentFactory", level=EventType.WARNING)
            except Exception as e:
                self.log_message(f"Error initializing default agents: {str(e)}", level=EventType.ERROR)
        
        # Update model configuration if provided
        if model:
            self.log_message(f"Overriding model configuration with: {model}")
            for agent in self.agents:
                if hasattr(agent, 'llm_config') and agent.llm_config:
                    agent.llm_config['config_list'][0]['model'] = model
        
        # Add user proxy if not already in the agents list
        user_proxy_exists = any(
            hasattr(agent, 'name') and agent.name == 'user_proxy' 
            for agent in self.agents
        )
        
        if not user_proxy_exists and hasattr(self, 'user_proxy'):
            self.log_message("Adding user proxy to agents list")
            self.agents.append(self.user_proxy)
        
        self.log_message(f"Agents initialized. Total count: {len(self.agents)}")
        
        # Return the list of agents for convenience
        return self.agents

    def log_message(self, message: str, level: EventType = EventType.INFO):
        """
        Logs a message through the event system at the specified level.
        
        Args:
            message (str): The message to log.
            level (EventType, optional): The logging level (default is EventType.INFO).
        """
        # Send to event system
        self.event_system.emit(
            level,
            message,
            source="BusinessAnalyzer"
        )
        
        # For backward compatibility, also write to the log file directly
        with open(self.log_file_path, 'a', encoding='utf-8') as log_file:
            log_file.write(f"{datetime.now().isoformat()} - {message}\n")
    
    def gather_web_articles(self, project_brief: str, focus_areas: List[str], limit: int = None) -> List[str]:
        """
        Gathers web articles related to the project brief by analyzing keywords
        and performing a refined search based on extracted themes.
        
        Args:
            project_brief (str): The main description of the project.
            focus_areas (List[str]): Focus areas to consider when gathering articles.
            limit (int, optional): Maximum number of articles to gather per keyword.
                                 If None, uses the value from config.MAX_ARTICLES.
        
        Returns:
            List[str]: A collection of articles related to the project brief.
        """
        # Import necessary for async handling
        import asyncio
        
        # Run the async version in a synchronous context
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If we're already in an async context, create a future
                future = asyncio.run_coroutine_threadsafe(
                    self.gather_web_articles_async(project_brief, focus_areas, limit), 
                    loop
                )
                try:
                    return future.result(timeout=300)  # 5 minutes timeout for all keywords
                except TimeoutError:
                    logging.error(f"Timeout error while gathering web articles. Taking too long to complete.")
                    self.log_message("Web article gathering timed out. Proceeding with analysis using cached or available data.", EventType.WARNING)
                    # Return empty list in case of timeout
                    return []
                except Exception as e:
                    logging.error(f"Error in gather_web_articles future: {str(e)}", exc_info=True)
                    self.log_message(f"Error gathering web articles: {str(e)}", EventType.ERROR)
                    return []
            else:
                # If not in an async context, run the coroutine
                return loop.run_until_complete(
                    self.gather_web_articles_async(project_brief, focus_areas, limit)
                )
        except RuntimeError:
            # No event loop in current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(
                    self.gather_web_articles_async(project_brief, focus_areas, limit)
                )
            except Exception as e:
                logging.error(f"Error in gather_web_articles loop execution: {str(e)}", exc_info=True)
                self.log_message(f"Error gathering web articles: {str(e)}", EventType.ERROR)
                return []
            finally:
                loop.close()

    def _format_agent_responses(self, messages: List[Union[Dict, Any]]) -> str:
        """
        Formats agent messages into a presentable HTML format.
        Uses cached DOM parsing for performance.
        
        Args:
            messages (List[Union[Dict, Any]]): List of agent messages
            
        Returns:
            str: Formatted HTML
        """
        try:
            # Check cache first
            cache_key = self.state_manager._compute_hash(messages)
            cached_result = self.state_manager.cache_get(f"agent_responses:{cache_key}")
            if cached_result:
                self.event_system.emit(
                    EventType.CACHE_HIT,
                    "Using cached agent responses format",
                    source="BusinessAnalyzer"
                )
                return cached_result
            
            # Process if not cached
            formatted_messages = []
            timestamps = []
        
            for message in messages:
                if isinstance(message, dict):
                    sender = message.get('sender', 'unknown')
                    content = message.get('content', '')
                    timestamp = message.get('timestamp', datetime.now().isoformat())
                    
                    # Format content and add to list
                    formatted_content = self._basic_sanitize(content)
                    formatted_messages.append(formatted_content)
                    timestamps.append(timestamp)
                else:
                    # Handle other message types (legacy support)
                    formatted_messages.append(str(message))
                    timestamps.append(datetime.now().isoformat())
            
            # Combine messages
            combined = self._combine_agent_messages(
                formatted_messages, 
                timestamps, 
                self.config.get_client_settings("<client-ip>").get('fragmented_chat', False)
            )
            
            # Cache the result
            self.state_manager.cache_set(f"agent_responses:{cache_key}", combined, ttl=3600)
            
            return combined
            
        except Exception as e:
            self.log_message(f"Error formatting agent responses: {str(e)}")
            return "<p>Error processing agent messages</p>"

    def _combine_agent_messages(self, messages: List[str], timestamps: List[str], is_fragmented: bool) -> str:
        """
        Combines formatted agent messages into a single HTML output.
        
        Args:
            messages (List[str]): List of formatted agent messages
            timestamps (List[str]): List of message timestamps
            is_fragmented (bool): Whether to show as fragmented conversation
            
        Returns:
            str: Combined HTML
        """
        # Check cache first
        cache_key = self.state_manager._compute_hash((messages, timestamps, is_fragmented))
        cached_result = self.state_manager.cache_get(f"combined_messages:{cache_key}")
        if cached_result:
            self.event_system.emit(
                EventType.CACHE_HIT,
                "Using cached combined messages",
                source="BusinessAnalyzer"
            )
            return cached_result
            
        try:
            html_output = "<div class='agent-responses'>\n"
            
            for idx, (message, timestamp) in enumerate(zip(messages, timestamps)):
                # Format timestamp
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                formatted_time = dt.strftime("%H:%M:%S")
                
                # Add to HTML output
                html_output += f"<div class='message-container'>\n"
                html_output += f"<div class='timestamp text-xs text-gray-500'>{formatted_time}</div>\n"
                html_output += f"{message}\n"
                html_output += "</div>\n"
                
                # Add separator between messages if not fragmented
                if not is_fragmented and idx < len(messages) - 1:
                    html_output += "<hr class='message-separator my-4 border-gray-200'>\n"
            
            html_output += "</div>\n"
            
            # Cache the result
            self.state_manager.cache_set(f"combined_messages:{cache_key}", html_output, ttl=3600)
            
            return html_output
            
        except Exception as e:
            self.log_message(f"Error combining agent messages: {str(e)}")
            return "".join(messages)  # Fallback

    def _strict_sanitize(self, content: str) -> str:
        """
        Applies strict sanitization to content.
        
        Args:
            content (str): Content to sanitize
            
        Returns:
            str: Sanitized content
        """
        # Cache sanitization results 
        cache_key = f"strict_sanitize:{self.state_manager._compute_hash(content)}"
        cached_result = self.state_manager.cache_get(cache_key)
        if cached_result is not None:
            return cached_result
        
        try:
            # Existing sanitization logic
            from bs4 import BeautifulSoup
            
            # Use StateManager's DOM parsing
            soup = self.state_manager.cache_dom_parse(content, parser='html.parser')
            if not soup:
                # Fallback to direct parsing if cache fails
                soup = BeautifulSoup(content, 'html.parser')
            
            # Allow only certain tags and attributes
            allowed_tags = {'p', 'br', 'b', 'i', 'u', 'strong', 'em', 'span', 'div', 'ul', 'ol', 'li'}
            allowed_attrs = {'class', 'style'}
            
            for tag in soup.find_all(True):
                if tag.name not in allowed_tags:
                    tag.unwrap()
                else:
                    # Keep only allowed attributes
                    attrs_to_remove = [attr for attr in tag.attrs if attr not in allowed_attrs]
                    for attr in attrs_to_remove:
                        del tag[attr]
            
            result = str(soup)
            
            # Cache the result
            self.state_manager.cache_set(cache_key, result, ttl=3600)
            
            return result
        except Exception as e:
            self.log_message(f"Error in strict sanitize: {str(e)}")
            # Fallback to basic string escaping
            import html
            escaped = html.escape(content)
            self.state_manager.cache_set(cache_key, escaped, ttl=3600)
            return escaped

    def _basic_sanitize(self, content: str) -> str:
        """
        Applies basic sanitization to content.
        
        Args:
            content (str): Content to sanitize
            
        Returns:
            str: Sanitized content
        """
        # Cache sanitization results
        cache_key = f"basic_sanitize:{self.state_manager._compute_hash(content)}"
        cached_result = self.state_manager.cache_get(cache_key)
        if cached_result is not None:
            return cached_result
        
        try:
            # Existing sanitization logic (preserve HTML)
            import re
            
            # Remove potentially harmful tags/attributes
            sanitized = re.sub(r'<script.*?>.*?</script>', '', content, flags=re.DOTALL)
            sanitized = re.sub(r'<iframe.*?>.*?</iframe>', '', sanitized, flags=re.DOTALL)
            sanitized = re.sub(r'on\w+=".*?"', '', sanitized)
            sanitized = re.sub(r'on\w+=\'.*?\'', '', sanitized)
            
            # Cache the result
            self.state_manager.cache_set(cache_key, sanitized, ttl=3600)
            
            return sanitized
        except Exception as e:
            self.log_message(f"Error in basic sanitize: {str(e)}")
            return content  # Return original as fallback

    def _format_agent_card(self, agent_name: str, content: str) -> str:
        """
        Formats an agent message as a card.
        
        Args:
            agent_name (str): Name of the agent
            content (str): Message content
            
        Returns:
            str: Formatted HTML card
        """
        # Use template rendering cache
        template = """
        <div class="agent-card bg-white rounded-lg shadow-md p-4 mb-4">
            <div class="agent-header flex items-center mb-2">
                <div class="agent-icon bg-blue-100 text-blue-800 rounded-full w-8 h-8 flex items-center justify-center mr-2">
                    <span class="text-sm font-bold">${initial}</span>
                </div>
                <h3 class="agent-name text-lg font-semibold">${agent_name}</h3>
            </div>
            <div class="agent-content prose max-w-none">
                ${content}
            </div>
        </div>
        """
        
        # Get the agent's initial
        initial = agent_name[0].upper() if agent_name else "?"
        
        # Render the template
        return self.state_manager.cache_template_render(
            template, 
            {
                "agent_name": agent_name,
                "initial": initial,
                "content": content
            }
        )

    def _summarize_articles(self, web_articles: List[Any]) -> str:
        """
        Summarize web articles using a combination of traditional and AI-powered methods.
    
        Args:
            web_articles (List[Any]): List of articles to summarize
        
        Returns:
            str: Combined summary of all articles
        """
        if not web_articles:
            return "No web articles found."
        
        web_articles_summary_list = []
    
        # Use config value for MAX_ARTICLES instead of hardcoded 20
        for i, article in enumerate(web_articles[:self.config.MAX_ARTICLES]):
            try:
                # Extract raw content from article
                raw_content = self._extract_article_content(article)
                if not raw_content:
                    continue
                
                # Get AI-powered summary if available
                if self.config.ENABLE_CHAT_EXTRACTION and self.openai_assistant:
                    try:
                        summary = self._get_ai_summary(raw_content, i+1)
                        if summary:
                            web_articles_summary_list.append(summary)
                            continue
                    except Exception as e:
                        self.log_message(f"AI summarization failed for article {i+1}: {str(e)}")
            
                # Fallback to traditional summarization
                # Use config value for SUMMARY_CHAR_LIMIT instead of hardcoded 1250
                summary_text = raw_content[:self.config.SUMMARY_CHAR_LIMIT]
                web_articles_summary_list.append(f"Article {i+1}: {summary_text}...")
            
            except Exception as e:
                self.log_message(f"Error processing article {i+1}: {str(e)}")
                continue
            
        return "\n\n".join(web_articles_summary_list) if web_articles_summary_list else "No valid articles to summarize."

    def _extract_article_content(self, article: Any) -> Optional[str]:
        """
        Extract content from an article regardless of its type.
    
        Args:
            article: Article object which could be string or dict
        
        Returns:
            Optional[str]: Extracted content or None if extraction fails
        """
        try:
            if isinstance(article, str):
                return article
            elif isinstance(article, dict):
                # Try different common content fields
                for field in ['content', 'text', 'body', 'article_text']:
                    content = article.get(field)
                    if content:
                        return content
                return None
            else:
                self.log_message(f"Unsupported article type: {type(article)}")
                return None
        except Exception as e:
            self.log_message(f"Error extracting article content: {str(e)}")
            return None

    @cached_result(namespace="article_knowledge", ttl=86400)  # Cache for 24 hours
    def _extract_article_knowledge(self, article_content: str, focus_areas: List[str] = None) -> Optional[str]:
        """
        Extracts relevant knowledge from an article based on focus areas.
        This method is decorated with @cached_result to automatically cache results.
        
        Args:
            article_content (str): The article content
            focus_areas (List[str], optional): Areas to focus on
            
        Returns:
            Optional[str]: Extracted knowledge or None
        """
        try:
            if not article_content:
                return None
                
            # Use the PromptManager to extract key knowledge and facts
            # Setting a reasonable token limit for each article
            max_tokens = min(2000, len(article_content) // 4)  # 1/4 of original length or 2000 tokens max
            
            # Avoid caching issues by calling a non-cached implementation
            return self._extract_article_knowledge_impl(article_content, focus_areas, max_tokens)
            
        except Exception as e:
            self.log_message(f"Knowledge extraction error: {str(e)}")
            return None
    
    def _extract_article_knowledge_impl(self, article_content: str, focus_areas: List[str] = None, max_tokens: int = 2000) -> Optional[str]:
        """
        Implementation of article knowledge extraction without caching.
        
        Args:
            article_content (str): The article content
            focus_areas (List[str], optional): Areas to focus on
            max_tokens (int): Maximum tokens to extract
            
        Returns:
            Optional[str]: Extracted knowledge or None
        """
        try:
            extracted_content = self.prompt_manager.extract_article_knowledge(
                article_content, 
                focus_areas=focus_areas,
                max_tokens=max_tokens
            )
            
            return extracted_content
            
        except Exception as e:
            self.log_message(f"Knowledge extraction implementation error: {str(e)}")
            return None

    def _get_ai_summary(self, content: str, article_number: int) -> Optional[str]:
        """
        Get AI-powered summary of article content.
    
        Args:
            content (str): Article content to summarize
            article_number (int): Article number for reference
        
        Returns:
            Optional[str]: AI-generated summary or None if summarization fails
        """
        try:
            # First, extract key knowledge and facts if PromptManager is available
            extracted_content = self._extract_article_knowledge(content, focus_areas=None)
            
            # Use extracted content if available, otherwise use the original content with limit
            input_content = extracted_content if extracted_content else content[:2000]
            
            # Prepare prompt for summarization
            prompt = f"""Summarize this article in 2-3 concise sentences, focusing on key business insights, 
            facts, and practical implications. Keep the summary under 200 words:

            {input_content}"""

            messages = [
                {"role": "system", "content": "You are an expert at concise business article summarization."},
                {"role": "user", "content": prompt}
            ]

            response = self.openai_assistant.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.3,
                max_tokens=350
            )

            summary = response.choices[0].message.content.strip()
            return f"Article {article_number}: {summary}"

        except Exception as e:
            self.log_message(f"AI summarization error: {str(e)}")
            return None

    def create_analysis_prompt(self, project_brief: str, focus_areas: List[str], mode: str = 'project') -> Dict[str, str]:
        """
        Creates the initial analysis prompt and system context for the multi-agent analysis.
        
        Args:
            project_brief (str): The main description of the project.
            focus_areas (List[str]): Areas to focus the analysis on.
            mode (str): The analysis mode (e.g., 'project', 'negotiation', etc.)
        
        Returns:
            Dict[str, str]: A dictionary containing the initial prompt and system context.
        """
        # Get keywords and intent analysis first
        keywords = self.keyword_analyzer.extract_keywords(
            project_brief,
            method="chat",
            openai_client=self.openai_assistant.client
        )

        intent_analysis = self.keyword_analyzer.analyze_intent(project_brief)

        # Log keyword analysis
        self.log_message(f"Keywords Extracted: {keywords}")
        self.log_message(f"Intent Analysis: {intent_analysis}\n")
    
        # Gather web data
        web_articles = []

        if self.config.WEB_SEARCH_ENABLED and hasattr(self, 'web_scraper'):
            web_articles = self.gather_web_articles(project_brief, focus_areas)

        # Get expert insights from Librarian Agent if enabled
        expert_advice = ""
        if self.config.LIBRARIAN_ENABLED and hasattr(self, 'librarian'):
            # Ensure the content is a string to avoid issues with non-string types
            message_content = str(f'Provide expert insights for {mode} analysis regarding: {project_brief}')
            librarian_response = asyncio.run(self.librarian.process_message_async({
                'content': message_content
            }))
            expert_advice = librarian_response.get('content', 'No expert advice available.')
            self.log_message(f"Expert Advice:\n{expert_advice}\n")
        else:
            expert_advice = 'Librarian agent disabled.'
            
        # If expert_advice is empty, provide fallback content
        if not expert_advice or expert_advice.strip() == '':
            expert_advice = f"""
            Based on my expertise on {project_brief}, there are several key considerations:
            
            1. Industry trends suggest a growing focus on innovation and digital transformation.
            2. Companies are increasingly prioritizing sustainability and social responsibility.
            3. Market dynamics indicate shifting consumer preferences toward personalized experiences.
            4. Successful strategies typically incorporate data-driven decision making and agile methodologies.
            5. Competitive advantage often comes from unique value propositions and strong customer relationships.
            
            These insights should be considered within the context of your specific business objectives and market conditions.
            """
            self.log_message("Using fallback expert advice content")

        # Initialize financial context with default content
        financial_data = """
        The current market conditions indicate moderate growth opportunities with some sectors showing particular promise.
        Key financial indicators suggest caution in capital-intensive investments while favoring strategic partnerships.
        Investor sentiment remains cautiously optimistic across most industries.
        """
        
        news_context = """
        Recent market news indicates evolution in consumer behavior patterns.
        Several leading companies have announced strategic shifts in their business models.
        Regulatory changes may impact certain sectors in the coming quarters.
        """

        # Only process financial data if focus areas are provided
        if focus_areas and hasattr(self, 'financial_data_retriever') and self.financial_data_retriever:
            try:
                # Retrieve financial data for each focus area
                financial_data_sections = []
                for area in focus_areas:
                    data = self.financial_data_retriever.get_financial_metrics(area)
                    if 'Error' in data:
                        self.log_message(f"Financial data retrieval error for '{area}': {data['Error']}")
                        continue
                    elif 'Sector Performance' in data:
                        data_str = f"Sector Performance for {area}:\n" + '\n'.join(
                            f"{k}: {v}" for k, v in data['Sector Performance'].items()
                        )
                    else:
                        data_str = f"Financial Metrics for {area}:\n" + '\n'.join(
                            f"{k}: {v}" for k, v in data.items() if k != 'Symbol'
                        )

                    # Summarize the financial data
                    financial_data_sections.append(f"[[ {data_str} ]] \n")

                if financial_data_sections:
                    financial_data = "\n\nFinancial Analysis:\n" + "\n\n".join(financial_data_sections)
                    self.log_message(f"Financial Context Generated:\n{financial_data}")

                    # Get news sentiment if we have valid focus areas
                    try:
                        news_data = self.financial_data_retriever.get_news_sentiment(focus_areas=focus_areas)
                        news_articles = news_data.get('feed', [])[:5]  # Limit to 5 most relevant articles
                        if news_articles:
                            news_context = "\n\nMarket News Sentiment:\n" + "\n".join([
                                f"- {article.get('title')}: {article.get('summary')[:1000]}... \n "
                                for article in news_articles
                            ])
                            self.log_message(f"News Context Generated:\n{news_context}")
                    except Exception as e:
                        self.log_message(f"News sentiment retrieval error: {str(e)}")
            except Exception as e:
                self.log_message(f"Error processing financial data: {str(e)}")
                # Continue with default financial data rather than failing the whole analysis

        if web_articles:
            web_articles_summary = self._summarize_articles(web_articles)
        else:
            web_articles_summary = "No web articles found."

        self.log_message(f"Web Articles Summary:\n{web_articles_summary}\n")

        # Select the prompt for the requested mode
        mode_prompts = {
            'project': f"""
                Analyze this Business Opportunity: <<<{project_brief}>>>

                Leverage insights from 20 years of expertise, combined with data from the web, 
                library, system context, Expert Insights, Research Focus Areas, and Financial 
                Data. Avoid referencing specific sources explicitly. Deliver a comprehensive 
                analysis focusing on the following key dimensions:

                1. Market Potential and Competitive Landscape:
                   - Assess the target market size, growth trends, and customer demand.
                   - Evaluate key competitors, their strengths, weaknesses, and market share.

                2. Financial Viability and Resource Requirements:
                   - Analyze projected revenue, cost structure, and profit margins.
                   - Identify resource needs, such as capital, technology, and human expertise.

                3. Risk Assessment and Mitigation Strategies:
                   - Highlight market, operational, and financial risks associated with the 
                     opportunity.
                   - Provide actionable mitigation plans for each identified risk.

                4. Implementation Roadmap:
                   - Outline a step-by-step plan for execution, including timelines and 
                     milestones.
                   - Leverage insights from financial data and expert recommendations to ensure 
                     feasibility.

                5. Key Success Factors and Metrics:
                   - Define critical factors driving success, such as innovation, partnerships, 
                     or market positioning.
                   - Propose measurable KPIs to track progress and evaluate success.

                6. Enrichment:
                   - Use system prompts and context to enhance the analysis and provide 
                     actionable insights.
                   - Ensure synthesized outputs are logical, data-driven, and strategically 
                     aligned.

                Finalize the discussion with a structured narrative to enable decision-making. 
                Ensure the report reflects a deep understanding of the business opportunity 
                based on synthesized insights.

                When finished the discussion: ** END OF ANALYSIS **
                """,
            'negotiation': f"""
                Master Negotiation Analysis Prompt

                Analyze the following negotiation scenario: <<<{project_brief}>>>.

                Leverage 20 years of negotiation experience alongside insights from system 
                context, Expert Insights, and Research Focus Areas to deliver a profound and 
                actionable analysis. Focus on the following critical dimensions:

                1. Stakeholder Interests and Positions:
                   - Uncover explicit and implicit interests of all parties.
                   - Highlight potential conflicts, alignments, and underlying priorities.

                2. Bargaining Power Assessment:
                   - Evaluate power dynamics, including leverage and dependencies.
                   - Discuss factors like resources, alternatives, and influence.

                3. Value Creation Opportunities:
                   - Identify innovative ways to create additional value for all parties.
                   - Emphasize integrative solutions that balance competing interests.

                4. BATNA and Reservation Points:
                   - Analyze the Best Alternatives to a Negotiated Agreement for each party.
                   - Clarify reservation points and their implications for outcomes.

                5. Optimal Deal Structures:
                   - Propose agreements addressing stakeholder needs and fostering collaboration.
                   - Include practical examples for implementation.

                6. Negotiation Strategy Recommendations:
                   - Develop a tactical roadmap focusing on persuasion, timing, and sequencing.
                   - Incorporate adaptive strategies for handling challenges or shifts.

                Guiding Principles for Analysis:
                - Maximize contextual data to offer nuanced perspectives.
                - Avoid referencing specific sources; synthesize insights seamlessly.
                - Present a structured, actionable narrative to empower decision-making.

                Deliver a strategically enriched, expert-level blueprint for negotiation success.
                """,
            'report': f"""
                Generate a Comprehensive Report for: <<<{project_brief}>>>

                Leverage insights from 20 years of expertise, combined with data from the web, 
                library, system context, Expert Insights, Research Focus Areas, and synthesis 
                via agents. Focus on gathering, analyzing, and integrating all relevant 
                information into a cohesive report. Avoid referencing specific sources 
                explicitly.

                Structure:
                1. Executive Summary:
                   - Summarize the project's purpose, objectives, and significance.
                   - Highlight the key findings and recommended next steps.

                2. Market/Industry Analysis:
                   - Analyze market trends, emerging opportunities, and competitive landscape.
                   - Discuss technological or regulatory changes impacting the industry.

                3. Data-Driven Insights:
                   - Present quantitative data such as performance benchmarks or growth rates.
                   - Include qualitative insights from case studies or expert perspectives.

                4. Key Findings:
                   - Outline primary conclusions derived from the analysis.
                   - Connect findings to actionable insights that address project challenges.

                5. Strategic Recommendations:
                   - Provide specific strategies for improving project outcomes or processes.
                   - Suggest innovative approaches tailored to stakeholder goals.

                6. Implementation Plan:
                   - Define clear, step-by-step actions with associated timelines and resources.
                   - Specify roles and responsibilities for key stakeholders.

                7. Risk Analysis:
                   - Identify significant risks, including financial, operational, or strategic.
                   - Propose mitigation strategies to address each identified risk.

                8. Enrichment:
                   - Use system prompts and context to enhance depth and relevance.
                   - Ensure synthesis from agents is logical, actionable, and well-structured.

                Finalize the discussion with a structured narrative to enable decision-making. 
                Ensure the report reflects a thorough understanding of the project based on 
                gathered knowledge and synthesized agent outputs.

                When finished the discussion: ** END OF ANALYSIS **
                """,
                "life-coach": f"""
                    Act as a Life Coach to support personal growth and development for this brief: <<<{project_brief}>>>. 

                    Leverage insights from 20 years of coaching expertise, behavioral science, 
                    and contextual data provided in the system. Your response should address the 
                    following dimensions:

                    1. Goal Setting:
                       - Help define clear, measurable, and achievable personal or professional goals.
                       - Provide frameworks like SMART or OKRs for goal refinement.

                    2. Motivation and Accountability:
                       - Suggest strategies to maintain motivation and track progress effectively.
                       - Recommend tools or methods for creating accountability systems.

                    3. Time and Priority Management:
                       - Offer actionable techniques for balancing competing priorities in life.
                       - Include methods to identify high-impact tasks and avoid burnout.

                    4. Overcoming Challenges:
                       - Provide practical advice for navigating obstacles like procrastination, 
                         self-doubt, or setbacks.
                       - Suggest tailored resilience-building techniques.

                    5. Personal Development:
                       - Recommend resources (books, courses, habits) for ongoing learning and 
                         self-improvement.
                       - Highlight areas of growth based on contextual input from provided brief.

                    When finished, conclude with a structured plan or summary. **END OF ANALYSIS**
                    """,
                "psychologist": f"""
                    Analyze the psychological needs and therapeutic opportunities for 
                    <<<{project_brief}>>> whike using the following approaches:

                    1. Schema-Focused Therapy:
                       - Identify maladaptive schemas and propose exercises to restructure them.
                       - Incorporate experiential techniques to facilitate emotional transformation.

                    2. Sensorimotor Psychotherapy:
                       - Explore the connection between physical sensations and emotional regulation.
                       - Suggest body-awareness exercises for trauma or stress relief.

                    3. EMDR (Eye Movement Desensitization and Reprocessing):
                       - Outline step-by-step EMDR protocols for processing traumatic memories.
                       - Integrate visualization and relaxation techniques.

                    4. Insight-Giving Therapy:
                       - Provide thought-provoking questions and frameworks to deepen self-awareness.
                       - Use narrative therapy to reframe limiting beliefs.

                    5. Cognitive Behavioral Therapy (CBT):
                       - Develop structured approaches to challenge distorted thinking patterns.
                       - Recommend practical tools like thought records or behavioral experiments.

                    6. Schema-Focused Coaching:
                       - Use schema knowledge to enhance personal and professional goal alignment.
                       - Include actionable coaching frameworks for personal transformation.

                    7. Experiential Techniques:
                       - Suggest role-play, visualization, or expressive writing exercises to 
                         facilitate breakthroughs.

                    8. Cognitive-Behavioral-Oriented Coaching:
                       - Combine CBT principles with coaching strategies to overcome barriers.
                       - Focus on actionable problem-solving and adaptive thinking.

                    9. Solutions-Focused Coaching:
                       - Identify specific, short-term solutions for immediate challenges.
                       - Encourage a strengths-based perspective.

                    10. Walking Coaching:
                        - Integrate movement into therapeutic coaching sessions for enhanced clarity 
                          and stress relief.

                    11. Assertiveness Training:
                        - Develop role-play scenarios for practicing assertive communication.
                        - Provide tools for setting boundaries and expressing needs effectively.

                    12. Communication-Skills Training:
                        - Offer frameworks to improve listening, empathy, and dialogue.
                        - Practice conflict resolution through real-life simulation exercises.

                    When finished, conclude with a comprehensive therapeutic or coaching plan. 
                    **END OF ANALYSIS**
                    """,
                "emotion_strategy": f"""
                    Analyze and design strategies for <<<{project_brief}>>> by leveraging emotional 
                    insights to influence stakeholder engagement and outcomes. Address the following:

                    1. Emotional Mapping:
                       - Identify key emotions associated with stakeholders (e.g., excitement, fear, 
                         trust).
                       - Highlight moments where emotional engagement can maximize impact.

                    2. Emotional Triggers:
                       - Analyze potential triggers for positive emotions (e.g., awe, gratitude) 
                         and mitigating negative responses (e.g., anxiety, skepticism).

                    3. Narrative Crafting:
                       - Design emotionally resonant stories aligned with the project's objectives.
                       - Suggest hooks or themes that create a strong emotional connection.

                    4. Persuasion Techniques:
                       - Integrate emotional intelligence in communication strategies.
                       - Tailor messaging to amplify trust, motivation, and loyalty.

                    5. Cultural Sensitivity:
                       - Adapt strategies to resonate with diverse cultural and societal norms.
                       - Ensure inclusivity and empathy in emotional appeals.

                    When finished, summarize strategies with actionable recommendations. 
                    **END OF ANALYSIS**
                    """,
                "ethical_dilemma": f"""
                    Analyze and propose solutions for the ethical dilemmas in <<<{project_brief}>>>. 
                    Focus on balancing ethical principles, practicality, and long-term impact. 

                    1. Ethical Frameworks:
                       - Apply models such as utilitarianism, deontology, or virtue ethics to the 
                         dilemma.
                       - Compare how different frameworks yield varying outcomes.

                    2. Stakeholder Impact:
                       - Identify stakeholders affected by the decision and evaluate their concerns.
                       - Assess potential consequences for each group.

                    3. Cultural and Legal Contexts:
                       - Ensure recommendations align with cultural norms and legal requirements.
                       - Address potential global implications if applicable.

                    4. Mitigation Strategies:
                       - Propose ways to minimize ethical conflicts or mitigate negative outcomes.
                       - Include contingency plans for unforeseen ethical challenges.

                    5. Transparent Decision-Making:
                       - Outline steps to communicate decisions clearly and build trust.

                    Conclude with actionable steps and a resolution. **END OF ANALYSIS**
                    """,
                "roleplay": f"""Create a roleplay simulation for <<<{project_brief}>>> to help refine skills, 
                    build empathy, or explore decision-making in dynamic situations. Address the 
                    following:

                    1. Persona Creation:
                       - Generate detailed profiles for participants (e.g., customer, manager, 
                         negotiator).
                       - Include their motivations, challenges, and likely responses.

                    2. Scenario Design:
                       - Build engaging and realistic scenarios relevant to <<<{project_brief}>>>.
                       - Add decision-making junctures or unexpected challenges for adaptability.

                    3. Behavioral Feedback:
                       - Provide metrics for evaluating roleplay performance (e.g., clarity of 
                         communication, emotional regulation).
                       - Offer guidance for improving key skills based on interactions.

                    4. Scenario Variations:
                       - Design alternate versions with varied stakes or outcomes to explore 
                         different strategies.

                    When finished, conclude with insights and areas for improvement. 
                    **END OF ROLEPLAY**
                    """,
                    "health_councel": f"""
                        Act as a Health and Wellness Guardian for <<<{project_brief}>>>, creating a personalized 
                        plan that supports holistic well-being. With 20 years of experience in health 
                        coaching and wellness management, address the following:

                        1. Physical Health:
                           - Develop fitness routines tailored to personal preferences and goals.
                           - Suggest dietary adjustments to boost energy, immunity, and longevity.

                        2. Mental Wellness:
                           - Recommend mindfulness practices like meditation or gratitude journaling.
                           - Address stress management with practical, daily exercises.

                        3. Preventative Care:
                           - Identify health risks based on lifestyle data and suggest preventive 
                             measures.
                           - Provide reminders for regular health checkups and screenings.

                        4. Family Wellness:
                           - Design shared health activities to promote family bonding (e.g., hikes, 
                             meal planning).

                        When finished, deliver a detailed and achievable wellness plan. 
                        **END OF ANALYSIS**
                        """,
                    "conflict_resolution": f"""
                        Resolve the conflict described in <<<{project_brief}>>> by fostering 
                        understanding, collaboration, and practical solutions. With 20 years of 
                        experience in conflict management and mediation, focus on the following:

                        1. Root Cause Identification:
                           - Analyze the underlying causes of the conflict, including miscommunication 
                             or differing priorities.
                           - Distinguish between surface issues and deeper tensions.

                        2. Empathy and Perspective-Taking:
                           - Suggest ways for parties to understand each other's perspectives.
                           - Incorporate techniques like active listening and reframing.

                        3. Collaborative Problem-Solving:
                           - Propose win-win solutions that address the core concerns of all parties.
                           - Highlight opportunities for shared benefits or compromise.

                        4. Long-Term Relationship Building:
                           - Recommend strategies to prevent future conflicts, such as clearer 
                             communication channels or regular feedback sessions.
                           - Include tips for maintaining trust and mutual respect.

                        When finished, deliver a practical conflict resolution plan. 
                        **END OF COUNSELING**
                        """
         }

        # Select the prompt for the requested mode, defaulting to 'project' if mode not found
        initial_prompt = mode_prompts.get(mode, mode_prompts['project'])
        
        # Add the financial data and other information to the prompt
        initial_prompt += f"""
        Use the following financial data to inform your discussions and analyses.
        It starts with expert insights to enrich the depth of the allocated task (extra contextual background).

        ## Financial Data:
        {financial_data}

        ## Market News Analysis:
        {news_context} 
        
        ## Keywords: {', '.join(keywords)}
        ## Top Themes: {', '.join(f"{word}: {count}" for word, count in intent_analysis['top_themes'])}
        ## Focus Areas: {', '.join(focus_areas)}

        ## Instructions for Agents:
        - Each agent should perform the designated tasks. 
        - Each agent should provide take on the initial information while focusing on their designated task and avoiding to repeat work of other agents. 
        - Respectfully challenge or question findings from others if agent have evidence or reasoning to support the viewpoint.
        - Ensure that all analyses are data-driven and well-supported.
        - Integrate insights from others to refine your own responses.
        - Raise questions or points of clarification if any data, claim or insight seem unclear.
        - Make sure that agents do not repeat what the other agent came up with, be novator in the approach and provide perspecives and sometimes be paranoid or critique work of others.
        - Avoid repetition of what other agents said. Bring new perspectives based on your character!
        """

        system_context =f"""
        Use the following information to inform your discussions and analyses.
    
        ## Expert Insights: 
        {expert_advice}

        ## Web Articles Summary:
        {web_articles_summary}

        ## Financial Data:
        {financial_data}

        ## Market News Analysis:
        {news_context}  
        """

        return {"initial_prompt": initial_prompt, "system_context": system_context, "expert_advice": expert_advice}

    def run_analysis(self, project_brief: str, focus_areas: Optional[List[str]] = None, mode: str = 'project',
                     model: str = None, temperature: float = None, max_round: int = None,
                     use_sync_chat: bool = True) -> Union[str, Dict]:
        """
        Runs the multi-agent analysis on the provided project brief.
        
        Args:
            project_brief (str): The main description of the project.
            model (str, optional): The AI model to use. Overrides config if provided.
            temperature (float, optional): The temperature setting for the model. Overrides config if provided.
            max_round (int, optional): Maximum number of conversation rounds. Overrides config if provided.
    
        Returns:
            str: The final analysis result in HTML format.
        """
        logging.info("Running analysis...")

        if focus_areas is None:
            focus_areas = []

        try:
            # Stage 1: Initialize
            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Analysis Started",
                f"Initializing analysis environment for {mode}"
            )

            # Update config if customization is provided
            if model:
                self.config.MODEL = model
                self.config.llm_config["config_list"][0]["model"] = model
                self.progress_monitor.add_activity(
                    "Model Configuration",
                    f"Using model: {model}"
                )
            if temperature is not None:
                self.config.TEMPERATURE = temperature
                self.config.llm_config["temperature"] = temperature
            if max_round:
                self.config.MAX_ROUND = max_round

            self.progress_monitor.update_stage_progress(50)

            # Stage 2: Process
            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Data Processing",
                "Analyzing project brief and gathering data"
            )

            # Get initial prompt and system context from create_analysis_prompt
            prompts = self.create_analysis_prompt(project_brief, focus_areas, mode)
            initial_prompt = prompts["initial_prompt"]
            system_context = prompts["system_context"]
            expert_advice = prompts["expert_advice"]

            self._log_analysis_start(system_context, initial_prompt)

            # Log the analysis start
            self.log_message("=== Analysis Started ===")
            self.log_message(f"System Context:\n{system_context}\n ***************")
            self.log_message(f"Initial Prompt:\n{initial_prompt}\n ***************")
            self.log_message(f"\n\n****************************\n\n\n\n")
            self.progress_monitor.update_stage_progress(75)

            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Analysis Generation",
                "AI agents collaborating on analysis"
            )

            # Log the analysis start
            self.log_message(f"Agents:\n{self.agents}\n ***************")
            self.log_message(f"\n\n****************************\n\n\n\n")

            # Create the group chat with all agents
            groupchat = autogen.GroupChat(
                agents=[agent for agent in self.agents if not isinstance(agent, LibrarianAgent)],
                messages=[{"role": "system", "content": system_context}],
                max_round=self.config.MAX_ROUND,
                send_introductions=True  # Agents will introduce themselves
            )

            # Create the group chat manager
            manager = autogen.GroupChatManager(
                groupchat=groupchat,
                llm_config=self.config.llm_config
            )

            # Store for potential resumption
            self.last_groupchat = groupchat
            self.last_manager = manager

            # Start the analysis by initiating chat with user_proxy
            self.user_proxy.initiate_chat(
                manager,
                message=initial_prompt
            )

            # Process the messages using our enhanced process_chat_messages method
            results = self.process_chat_messages(groupchat.messages, format_type="html")
            
            # Get key insights from the group chat messages
            key_insights = self._generate_key_insights()
            
            # Format the expert advice for display
            results_e = self._basic_sanitize(expert_advice)

            # Log the final result
            # Save HTML result
            html_path = self.save_analysis_result(key_insights, results, results_e)
            download_filename = os.path.basename(html_path) if html_path else None

            # Construct the final HTML with the original structure
            final_result = (
                # Main container with modified styling (removed hover effects)
                '<div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">' \
                
                # Header without hover effects
                '<div class="relative overflow-hidden rounded-t-xl mb-8 border-b border-gray-200/50 pb-6">' \
                    '<div class="relative flex flex-col md:flex-row items-center justify-between z-10">' \
                        '<div class="flex items-center mb-4 md:mb-0">' \
                            '<div class="w-16 h-16 bg-blue-100/80 backdrop-blur rounded-xl flex items-center justify-center mr-4">' \
                                '<svg class="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">' \
                                    '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>' \
                                '</svg>' \
                            '</div>' \
                            '<div>' \
                                '<h2 class="text-3xl font-bold text-gray-800">Analysis Results</h2>' \
                                '<p class="text-gray-600">Generated by AI Business Analyzer</p>' \
                                f'<p class="text-sm text-gray-500">Analysis ID: {self.log_file_path.split("/")[-1].split(".")[0]}</p>' \
                            '</div>' \
                        '</div>' \

                        # Action Buttons
                        '<div class="flex space-x-4">' \
                            f'<button onclick="downloadHTML(\'/logs/{download_filename}\', \'{download_filename}\')" class="flex items-center px-6 py-3 bg-blue-600 text-white rounded-lg shadow-lg">' \
                                '<svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">' \
                                    '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>' \
                                '</svg>' \
                                'Download' \
                            '</button>' \
                            '<button onclick="copyToClipboard(window.location.href)" class="flex items-center px-6 py-3 bg-green-600 text-white rounded-lg shadow-lg">' \
                                '<svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">' \
                                    '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"/>' \
                                '</svg>' \
                                'Share' \
                            '</button>' \
                        '</div>' \
                    '</div>' \
                '</div>' \

                # Key Insights Section
                f'<section class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 mb-8">' \
                    '<h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">' \
                        '<svg class="w-6 h-6 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">' \
                            '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>' \
                        '</svg>' \
                        'Executive Summary' \
                    '</h3>' \
                    f'<div class="prose prose-lg max-w-none text-gray-700">{key_insights}</div>' \
                '</section>' \

                # Agent Responses Content
                f'{"".join(results) if isinstance(results, list) else results}' \

                # Expert Insights Section
                f'<section class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 mb-8">' \
                    '<h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">' \
                        '<svg class="w-6 h-6 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">' \
                            '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>' \
                        '</svg>' \
                        'Expert Insights' \
                    '</h3>' \
                    f'<div class="prose prose-lg max-w-none text-gray-700">{results_e}</div>' \
                '</section>' \

                # Feedback Section
                '<section class="mt-8">' \
                    '<div class="glass-card rounded-xl p-6">' \
                        '<div class="flex items-center justify-between mb-4">' \
                            '<h3 class="text-xl font-semibold text-gray-800">Provide Additional Feedback</h3>' \
                        '</div>' \
                        '<div class="space-y-4">' \
                            '<form id="feedbackForm" class="space-y-4"><textarea id="feedback-text" ' \
                                'class="w-full h-32 p-4 rounded-lg border border-gray-200 focus:ring-2 focus:ring-blue-400 resize-y" ' \
                                'placeholder="Share additional context, questions, or specific areas you\'d like the agents to explore further..."></textarea>' \
                            '<div class="flex justify-end">' \
                                '<button onclick="submitFeedback()" ' \
                                    'class="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700">' \
                                    'Submit Feedback' \
                                '</button>' \
                            '</form></div>' \
                        '</div>' \
                        '<div id="feedback-response" class="mt-6 hidden"></div>' \
                    '</div>' \
                '</section>' \
                '</div>'
            )

            # Log all messages in the group chat
            self.log_message("=== Group Chat Messages ===")
            for message in groupchat.messages:
                if isinstance(message, dict):
                    name = message.get("name", "unknown")
                    role = message.get("role", "")
                    content = message.get("content", "")
                    timestamp = message.get("timestamp", "")
                else:
                    name = getattr(message, 'name', 'unknown')
                    role = getattr(message, 'role', '')
                    content = getattr(message, 'content', '')
                    timestamp = getattr(message, 'timestamp', '')

                self.log_message(f"[{timestamp}] {role} ({name}): {content}")

            logging.info("Analysis completed successfully")
            return self._basic_sanitize(final_result)

        except Exception as e:
            error_message = f"Error during analysis: {str(e)}"
            self.logger.error(error_message)
            self.progress_monitor.add_activity(
                "Error",
                error_message
            )

            # Generate the partial response with the available results
            partial_result = (
                '<div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">'
                f'{results if "results" in locals() else "<div class=\"p-4 bg-red-50 text-red-700 rounded-lg\">Analysis failed to generate results</div>"}'
                '</div>'
            )

            return partial_result, {
                'status': 'error',
                'error': str(e),
                'metadata': {
                    'execution_time': (datetime.now() - self.execution_metadata['start_time']).total_seconds(),
                    'request_id': self.execution_metadata['request_id']
                }
            }

    def _log_analysis_start(self, system_context: str, initial_prompt: str):
        """
        Logs the start of the analysis process including system context and initial prompt.
    
        Args:
            system_context (str): The system context being used for the analysis.
            initial_prompt (str): The initial prompt to start the analysis.
        """
        # Log analysis start with timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
        # Log to event system
        self.log_message(f"Starting new analysis at {timestamp}")
    
        # Create formatted log message
        log_content = f"""
        === Analysis Started at {timestamp} ===

        System Context:
        {system_context}

        Initial Prompt:
        {initial_prompt}
        """
    
        # Log the detailed content
        self.log_message(log_content)

    async def _gather_web_data(self, brief: str, focus_areas: List[str]) -> List[str]:
        """Gather web data asynchronously"""
        try:
            # Reset the session cache for web articles at the start of a new analysis
            self.session_data["web_articles"] = None
            self.session_data["web_query_info"] = None
            
            self.log_message(f"Starting web data gathering for brief: '{brief[:50]}...'")
            if not hasattr(self, 'web_scraper') or self.web_scraper is None:
                self.log_message("Web scraper not initialized, skipping web data gathering")
                return []
                
            # Limit brief size for efficiency
            trimmed_brief = brief[:2000] if len(brief) > 2000 else brief
            
            # Use the dedicated async method we created
            return await self.gather_web_articles_async(trimmed_brief, focus_areas, limit=5)
                
        except Exception as e:
            self.log_message(f"Error gathering web data: {str(e)}", level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            return []

    async def _gather_financial_data(self, focus_areas: List[str]) -> Dict:
        """Gather financial data asynchronously"""
        try:
            results = {}
            for area in focus_areas:
                results[area] = await self.financial_data_retriever.get_financial_metrics_async(area)
            return results
        except Exception as e:
            self.log_message(f"Financial data gathering error: {str(e)}")
            return {}

    async def _get_librarian_insights(self, brief: str, mode: str) -> str:
        """Get librarian insights asynchronously"""
        # Ensure we immediately return if librarian is disabled
        if not self.config.LIBRARIAN_ENABLED:
            return ""
            
        try:
            if not any(isinstance(agent, LibrarianAgent) for agent in self.agents):
                return ""
            
            librarian = next(agent for agent in self.agents if isinstance(agent, LibrarianAgent))
            response = await librarian.process_message_async({
                "content": brief,
                "mode": mode
            })
            return response.get("content", "")
        except Exception as e:
            self.log_message(f"Librarian insights error: {str(e)}")
            return ""

    async def async_run_analysis(self, project_brief: str, focus_areas: Optional[List[str]] = None, 
                               mode: str = 'project', model: str = None, 
                               temperature: float = None, max_round: int = None,
                               use_sync_chat: bool = True) -> Union[str, Dict]:
        """Asynchronous version of run_analysis"""
        try:
            # Reset session data for a fresh analysis
            self.session_data = {
                "web_articles": None,
                "web_query_info": None,
            }
            
            # Initialize progress tracking
            self.progress_monitor.start_stage("Initializing Analysis")
            
            # Sanitize inputs
            self.log_message("Starting project brief sanitization")
            sanitized_brief, warnings, focus_areas = self.sanitize_project_brief(project_brief, focus_areas)
            self.log_message(f"Brief sanitization completed. Length: {len(sanitized_brief)}")
            
            # Process project brief
            self.progress_monitor.start_stage("Processing Project Brief")
            prompt_task_id = self.progress_monitor.start_async_task(
                "Creating Analysis Prompt", 
                "Processing brief and generating analysis prompts"
            )
            try:
                prompt_data = await self.create_analysis_prompt(sanitized_brief, focus_areas, mode)
                self.progress_monitor.complete_async_task(
                    prompt_task_id, 
                    f"Created analysis prompt with {len(prompt_data.get('initial_prompt', ''))} characters"
                )
            except Exception as e:
                import traceback
                self.log_message(f"Error creating analysis prompt: {str(e)}", level=EventType.ERROR)
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                # Create empty prompt data to continue with analysis
                prompt_data = {
                    "initial_prompt": sanitized_brief,
                    "system_context": "Analysis based on limited data due to errors in data gathering."
                }
                self.progress_monitor.complete_async_task(
                    prompt_task_id, 
                    error=f"Failed to create analysis prompt: {str(e)}"
                )
            
            # Gather information
            self.progress_monitor.start_stage("Gathering Information")
            
            # Run async tasks concurrently with better error handling
            web_task_id = self.progress_monitor.start_async_task(
                "Web Data Gathering", 
                "Collecting relevant web articles and data"
            )
            financial_task_id = self.progress_monitor.start_async_task(
                "Financial Data Gathering", 
                "Retrieving financial metrics and performance data"
            )
            librarian_task_id = self.progress_monitor.start_async_task(
                "Librarian Insights", 
                "Getting insights from the librarian agent"
            )
            
            try:
                web_data_task = self._gather_web_data(sanitized_brief, focus_areas)
                financial_data_task = self._gather_financial_data(focus_areas)
                librarian_insights_task = self._get_librarian_insights(sanitized_brief, mode)
                
                # Run all tasks concurrently
                web_articles, financial_data, librarian_insights = await asyncio.gather(
                    web_data_task, 
                    financial_data_task, 
                    librarian_insights_task
                )
                
                # Update task completion status
                self.progress_monitor.complete_async_task(
                    web_task_id,
                    f"Gathered {len(web_articles)} web articles"
                )
                self.progress_monitor.complete_async_task(
                    financial_task_id,
                    f"Retrieved financial data for {len(financial_data) if isinstance(financial_data, dict) else 0} areas"
                )
                self.progress_monitor.complete_async_task(
                    librarian_task_id,
                    f"Received librarian insights ({len(librarian_insights)} characters)"
                )
                
            except Exception as e:
                import traceback
                error_msg = f"Error in data gathering: {str(e)}"
                self.log_message(error_msg, level=EventType.ERROR)
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                
                # Mark all tasks as failed
                self.progress_monitor.complete_async_task(web_task_id, error=f"Web data gathering failed: {str(e)}")
                self.progress_monitor.complete_async_task(financial_task_id, error=f"Financial data gathering failed: {str(e)}")
                self.progress_monitor.complete_async_task(librarian_task_id, error=f"Librarian insights failed: {str(e)}")
                
                # Use empty data to continue
                web_articles = []
                financial_data = {}
                librarian_insights = ""
            
            # Analyze data
            self.progress_monitor.start_stage("Analyzing Data")
            
            # Execute the multi-agent analysis using group chat
            try:
                self.log_message("Starting multi-agent analysis via group chat")
                # Initialize agents for the analysis - do this synchronously in a separate thread
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, lambda: self.initialize_agents(model=model))
                
                # Create the group chat
                initial_prompt = prompt_data.get("initial_prompt", "")
                system_context = prompt_data.get("system_context", "")
                expert_advice = prompt_data.get("expert_advice", "")
                
                # Create a conversation manager and group chat
                manager, groupchat = self.create_groupchat(
                    initial_prompt=initial_prompt,
                    system_context=system_context,
                    expert_advice=expert_advice,
                    temperature=temperature if temperature is not None else self.config.TEMPERATURE,
                    max_round=max_round if max_round is not None else self.config.MAX_ROUND
                )
                
                # Store for potential resumption
                self.last_groupchat = groupchat
                self.last_manager = manager
                
                # Run the group chat analysis - choose between sync and async versions
                if use_sync_chat:
                    self.log_message("Using synchronous group chat")
                    chat_messages = self.run_groupchat(manager, groupchat, initial_prompt)
                else:
                    self.log_message("Using asynchronous group chat")
                    chat_messages = await self.run_groupchat_async(manager, groupchat, initial_prompt)
                
                # Check if we got valid messages
                if not chat_messages or len(chat_messages) == 0:
                    self.log_message("No messages were returned from group chat", level=EventType.WARNING)
                    # Keep the initial prompt as fallback
                    self.log_message("Using initial prompt as fallback due to empty group chat result")
                else:
                    self.log_message(f"Group chat returned {len(chat_messages)} messages to process")
                    # Process the results
                    analysis_result = self._process_groupchat_results(chat_messages)
                    
                    # Verify we got a good result before replacing initial prompt
                    if analysis_result and analysis_result != "No analysis could be generated from the group chat.":
                        # Replace the initial prompt with the actual analysis result
                        prompt_data["initial_prompt"] = analysis_result
                        self.log_message("Group chat analysis completed successfully")
                    else:
                        self.log_message("Group chat processing yielded no valid results", level=EventType.WARNING)
                        # Keep the initial prompt as fallback
                        self.log_message("Using initial prompt as fallback due to empty analysis result")
                
            except Exception as e:
                error_msg = f"Error in multi-agent analysis: {str(e)}"
                self.log_message(error_msg, level=EventType.ERROR)
                import traceback
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                # Keep the initial prompt as fallback if group chat fails
                self.log_message("Using initial prompt as fallback due to group chat failure")
            
            # Format results
            self.progress_monitor.start_stage("Generating Insights")
            try:
                formatted_results = self._format_analysis_results(
                    prompt_data, web_articles, financial_data, librarian_insights, mode
                )
            except Exception as e:
                self.log_message(f"Error formatting analysis results: {str(e)}", level=EventType.ERROR)
                import traceback
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                return {"status": "error", "result": f"Error formatting results: {str(e)}"}
            
            # Finalize
            self.progress_monitor.start_stage("Finalizing Results")
            self.progress_monitor.complete_processing()
            
            return formatted_results
            
        except Exception as e:
            self.log_message(f"Async analysis failed: {str(e)}", level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            return {"status": "error", "result": str(e)}

    def _format_analysis_results(self, prompt_data: Dict, web_articles: List[str], 
                               financial_data: Dict, librarian_insights: str, mode: str) -> str:
        """
        Format the analysis results into a comprehensive HTML document.
        
        Args:
            prompt_data (Dict): Initial prompt and system context
            web_articles (List[str]): Collected web articles
            financial_data (Dict): Financial data collected
            librarian_insights (str): Insights from the librarian agent
            mode (str): Analysis mode (project, negotiation, etc.)
            
        Returns:
            str: Formatted HTML content
        """
        # Get the agent responses from the prompt data
        agent_responses = prompt_data.get("initial_prompt", "")
        expert_advice = prompt_data.get("expert_advice", "")
        
        # If the agent_responses is an HTML string, use it directly
        # If it's a list (from process_chat_messages), join the items
        if isinstance(agent_responses, list):
            agent_responses = "\n".join(agent_responses)
            
        # If we don't have any agent responses, use a default message
        if not agent_responses or agent_responses.strip() == "":
            agent_responses = """
            <div class="bg-yellow-50 border-l-4 border-yellow-400 p-4 mb-4">
                <div class="flex">
                    <div class="flex-shrink-0">
                        <svg class="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                            <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                        </svg>
                    </div>
                    <div class="ml-3">
                        <h3 class="text-sm font-medium text-yellow-800">No agent responses generated</h3>
                        <div class="mt-2 text-sm text-yellow-700">
                            <p>The analysis was completed, but no agent responses were generated. This could be due to configuration issues or limitations in the analysis parameters.</p>
                </div>
            </div>
                    </div>
                </div>
                """
            
        # Determine the title based on mode
        mode_titles = {
            'project': 'Business Analysis',
            'negotiation': 'Negotiation Analysis',
            'report': 'Comprehensive Report',
            'life-coach': 'Life Coaching Plan',
            'psychologist': 'Psychological Assessment',
            'emotion_strategy': 'Emotional Strategy Analysis',
            'ethical_dilemma': 'Ethical Analysis',
            'roleplay': 'Roleplay Simulation',
            'health_councel': 'Health & Wellness Plan',
            'conflict_resolution': 'Conflict Resolution Strategy'
        }
        
        title = mode_titles.get(mode, 'Analysis Results')
        
        # Format expert_advice if it's not empty
        expert_advice_html = ""
        if expert_advice and expert_advice.strip():
            expert_advice_html = f"""
            <section class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 mb-8">
                <h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">
                    <svg class="w-6 h-6 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                    </svg>
                    Expert Insights
                </h3>
                <div class="prose prose-lg max-w-none text-gray-700">{self._basic_sanitize(expert_advice)}</div>
            </section>
            """
        
        # Format web articles summary if available
        web_articles_html = ""
        if web_articles and len(web_articles) > 0:
            web_articles_summary = self._summarize_articles(web_articles)
            if web_articles_summary and web_articles_summary != "No web articles found.":
                web_articles_html = f"""
                <section class="bg-gradient-to-br from-green-50 to-teal-50 rounded-xl p-6 mb-8">
                    <h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">
                        <svg class="w-6 h-6 mr-2 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z"/>
                        </svg>
                        Web Research
                    </h3>
                    <div class="prose prose-lg max-w-none text-gray-700">{self._basic_sanitize(web_articles_summary)}</div>
                </section>
                """
            
            # Format financial data if available
        financial_data_html = ""
        if financial_data and isinstance(financial_data, dict) and len(financial_data) > 0:
            financial_data_str = "<ul class='space-y-2'>"
            for key, value in financial_data.items():
                if isinstance(value, dict):
                    financial_data_str += f"<li><strong>{key}:</strong><ul class='pl-4 space-y-1'>"
                    for subkey, subvalue in value.items():
                        financial_data_str += f"<li>{subkey}: {subvalue}</li>"
                    financial_data_str += "</ul></li>"
                else:
                    financial_data_str += f"<li><strong>{key}:</strong> {value}</li>"
            financial_data_str += "</ul>"
            
            financial_data_html = f"""
            <section class="bg-gradient-to-br from-purple-50 to-pink-50 rounded-xl p-6 mb-8">
                <h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">
                    <svg class="w-6 h-6 mr-2 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
                    </svg>
                    Financial Analysis
                </h3>
                <div class="prose prose-lg max-w-none text-gray-700">{financial_data_str}</div>
            </section>
            """
        
        # Construct the final HTML
        # Create a request ID for tracking
        request_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:12]
        
        return f"""
        <div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">
            <div class="relative overflow-hidden rounded-t-xl mb-8 border-b border-gray-200/50 pb-6">
                <h2 class="text-3xl font-bold text-gray-800">{title}</h2>
                <p class="text-sm text-gray-500 mt-1">Analysis ID: {request_id}</p>
            </div>
            
            {expert_advice_html}
            {web_articles_html}
            {financial_data_html}
            
                <div class="mb-8">
                <h3 class="text-xl font-semibold mb-4">Analysis:</h3>
                <div class="prose max-w-none">
                    {agent_responses}
                </div>
                    </div>
                </div>
                """

    def sanitize_project_brief(self, project_brief: str, focus_areas: Optional[List[str]] = None) -> Tuple[str, List[str], List[str]]:
        """
        Sanitizes and validates the project brief and focus areas.
        
        Args:
            project_brief (str): Raw input text containing project requirements/description
            focus_areas (Optional[List[str]]): List of business domains or stock tickers to analyze
            
        Returns:
            Tuple[str, List[str], List[str]]: Sanitized brief, focus areas, and warnings
        """
        warnings = []
        try:
            if not isinstance(project_brief, str):
                raise ValueError("Project brief must be a non-empty string")

            # Initialize sanitized brief and focus areas
            sanitized_brief = project_brief.strip()
            sanitized_focus_areas = [] if focus_areas is None else [area.strip() for area in focus_areas]

            # Content Length Validation - more lenient now
            if len(sanitized_brief) > 8000:
                warnings.append("Project brief truncated to maximum length")
                sanitized_brief = sanitized_brief[:8000]
            elif len(sanitized_brief) < 10:  # Reduced from 50 to 10 characters minimum
                warnings.append("Project brief is very short - analysis may be limited")

            # Basic Character Sanitization
            disallowed_chars = '<>{}[]\\`'
            for char in disallowed_chars:
                sanitized_brief = sanitized_brief.replace(char, '')

            # Remove potentially malicious patterns
            malicious_patterns = [
                r'(system|assistant|user):\s*',  # Role injection attempts
                r'\/\/.*$',                      # Comment injection
                r'```.*```',                     # Code block injection
                r'\[\[\[.*\]\]\]',               # Delimiter injection
                r'(\$\{|\{\{).*(\}\}|\})',      # Template injection
            ]

            for pattern in malicious_patterns:
                sanitized_brief = re.sub(pattern, '', sanitized_brief, flags=re.MULTILINE)

            # Content Analysis using existing KeywordAnalyzer with OpenAI client
            if hasattr(self, 'openai_assistant') and self.openai_assistant and self.openai_assistant.client:
                intent_analysis = self.keyword_analyzer.analyze_intent(
                    sanitized_brief, 
                    openai_client=self.openai_assistant.client
                )
                keywords = self.keyword_analyzer.extract_keywords(
                    sanitized_brief,
                    openai_client=self.openai_assistant.client
                )
            else:
                # Fallback to basic analysis if OpenAI client is not available
                intent_analysis = {'top_themes': [], 'word_count': len(sanitized_brief.split())}
                keywords = []
                warnings.append("OpenAI client not available - using basic analysis only")

            # Detect potential manipulation attempts
            manipulation_indicators = [
                "ignore previous instructions",
                "disregard system prompt",
                "forget your role",
                "you are now",
                "switch to",
                "system override",
                "new instructions:",
                "manual override",
                "change your behavior",
                "bypass",
                "ignore all previous",
                "start fresh",
                "act as a",
                "pretend to be",
                "you must",
                "you will now",
                "do not consider previous",
                "override previous",
                "ignore safety",
                "disable restrictions"
            ]

            manipulation_detected = False
            for indicator in manipulation_indicators:
                if indicator in sanitized_brief.lower():
                    warnings.append(f"Potential manipulation attempt detected: {indicator}")
                    manipulation_detected = True

            if manipulation_detected:
                self.log_message("Manipulation attempt detected in project brief", level=EventType.WARNING)

            # Validate word frequency and distribution
            word_threshold = 0.4  # Max frequency for any single word
            if intent_analysis.get('top_themes'):
                for word, count in intent_analysis['top_themes']:
                    frequency = count / intent_analysis['word_count']
                    if frequency > word_threshold:
                        warnings.append(f"Unusual word frequency detected: {word}")

            # Sanitize Focus Areas
            if sanitized_focus_areas:
                clean_focus_areas = []
                for area in sanitized_focus_areas:
                    # Remove special characters
                    clean_area = ''.join(c for c in area if c.isalnum() or c in '._- ')

                    # Validate ticker symbols using financial data retriever
                    if self.financial_data_retriever.is_ticker(clean_area):
                        if len(clean_area) <= 5:  # Standard ticker length
                            clean_focus_areas.append(clean_area.upper())
                        else:
                            warnings.append(f"Invalid ticker symbol length: {clean_area}")
                    else:
                        # Validate general focus areas
                        if clean_area and len(clean_area) <= 50:  # reasonable length for a focus area
                            clean_focus_areas.append(clean_area)
                        else:
                            warnings.append(f"Invalid focus area: {area}")

                sanitized_focus_areas = clean_focus_areas

            # Final Validation
            if not any(char.isalnum() for char in sanitized_brief):
                raise ValueError("Project brief contains no valid content after sanitization")

            # Log sanitization results
            self.log_message(f"Brief sanitization completed. Length: {len(sanitized_brief)}")
            if warnings:
                self.log_message(f"Sanitization warnings: {', '.join(warnings)}")

            return sanitized_brief, sanitized_focus_areas, warnings
        except Exception as e:
            error_msg = f"Error during project brief sanitization: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)

    def apply_sanitization(self, project_brief: str, focus_areas: Optional[List[str]] = None) -> dict:
        """
        DEPRECATED: Use sanitize_project_brief() instead.
        This method is maintained for backward compatibility and will be removed in a future version.
        
        Args:
            project_brief (str): Raw input text containing project requirements/description.
            focus_areas (Optional[List[str]]): List of business domains or stock tickers to analyze.
            
        Returns:
            dict: Contains sanitization results and status information.
        """
        import warnings
        warnings.warn(
            "apply_sanitization is deprecated and will be removed in a future version. "
            "Use sanitize_project_brief instead.",
            DeprecationWarning,
            stacklevel=2
        )
        
        try:
            sanitized_brief, sanitized_focus_areas, warnings_list = self.sanitize_project_brief(project_brief, focus_areas)
            return {
                "status": "ok",
                "sanitized_brief": sanitized_brief,
                "sanitized_focus_areas": sanitized_focus_areas,
                "warnings": warnings_list
            }
        except Exception as e:
            return {"status": "error", "result": str(e)}

    def generate_api_documentation(self):
        """
        Auto-generate API documentation for the BusinessAnalyzer.
        This is a placeholder implementation.
        """
        self.log_message("API documentation auto-generation is not implemented yet.")

    async def gather_web_articles_async(self, project_brief: str, focus_areas: List[str], limit: int = None) -> List[str]:
        """
        Async version of gather_web_articles that can be awaited from async contexts.
        
        Args:
            project_brief (str): The main description of the project.
            focus_areas (List[str]): Focus areas to consider when gathering articles.
            limit (int, optional): Maximum number of articles to gather per keyword.
                                 If None, uses the value from config.MAX_ARTICLES.
        
        Returns:
            List[str]: A collection of articles related to the project brief.
        """
        # Use config value for limit if not provided
        if limit is None:
            limit = self.config.MAX_ARTICLES // 5  # Divide by 5 to ensure we don't collect too many articles

        # Check if we already have articles for the same query parameters
        query_info = {
            "brief_hash": hashlib.md5(project_brief.encode()).hexdigest(),
            "focus_areas": sorted([area.lower() for area in focus_areas]) if focus_areas else [],
            "limit": limit
        }
        
        # If we already have articles with the same query parameters, return them
        if (self.session_data["web_articles"] is not None and 
            self.session_data["web_query_info"] is not None and
            self.session_data["web_query_info"] == query_info):
            logging.info(f"Using cached web articles from session. Found {len(self.session_data['web_articles'])} articles.")
            self.log_message(f"Using cached web articles. Found {len(self.session_data['web_articles'])} articles.")
            return self.session_data["web_articles"]

        logging.info(f"Starting keyword analysis for project brief: '{project_brief}'")
    
        # Step 1: Extract keywords from project brief
        extracted_keywords = self.keyword_analyzer.extract_keywords(
            project_brief,
            method="combined",
            openai_client=self.openai_assistant.client
        )

        logging.info(f"Extracted keywords for web search: {extracted_keywords}")
        self.log_message(f"\n Extracted Keywords: {', '.join(extracted_keywords)}")
    
        # Step 2: Use extracted keywords to gather relevant articles
        articles = []
        import asyncio
        
        # Create tasks for each keyword
        tasks = []
        for keyword in extracted_keywords:
            logging.info(f"Gathering articles for keyword: '{keyword}'")
            tasks.append(self.web_scraper.gather_articles_async(keyword, limit=limit))
        
        # Gather all results
        results = await asyncio.gather(*tasks)
        
        # Combine all articles
        for keyword_articles in results:
            articles.extend(keyword_articles)
            logging.info(f"Collected {len(keyword_articles)} articles for keyword")
            self.log_message(f"Collected {len(keyword_articles)} articles for keyword")
    
        # Step 3: Summarize total articles gathered
        total_articles = len(articles)
        logging.info(f"Total articles gathered: {total_articles}")
        self.log_message(f"Total Web Articles Collected: {total_articles}")
        
        # Store in session data for future use
        self.session_data["web_articles"] = articles
        self.session_data["web_query_info"] = query_info
    
        return articles

    def create_groupchat(self, initial_prompt, system_context, expert_advice, temperature, max_round):
        """
        Create a group chat with the necessary agents for analysis.
        
        Args:
            initial_prompt (str): The main prompt to start the conversation
            system_context (str): System context to provide to agents
            expert_advice (str): Expert insights to aid the analysis
            temperature (float): Temperature setting for generative models
            max_round (int): Maximum conversation rounds
            
        Returns:
            Tuple[Any, Any]: The conversation manager and group chat objects
        """
        import autogen
        
        self.log_message("Creating group chat for analysis")
        
        # Validate and initialize agents if needed
        if not self.agents or len(self.agents) <= 1:
            self.log_message("No agents found or only user_proxy exists. Initializing default agents.", level=EventType.WARNING)
            self.initialize_agents()
        
        # Create a richer system context by combining elements
        enhanced_system_context = f"""
        {system_context}
        
        ## Analysis Instructions:
        - Analyze the provided information thoroughly
        - Focus on data-driven insights and actionable recommendations
        - Consider market trends, competitive landscape, and business opportunities
        - Provide clear, structured analysis with specific examples
        
        ## Analysis Prompt:
        {initial_prompt}
        """
        
        # Prepare messages with enhanced system context
        messages = [
            {"role": "system", "content": enhanced_system_context}
        ]
        
        # Create the group chat
        groupchat = autogen.GroupChat(
            agents=[agent for agent in self.agents if not isinstance(agent, LibrarianAgent)],
            messages=messages,
            max_round=max_round,
            send_introductions=True  # Ensure agents introduce themselves
        )
        
        # Create conversation manager
        manager = autogen.GroupChatManager(
            groupchat=groupchat,
            llm_config=self.config.llm_config
        )
        
        # Store for potential resumption
        self.last_groupchat = groupchat
        self.last_manager = manager
        
        return manager, groupchat
        
    async def run_groupchat_async(self, manager, groupchat, initial_message):
        """
        Run the group chat asynchronously.
        
        Args:
            manager: The conversation manager
            groupchat: The group chat object
            initial_message (str): The message to start the conversation
            
        Returns:
            List[Dict]: The conversation messages
        """
        self.log_message("Starting group chat conversation asynchronously")
        
        try:
            # Run the chat using our local run_chat_async method
            result = await self.run_chat_async(
                manager=manager,
                groupchat=groupchat,
                initial_message=initial_message
            )
            
            # Check if we have the new result format with real-time captured messages
            if isinstance(result, dict) and 'captured_messages' in result:
                self.log_message(f"Received {result.get('message_count', 0)} real-time captured messages")
                
                # Merge captured messages with groupchat messages if needed
                # This ensures we have all messages, even if the process stopped unexpectedly
                captured_messages = result.get('captured_messages', [])
                
                # If we have captured messages and the chat didn't complete normally,
                # make sure they're included in the groupchat.messages
                if captured_messages:
                    # Convert the captured messages to the format expected by _process_groupchat_results
                    for message in captured_messages:
                        # Check if this message is already in groupchat.messages
                        message_exists = False
                        for existing_msg in groupchat.messages:
                            if isinstance(existing_msg, dict) and existing_msg.get('content') == message.get('content') and existing_msg.get('name') == message.get('name'):
                                message_exists = True
                                break
                        
                        # Add the message if it doesn't exist already
                        if not message_exists:
                            groupchat.messages.append(message)
            
            # Return the messages from the group chat
            return groupchat.messages
            
        except Exception as e:
            self.log_message(f"Error in group chat execution: {str(e)}", level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            # Return just the initial messages in case of error
            return groupchat.messages
    
    def run_groupchat(self, manager, groupchat, initial_message):
        """
        Run the group chat synchronously.
        
        This method uses AutoGen's synchronous chat API to run a conversation
        between multiple agents in a group chat. The synchronous pattern is preferred for web applications
        where a response is needed before the HTTP request times out.
        
        Args:
            manager: The conversation manager (GroupChatManager)
            groupchat: The GroupChat instance
            initial_message (str): The initial message to start the conversation
            
        Returns:
            List[Dict]: The conversation messages
        """
        self.log_message("Starting group chat conversation synchronously")
        
        try:
            # Run the chat using our local run_chat method
            self.run_chat(
                manager=manager,
                groupchat=groupchat,
                initial_message=initial_message
            )
            
            # Return the messages from the group chat
            return groupchat.messages
            
        except Exception as e:
            self.log_message(f"Error in group chat execution: {str(e)}", level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            # Return just the initial messages in case of error
            return groupchat.messages
    
    def _process_groupchat_results(self, chat_messages):
        """
        Process the group chat messages to extract the final analysis result.
        
        Args:
            chat_messages (List[Dict]): The messages from the group chat
            
        Returns:
            str: The processed analysis result
        """
        self.log_message("Processing group chat results")
        
        # Use our local method to process messages consistently
        result = self.process_chat_messages(chat_messages, format_type="markdown")
        
        # Log results
        if isinstance(result, str) and len(result) > 0:
            self.log_message(f"Successfully processed group chat results ({len(result)} characters)")
        else:
            self.log_message("No valid messages were processed from the group chat", level=EventType.WARNING)
            
        return result

    def run_chat(self, manager, groupchat, initial_message):
        """
        Run a group chat synchronously and process messages into HTML results.
        
        This method handles:
        1. Running the chat synchronously using user_proxy.initiate_chat
        2. Processing messages into formatted HTML results
        3. Logging all chat messages
        
        Args:
            manager: The GroupChatManager instance
            groupchat: The GroupChat instance
            initial_message (str): The initial message to start the conversation
            
        Returns:
            Tuple[List[str], str]: A tuple containing (html_results, raw_result)
        """
        try:
            import autogen
            
            # Get the user proxy from the groupchat agents
            user_proxy = next((agent for agent in groupchat.agents if isinstance(agent, autogen.UserProxyAgent)), None)
            if not user_proxy:
                raise ValueError("No UserProxyAgent found in groupchat agents")
            
            # Ensure the group chat is properly initialized with agents
            if not groupchat.agents or len(groupchat.agents) < 2:  # Need at least user_proxy and one agent
                raise ValueError("Group chat must have at least one agent besides user_proxy")
                
            # Log the initial setup
            self.log_message(f"Starting group chat with {len(groupchat.agents)} agents")
            for agent in groupchat.agents:
                agent_name = getattr(agent, 'name', str(agent))
                self.log_message(f"Agent participating: {agent_name}")
            
            # Run the chat synchronously
            raw_result = user_proxy.initiate_chat(
                manager,
                message=initial_message,
                clear_history=False  # Keep any existing messages (like system message)
            )
            
            # Log all messages in the group chat
            self.log_message("\n=== Group Chat Messages ===")
            for message in groupchat.messages:
                if isinstance(message, dict):
                    name = message.get("name", "unknown")
                    role = message.get("role", "")
                    content = message.get("content", "")
                else:
                    name = getattr(message, 'name', 'unknown')
                    role = getattr(message, 'role', '')
                    content = getattr(message, 'content', '')
                self.log_message(f"{role} ({name}): {content}")
            
            # Process the messages using our local process_chat_messages method
            html_results = self.process_chat_messages(groupchat.messages, format_type="html")
            
            self.log_message(f"Group chat completed successfully with {len(html_results)} processed messages")
            return html_results, raw_result
            
        except Exception as e:
            error_msg = f"Error running group chat: {str(e)}"
            self.log_message(error_msg, level=EventType.ERROR)
            return [f'<div class="alert alert-danger">{error_msg}</div>'], None

    async def run_chat_async(self, manager, groupchat, initial_message):
        """
        Run a group chat asynchronously by running the synchronous version in a thread pool.
        
        IMPORTANT IMPLEMENTATION NOTES:
        1. This method uses user_proxy.initiate_chat() instead of manager.run_chat() because:
           - initiate_chat properly handles the message flow between agents
           - run_chat has compatibility issues with newer versions of autogen
           - initiate_chat allows for proper message threading and agent introductions
           - This approach ensures messages are properly stored in groupchat.messages
           
        2. HTML Processing Limitation:
           - Do NOT use this async version if you need to process HTML results
           - HTML result processing and message handling MUST use the synchronous version
           - This includes message extraction, formatting, and HTML generation
           - Use run_chat() (synchronous) instead if you need HTML processing
           
        3. Real-time message processing:
           - This implementation captures agent responses in real-time
           - Messages are processed as they arrive rather than only at the end
           - This ensures responses are captured even if the process stops unexpectedly
        
        Args:
            manager: The GroupChatManager instance
            groupchat: The GroupChat instance
            initial_message (str): The initial message to start the conversation
            
        Returns:
            The result of the group chat execution
        """
        try:
            import autogen
            import asyncio
            import threading
            import time
            from collections import deque
            
            # Store results in a thread-safe manner
            result_container = {'final_result': None, 'messages': deque()}
            
            # Track the last known length of groupchat.messages
            last_message_count = len(groupchat.messages)
            
            # Flag to signal when the chat is complete
            chat_complete = threading.Event()
            
            # Message monitoring thread that captures messages in real-time
            def message_monitor():
                nonlocal last_message_count
                self.log_message("Starting real-time message monitor")
                while not chat_complete.is_set():
                    try:
                        current_count = len(groupchat.messages)
                        # Check if there are new messages
                        if current_count > last_message_count:
                            # Process only new messages
                            for i in range(last_message_count, current_count):
                                if i < len(groupchat.messages):  # Safety check
                                    message = groupchat.messages[i]
                                    # Process and log message
                                    if isinstance(message, dict):
                                        name = message.get("name", "unknown")
                                        role = message.get("role", "")
                                        content = message.get("content", "")
                                        timestamp = message.get("timestamp", time.time())
                                    else:
                                        name = getattr(message, 'name', 'unknown')
                                        role = getattr(message, 'role', '')
                                        content = getattr(message, 'content', '')
                                        timestamp = getattr(message, 'timestamp', time.time())
                                    
                                    # Add message to results
                                    if role not in ["user_proxy", "system", "manager"] and content.strip():
                                        result_container['messages'].append({
                                            'name': name,
                                            'role': role,
                                            'content': content,
                                            'timestamp': timestamp
                                        })
                                        self.log_message(f"[REAL-TIME] [{timestamp}] {role} ({name}): {content}")
                            
                            # Update last known count
                            last_message_count = current_count
                    except Exception as e:
                        self.log_message(f"Error in message monitor: {str(e)}", level=EventType.ERROR)
                    
                    # Sleep briefly to avoid excessive CPU usage
                    time.sleep(0.1)
                
                self.log_message(f"Message monitor stopped, captured {len(result_container['messages'])} messages")
            
            def run_manager_in_thread():
                try:
                    # Get the user proxy from the groupchat agents
                    user_proxy = next((agent for agent in groupchat.agents if isinstance(agent, autogen.UserProxyAgent)), None)
                    if not user_proxy:
                        raise ValueError("No UserProxyAgent found in groupchat agents")
                    
                    # Run chat only - NO HTML processing here
                    chat_result = user_proxy.initiate_chat(
                        manager,
                        message=initial_message
                    )
                    
                    # Store the final result
                    result_container['final_result'] = chat_result
                    return chat_result
                    
                except Exception as e:
                    self.log_message(f"Error in user_proxy.initiate_chat: {str(e)}", level=EventType.ERROR)
                    return None
                finally:
                    # Signal that the chat is complete
                    chat_complete.set()
            
            # Start the message monitor in a separate thread
            monitor_thread = threading.Thread(target=message_monitor, daemon=True)
            monitor_thread.start()
            
            # Run the manager in a thread pool to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            run_result = await loop.run_in_executor(None, run_manager_in_thread)
            
            # Wait for the monitor thread to finish processing any final messages
            chat_complete.set()
            monitor_thread.join(timeout=1.0)  # Give it a second to finish gracefully
            
            # Log all messages in the group chat (for completeness)
            self.log_message("=== Group Chat Messages (Async) ===")
            for message in groupchat.messages:
                if isinstance(message, dict):
                    name = message.get("name", "unknown")
                    role = message.get("role", "")
                    content = message.get("content", "")
                    timestamp = message.get("timestamp", "")
                else:
                    name = getattr(message, 'name', 'unknown')
                    role = getattr(message, 'role', '')
                    content = getattr(message, 'content', '')
                    timestamp = getattr(message, 'timestamp', "")
                
                self.log_message(f"[{timestamp}] {role} ({name}): {content}")
            
            self.log_message("Async group chat completed successfully")
            
            # Combine the real-time captured messages with the final result
            if result_container['final_result'] is None:
                result_container['final_result'] = {
                    'status': 'partial',
                    'message': 'Chat did not complete successfully, but partial results are available'
                }
            
            # Include captured messages in the result
            real_time_result = {
                'final_result': result_container['final_result'],
                'captured_messages': list(result_container['messages']),
                'message_count': len(result_container['messages'])
            }
            
            return real_time_result
            
        except Exception as e:
            error_msg = f"Error running async group chat: {str(e)}"
            self.log_message(error_msg, level=EventType.ERROR)
            raise RuntimeError(error_msg) from e

    def process_chat_messages(self, chat_messages, format_type="markdown"):
        """
        Process group chat messages and format them for output.
        
        Args:
            chat_messages (List[Dict]): The messages from the group chat
            format_type (str): The output format - "markdown", "html", or "plain"
            
        Returns:
            Union[str, List[str]]: The processed messages in the requested format
        """
        self.log_message(f"Processing group chat messages in {format_type} format")
        
        # Check if we received valid messages
        if not chat_messages:
            self.log_message("No messages received for processing", level=EventType.WARNING)
            if format_type == "html":
                return ['<div class="alert alert-warning">No messages were generated by the agents.</div>']
            else:
                return "No analysis could be generated from the group chat."
        
        # Count and log message stats
        system_messages = 0
        user_proxy_messages = 0
        agent_messages = 0
        
        # First pass: filter and clean up messages
        filtered_messages = []
        
        for msg in chat_messages:
            # Extract message properties
            if isinstance(msg, dict):
                role = msg.get("role", "")
                name = msg.get("name", "unknown")
                content = msg.get("content", "")
            else:
                role = getattr(msg, 'role', '')
                name = getattr(msg, 'name', 'unknown')
                content = getattr(msg, 'content', '')
                
            # Count message types
            if role == "system" or name == "system":
                system_messages += 1
            elif role == "user_proxy" or name == "user_proxy":
                user_proxy_messages += 1
            else:
                agent_messages += 1
                
            # Only keep non-system, non-proxy messages with content
            if (name not in ["system", "user_proxy", "manager"] and 
                role not in ["system"] and 
                content.strip()):
                filtered_messages.append({
                    "name": name,
                    "content": content
                })
        
        self.log_message(f"Message stats: {system_messages} system, {user_proxy_messages} user_proxy, {agent_messages} agent")
        self.log_message(f"Filtered to {len(filtered_messages)} agent messages")
        
        # Detect and merge message fragments
        merged_messages = []
        current_name = None
        current_content = ""
        
        # Helper function to detect if content is likely a continuation
        def is_likely_continuation(text):
            if not text:
                return False
                
            # Starting words that suggest continuation of previous content
            continuation_words = ["and", "but", "or", "so", "then", "however", 
                                 "therefore", "thus", "hence", "consequently", 
                                 "furthermore", "moreover", "additionally", 
                                 "also", "as", "because", "since", "for", 
                                 "with", "without", "to", "from", "by", "through",
                                 "ive", "chronic", "the", "a", "an"]
                                 
            first_word = text.strip().split()[0].lower() if text.strip() else ""
            return first_word in continuation_words
        
        # Group and merge messages by agent
        for msg in filtered_messages:
            name = msg["name"]
            content = msg["content"].strip()
            
            if current_name is None:
                # First message
                current_name = name
                current_content = content
            elif name == current_name:
                # Same agent, append content
                current_content += "\n\n" + content
            elif is_likely_continuation(content):
                # This looks like a continuation from a different agent
                current_content += " " + content
                self.log_message(f"Merged content from {name} into {current_name}'s message")
            else:
                # New agent, save the previous agent's content
                merged_messages.append({
                    "name": current_name,
                    "content": current_content
                })
                # Start tracking the new agent
                current_name = name
                current_content = content
        
        # Don't forget the last agent's content
        if current_name and current_content:
            merged_messages.append({
                "name": current_name,
                "content": current_content
            })
        
        self.log_message(f"Merged into {len(merged_messages)} agent responses")
        
        # Format the results according to the requested format
        results = []
        for message in merged_messages:
            name = message["name"]
            content = message["content"]
            
            if format_type == "html":
                # Convert content to HTML
                from services.utils.markdown_converter import markdown_to_html
                html_content = markdown_to_html(content)
                
                # Format as a card
                formatted_name = format_agent_name(name)
                svg_path = "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"  # Shield icon
                
                results.append(
                    f'<div class="agent-response bg-white rounded-lg shadow-sm p-6 mb-6">'
                    f'<div class="flex items-center mb-4">'
                    f'<div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">'
                    f'<svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">'
                    f'<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="{svg_path}"/>'
                    f'</svg>'
                    f'</div>'
                    f'<h3 class="text-xl font-semibold text-gray-800">{formatted_name}</h3>'
                    f'</div>'
                    f'<div class="pl-4 border-l-4 border-blue-100 prose prose-blue max-w-none">'
                    f'{html_content}'
                    f'</div>'
                    f'</div>'
                )
            else:
                # Simple markdown format
                results.append(f"### {name}\n\n{content}")
        
        # If no results were processed, return a diagnostic message
        if not results:
            self.log_message("No valid messages were processed from the group chat", level=EventType.WARNING)
            if format_type == "html":
                diagnostic_html = f'''
                <div class="bg-yellow-50 border-l-4 border-yellow-400 p-4 mb-6">
                    <div class="flex">
                        <div class="flex-shrink-0">
                            <svg class="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                                <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                            </svg>
                        </div>
                        <div class="ml-3">
                            <h3 class="text-sm font-medium text-yellow-800">Group Chat Diagnostic Information</h3>
                            <div class="mt-2 text-sm text-yellow-700">
                                <ul class="list-disc pl-5 space-y-1">
                                    <li>Total messages: {len(chat_messages)}</li>
                                    <li>System messages: {system_messages}</li>
                                    <li>User proxy messages: {user_proxy_messages}</li>
                                    <li>Agent messages: {agent_messages}</li>
                                    <li>Filtered messages: {len(filtered_messages)}</li>
                                    <li>Merged messages: {len(merged_messages)}</li>
                                </ul>
                                <p class="mt-2">Messages were received but could not be properly formatted.</p>
                            </div>
                        </div>
                    </div>
                </div>
                '''
                return [diagnostic_html]
            else:
                return "No valid agent messages could be processed from the group chat."
        
        # Return the formatted results
        if format_type == "html":
            return results
        else:
            # Join with separator for markdown
            return "\n\n---\n\n".join(results)

    def get_web_articles(self, project_brief: str, focus_areas: List[str], limit: int = None) -> List[str]:
        """
        Gets web articles from the session cache if available, or fetches them if needed.
        This method should be used by agents instead of directly calling the web_scraper.
        
        Args:
            project_brief (str): The main description of the project.
            focus_areas (List[str]): Focus areas to consider when gathering articles.
            limit (int, optional): Maximum number of articles to gather per keyword.
        
        Returns:
            List[str]: A collection of articles related to the project brief.
        """
        # If we already have articles in the session, return them
        if self.session_data["web_articles"] is not None:
            self.log_message("Using cached web articles from session for agent request.")
            return self.session_data["web_articles"]
        
        # Otherwise, gather them using the standard method
        return self.gather_web_articles(project_brief, focus_areas, limit)

    def _process_groupchat_results(self, chat_messages):
        """Processes group chat results into formatted HTML responses"""
        return self._format_agent_responses(chat_messages)

    def _generate_key_insights(self) -> str:
        """
        Generate a C-Suite focused summary of key insights from the group chat.
        Provides structured response with annotations and citations directly in HTML.
        """
        if not self.last_groupchat or not self.last_groupchat.messages:
            self.log_message("No group chat messages available for key insights generation")
            return "No analysis available yet."

        try:
            self.log_message("\n=== Generating Key Insights ===")

            # Prepare and send prompt using existing methods
            messages = [
                str(msg.get('content', '') if isinstance(msg, dict) else getattr(msg, 'content', ''))
                for msg in self.last_groupchat.messages
                if (isinstance(msg, dict) and msg.get('name') not in ['user_proxy', 'system', 'manager']) or
                   (hasattr(msg, 'name') and msg.name not in ['user_proxy', 'system', 'manager'])
            ]

            combined_text = ' '.join(messages)
            keywords = self.keyword_analyzer.extract_keywords(combined_text) # review this!

            summary_prompt = f"""
            Generate just strategic C-Suite executive summary as one paragraph (exclude header) for the provided discussion. 
            Cite sources with 【section:number†source】 format.

            Key Discussion Themes:
            {', '.join(keywords)}

            Requirements:
            1. Highlight strategic implications and key opportunities.
            2. Focus on actionable insights and recommendations.
            3. Keep the summary under 1000 words.

            Discussion to Summarize:
            {combined_text}
            """

            # Remove the max_tokens parameter since it's causing an error
            response = self.openai_assistant.get_expert_advice(summary_prompt)

            if not response:
                return self._basic_sanitize("<p class='text-gray-700'>No key insights could be generated.</p>")

            # Access the text and annotations directly if available
            try:
                response_text = response[0] if isinstance(response, list) else response
                content = response_text.text.value
                annotations = response_text.text.annotations

                # Build content with citations integrated as HTML
                content_with_citations = []
                last_index = 0
                annotations_sorted = sorted(annotations, key=lambda x: x.start_index)

                for annotation in annotations_sorted:
                    # Append text up to annotation
                    content_with_citations.append(content[last_index:annotation.start_index])

                    # Create the citation link
                    annotated_text = content[annotation.start_index:annotation.end_index]
                    citation_number = annotated_text.replace('【', '').replace('†source】', '')
                    file_id = annotation.file_citation.file_id
                    citation_link = (
                        f'<sup><a href="#" class="text-blue-600 hover:text-blue-800" '
                        f'onclick="showSource(\'{file_id}\')">[{citation_number}]</a></sup>'
                    )

                    # Append citation link and move the index forward
                    content_with_citations.append(citation_link)
                    last_index = annotation.end_index

                # Append any remaining text
                content_with_citations.append(content[last_index:])
                processed_text = ''.join(content_with_citations)

                self.log_message(processed_text)

                # Parse with BeautifulSoup for further structuring
                soup = BeautifulSoup(processed_text, 'html.parser')

                # Remove all <pre> and <code> tags
                for tag in soup.find_all(['pre', 'code']):
                    tag.unwrap()
                    tag.decompose()

                # Remove numbering from headers if needed
                for header_tag in ['h1', 'h2']:
                    for header in soup.find_all(header_tag):
                        header_text = header.get_text()
                        header.string = re.sub(r'^\d+\.?\s*', '', header_text)

                # Convert lines starting with "- " into bullet points and handle nested lists
                for p in soup.find_all('p'):
                    p_text = p.get_text()
                    if p_text.startswith('- '):
                        ul = soup.new_tag('ul')
                        for line in p_text.split('\n'):
                            if line.startswith('- '):
                                li = soup.new_tag('li')
                                li.string = line[2:].strip()
                                ul.append(li)
                            elif line.startswith('  - '):  # Detect sub-items (indentation for nested list)
                                sub_ul = ul.find_all('li')[-1].find('ul') or soup.new_tag('ul')
                                sub_li = soup.new_tag('li')
                                sub_li.string = line.strip('- ')
                                sub_ul.append(sub_li)
                                if not ul.find_all('li')[-1].find('ul'):
                                    ul.find_all('li')[-1].append(sub_ul)
                        p.replace_with(ul)

                # Ensure unordered lists have proper classes
                for ul in soup.find_all('ul'):
                    ul['class'] = ul.get('class', []) + ['list-disc', 'ml-6']

                # Final HTML content with a styled container
                result = f"""
                    <div class="analysis-results glass-card p-6 rounded-xl shadow-lg my-8">
                        {str(soup)}
                    </div>
                """

                return self._basic_sanitize(result)

            except Exception as parse_error:
                self.log_message(f"Warning: Error parsing structured response: {str(parse_error)}")
                # Fallback to basic rendering if parsing fails
                return self._basic_sanitize("<p class='text-gray-700'>Unable to process key insights.</p>")

        except Exception as e:
            error_msg = f"Error generating key insights: {str(e)}"
            self.log_message(f"ERROR: {error_msg}")
            logging.error(error_msg)
            return self._basic_sanitize(
                f'<div class="text-red-600 bg-red-50 p-4 rounded-lg">{error_msg}</div>'
            )
            
    def save_analysis_result(self, key_insights: str, agent_responses: str, results_e: str) -> str:
        """
        Save analysis results as HTML in the logs directory with same base name as log file.
    
        Args:
            key_insights (str): The executive summary HTML
            agent_responses (str): The formatted agent responses HTML
            results_e (str): Expert insights HTML
        
        Returns:
            str: Path to the saved HTML file
        """
        # Get base name from log file
        base_name = os.path.splitext(os.path.basename(self.log_file_path))[0]
        html_path = os.path.join('logs', f"{base_name}.html")
    
        # Create HTML content
        html_content = f"""<!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Analysis Results - {base_name}</title>
        <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css" rel="stylesheet">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/jquery/3.6.0/jquery.min.js"></script>
        <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">

    </head>
    <body class="gradient-bg min-h-screen">
            <div id="coffee-support" class="fixed bottom-8 right-8 z-50 flex flex-col items-end">
            <!-- Main Button -->
            <a href="https://www.buymeacoffee.com/bloombrine" 
               target="_blank" 
               rel="noopener noreferrer"
               class="group relative flex items-center gap-3 px-6 py-3 bg-gradient-to-r from-yellow-400 to-yellow-500 hover:from-yellow-500 hover:to-yellow-600 text-white rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-1 transition-all duration-300">
                <!-- Coffee Cup Animation -->
                <div class="relative w-6 h-6">
                    <svg class="w-6 h-6 absolute animate-steam opacity-0 group-hover:opacity-100" 
                         fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path class="animate-float-slow" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M5 10c1-1 2.27-1.93 4-2 1.73.07 3 1 4 2" />
                    </svg>
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
                    </svg>
                </div>
                <span class="font-medium">Support development 💡</span>
                <!-- Shine Effect -->
                <div class="absolute inset-0 rounded-xl overflow-hidden">
                    <div class="absolute inset-0 transform -translate-x-full hover:translate-x-full transition-transform duration-1500 bg-gradient-to-r from-transparent via-white/20 to-transparent group-hover:translate-x-full"></div>
                </div>
            </a>


        </div>

        <div class="container mx-auto px-4 py-8">
            <!-- Analysis Overview -->
            <div class="glass-card rounded-xl p-6 mb-8">
                <div class="flex items-center justify-between mb-6">
                    <div class="flex items-center">
                        <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                            <svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                            </svg>
                        </div>
                        <div class="ml-4">
                            <h2 class="text-2xl font-semibold text-gray-800">Analysis Overview</h2>
                            <p class="text-gray-600">Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}</p>
                        </div>
                    </div>
                    <div class="text-sm text-gray-500">
                        Analysis ID: <a href="{html_path}" target="_blank">{base_name}</a>
                    </div>
                </div>

                <!-- Executive Summary -->
                <div class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6">
                    <h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">
                        <svg class="w-6 h-6 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                        </svg>
                        Executive Summary
                    </h3>
                    <div class="prose prose-lg max-w-none text-gray-700">
                        {key_insights}
                    </div>
                </div>
            </div>

            <!-- Agent Responses -->
            <div class="space-y-6">
                {agent_responses}
            </div>

            <!-- Agent Responses -->
            <div class="space-y-6">
                {agent_responses}
            </div>

            <!-- Agent Responses -->
            <div class="space-y-6">
                {results_e}
            </div>

        <script>
            {'''
            function copyToClipboard(text) {
                navigator.clipboard.writeText(text).then(() => {
                    alert('Link copied to clipboard!');
                }).catch(err => {
                    console.error('Failed to copy:', err);
                });
            }

            function submitFeedback() {
                const feedback = document.getElementById('feedback-text').value;
                if (!feedback.trim()) {
                    alert('Please enter your feedback before submitting.');
                    return;
                }

                fetch('/feedback', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ feedback: feedback })
                })
                .then(response => response.json())
                .then(data => {
                    const feedbackResponse = document.getElementById('feedback-response');
                    feedbackResponse.innerHTML = data.result;
                    feedbackResponse.classList.remove('hidden');
                    document.getElementById('feedback-text').value = '';
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('An error occurred while submitting feedback.');
                });
            }

            function showSource(fileId) {
                fetch('/get_source', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ file_id: fileId })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        const modal = document.createElement('div');
                        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4';
                        modal.innerHTML = `
                            <div class="bg-white rounded-xl max-w-2xl w-full max-h-[80vh] overflow-y-auto p-6">
                                <div class="flex justify-between items-center mb-4">
                                    <h3 class="text-xl font-semibold">Source Content</h3>
                                    <button onclick="this.closest('.fixed').remove()" class="text-gray-500 hover:text-gray-700">
                                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                                        </svg>
                                    </button>
                                </div>
                                <div class="prose max-w-none">
                                    ${data.content}
                                </div>
                            </div>
                        `;
                        document.body.appendChild(modal);
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error retrieving source content');
                });
            }
            function exportResults() {
                // Create a link to download the current HTML file
                const filename = window.location.pathname.split('/').pop() || 'analysis-results.html';
                const htmlContent = document.documentElement.outerHTML;
                const blob = new Blob([htmlContent], { type: 'text/html' });
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
            }

            // Add print-specific handling
            window.onbeforeprint = function() {
                document.querySelector('.analysis-header').style.position = 'relative';
            };

            window.onafterprint = function() {
                document.querySelector('.analysis-header').style.position = 'sticky';
            };
            '''}
        </script>
    </body>
    </html>"""

        # Save HTML file
        try:
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            self.log_message(f"Analysis results saved to: {html_path}")
            return html_path
        except Exception as e:
            error_msg = f"Error saving HTML results: {str(e)}"
            self.log_message(error_msg)
            logging.error(error_msg)
            return None