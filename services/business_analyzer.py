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
import hashlib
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
        return "unknown"
        
    # Remove any special prefixes that might be added by AutoGen
    name = name.replace("_assistant", "")
    name = name.replace("_proxy", "")
    
    # Convert to lowercase and remove any non-alphanumeric characters
    name = ''.join(c for c in name.lower() if c.isalnum() or c == '_' or c == '-' or c == ' ')
    
    # Replace underscores with spaces and capitalize words
    name = ' '.join(word.capitalize() for word in name.replace('_', ' ').split())
    
    return name

class BusinessAnalyzer:
    """Handles multi-agent analysis using AutoGen"""

    def __init__(self, config: Config):
        """
        Initializes the BusinessAnalyzer with the given configuration.
        
        Args:
            config (Config): Configuration settings for the analyzer.
        """
        self.config = config
        self.agents = []
        # Initialize knowledge agents list
        self.knowledge_agents = []
        
        # Initialize event system and state manager
        self.event_system = EventSystem()
        self.state_manager = StateManager()
        
        # Set up logging
        self.log_file_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "logs",
            f"business_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        )
        
        self.log_message("BusinessAnalyzer initialized with EventSystem and StateManager")
        
        # Initialize prompt manager
        self.prompt_manager = PromptManager()
        self.log_message("PromptManager initialized for intelligent prompt optimization")

        # Set librarian as enabled by default if the flag doesn't exist
        if not hasattr(self.config, 'LIBRARIAN_ENABLED'):
            self.config.LIBRARIAN_ENABLED = True
            self.log_message("Setting LIBRARIAN_ENABLED to True by default")
            
        if self.config.LIBRARIAN_ENABLED:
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
                self.librarian.log_message = self.log_message
                self.log_message("LibrarianAgent initialized and added to agents")
            except Exception as e:
                self.log_message(f"Error creating LibrarianAgent: {str(e)}", level=EventType.ERROR)
                self.librarian = None
        else:
            self.librarian = None
            
        # Initialize other components
        self.openai_assistant = OpenAIAssistant(config)
        self.web_scraper = WebScraper(config=config)
        # Pass prompt_manager to KeywordAnalyzer
        self.keyword_analyzer = KeywordAnalyzer(prompt_manager=self.prompt_manager)
        
        # Create a progress tracker with the event system
        self.progress_tracker = self.event_system._instance.progress_tracker = ProgressMonitor(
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
        
        self.agents = [self.user_proxy]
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

    async def create_analysis_prompt(self, project_brief: str, focus_areas: List[str], mode: str = 'project') -> Dict[str, str]:
        """
        Creates the initial analysis prompt and system context for the multi-agent analysis.
        
        Args:
            project_brief (str): The main description of the project.
        
        Returns:
            Dict[str, str]: A dictionary containing the initial prompt and system context.
        """
        # Gather web data, financial data, and librarian insights concurrently
        web_articles = []
        expert_advice = ""
        
        try:
            # Run all data gathering tasks concurrently
            web_data_task = self._gather_web_data(project_brief, focus_areas) if self.config.WEB_SEARCH_ENABLED else []
            librarian_task = self._get_librarian_insights(project_brief, mode) if self.config.LIBRARIAN_ENABLED else ""
            
            # Gather results
            web_articles, expert_advice = await asyncio.gather(
                web_data_task,
                librarian_task
            )
            
        except Exception as e:
            logging.error(f"Error in concurrent data gathering: {str(e)}", exc_info=True)
            self.log_message(f"Error in data gathering: {str(e)}", EventType.ERROR)
            # Continue with empty results
            
        # Analyze keywords and intent
        keywords = self.keyword_analyzer.extract_keywords(
            project_brief,
            method="chat",
            openai_client=self.openai_assistant.client
        )

        intent_analysis = self.keyword_analyzer.analyze_intent(project_brief)

        # Log keyword analysis
        self.log_message(f"Keywords Extracted: {keywords}")
        self.log_message(f"Intent Analysis: {intent_analysis}\n")
    
        if web_articles:
            web_articles_summary = self._summarize_articles(web_articles)
        else:
            web_articles_summary = "No web articles found."

        self.log_message(f"Web Articles Summary:\n{web_articles_summary}\n")

        # Initialize financial context
        financial_context = ""
        news_context = ""

        # Only process financial data if focus areas are provided
        if focus_areas:
            try:
                # Get financial data asynchronously
                financial_data = await self._gather_financial_data(focus_areas)
                
                # Process financial data sections
                financial_data_sections = []
                for area, data in financial_data.items():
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

                    # Use OpenAI to summarize financial data
                    client = OpenAI(api_key=self.config.OPENAI_API_KEY)
                    financial_message_openai = [
                        {"role": "system", "content": (
                            "You are a financial summarizer. Your task is to extract and summarize financial information "
                            "from text by focusing on numbers, monetary values, percentages, impacts, and key performance indicators (KPIs). "
                            "Organize your summary under these headings: 'Title', 'Author', and 'Summary'. Avoid personal opinions, suggestions, or additional commentary."
                        )},
                        {"role": "user", "content": data_str}
                    ]
                    
                    retries = 3
                    for attempt in range(retries):
                        try:
                            response = client.chat.completions.create(
                                model=self.config.MODEL,
                                messages=financial_message_openai
                            )
                            summary_content = response.choices[0].message.content

                            if not summary_content.strip():
                                self.log_message(f"Invalid content generated for '{area}'. Skipping...")
                                continue

                            financial_data_sections.append(f"[[ {summary_content} ]] \n")
                            break

                        except Exception as e:
                            self.log_message(f"Retry {attempt + 1}/{retries} failed for '{area}': {str(e)}")
                            if attempt < retries - 1:
                                await asyncio.sleep(2)
                            else:
                                self.log_message(f"Max retries reached for '{area}'. Skipping...")

                if financial_data_sections:
                    financial_context = "\n\nFinancial Analysis:\n" + "\n\n".join(financial_data_sections)
                    self.log_message(f"Financial Context Generated:\n{financial_context}")

                    # Get news sentiment if we have valid focus areas
                    try:
                        news_data = await self.financial_data_retriever.get_news_sentiment_async(focus_areas=focus_areas)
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
                # Continue without financial data rather than failing the whole analysis

        # Rest of the method remains the same...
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

        # Use PromptManager to ensure prompts stay within limits
        # Create context with relevant keywords and focus areas for intelligent truncation
        prompt_context = {
            'keywords': keywords,
            'focus_areas': focus_areas,
            'top_themes': [word for word, count in intent_analysis['top_themes']]
        }
        
        # Optimize the prompts
        optimized_initial_prompt = self.prompt_manager.optimize_prompt(mode_prompts.get(mode, mode_prompts['project']), prompt_context)
        
        # Make sure financial_context is initialized
        if not 'financial_context' in locals() or financial_context is None:
            financial_context = ""
            
        optimized_system_context = self.prompt_manager.optimize_prompt(f"""
        Use the following data to enrich your discussion and follow the instructions.
        It's aimed to enrich the depth of the allocated task (extra contextual background).
    
        ## Expert Insights: 
        <expert_advice>{expert_advice}</expert_advice>

        ## Financial Data:
        <financial_data>{financial_context}</financial_data>
        """, prompt_context)
        
        if len(optimized_initial_prompt) != len(mode_prompts.get(mode, mode_prompts['project'])):
            self.log_message(f"Initial prompt was optimized: {len(mode_prompts.get(mode, mode_prompts['project']))} -> {len(optimized_initial_prompt)} chars")
            
        if len(optimized_system_context) != len(f"""
        Use the following data to enrich your discussion and follow the instructions.
        It's aimed to enrich the depth of the allocated task (extra contextual background).
    
        ## Expert Insights: 
        <expert_advice>{expert_advice}</expert_advice>

        ## Financial Data:
        <financial_data>{financial_context}</financial_data>
        """):
            self.log_message(f"System context was optimized: {len(f"""
        Use the following data to enrich your discussion and follow the instructions.
        It's aimed to enrich the depth of the allocated task (extra contextual background).
    
        ## Expert Insights: 
        <expert_advice>{expert_advice}</expert_advice>

        ## Financial Data:
        <financial_data>{financial_context}</financial_data>
        """)} -> {len(optimized_system_context)} chars")
        
        # Log the final lengths of both prompts
        self.log_message(f"Final initial prompt length: {len(optimized_initial_prompt)} chars")
        self.log_message(f"Final system context length: {len(optimized_system_context)} chars")
    
        return {
            "initial_prompt": optimized_initial_prompt, 
            "system_context": optimized_system_context, 
            "expert_advice": expert_advice 
        }

    def run_analysis(self, project_brief: str, focus_areas: Optional[List[str]] = None, mode: str = 'project',
                     model: str = None, temperature: float = None, max_round: int = None,
                     use_sync_chat: bool = True) -> Union[str, Dict]:
        """
        Runs a multi-agent analysis on the given project brief. This is the main entry point for
        generating business analysis reports.

        Args:
            project_brief (str): The main description of the project.
            focus_areas (Optional[List[str]], optional): List of specific areas to focus on.
            mode (str, optional): Analysis mode. Defaults to 'project'.
            model (str, optional): Override the AI model specified in configuration.
            temperature (float, optional): Override the temperature specified in configuration.
            max_round (int, optional): Maximum number of conversation rounds.
            use_sync_chat (bool, optional): Whether to use synchronous chat. Defaults to True.

        Returns:
            Union[str, Dict]: Either formatted HTML analysis results or error information dictionary.
        """
        try:
            # Try to get the running event loop, or create a new one if none exists
            try:
                loop = asyncio.get_running_loop()
                is_running = True
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                is_running = False

            if is_running:
                # If loop is already running, use run_coroutine_threadsafe
                self.log_message("Event loop is already running, using run_coroutine_threadsafe")
                try:
                    future = asyncio.run_coroutine_threadsafe(
                        self.async_run_analysis(
                            project_brief=project_brief,
                            focus_areas=focus_areas,
                            mode=mode,
                            model=model,
                            temperature=temperature,
                            max_round=max_round,
                            use_sync_chat=use_sync_chat
                        ),
                        loop
                    )
                    try:
                        return future.result(timeout=300)  # Wait up to 5 minutes for result
                    except concurrent.futures.TimeoutError as e:
                        error_msg = f"Analysis timed out after 300 seconds"
                        self.log_message(f"Async analysis timed out: {error_msg}")
                        return {"status": "error", "result": error_msg}
                    except Exception as e:
                        error_msg = f"Error during async analysis: {str(e)}"
                        self.log_message(f"Async analysis failed: {error_msg}", level=EventType.ERROR)
                        import traceback
                        self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                        return {"status": "error", "result": error_msg}
                except Exception as e:
                    error_msg = f"Error setting up async analysis: {str(e)}"
                    self.log_message(f"Async analysis setup failed: {error_msg}", level=EventType.ERROR)
                    import traceback
                    self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                    return {"status": "error", "result": error_msg}
            else:
                # If we created a new loop, use it to run the coroutine
                try:
                    result = loop.run_until_complete(
                        self.async_run_analysis(
                            project_brief=project_brief,
                            focus_areas=focus_areas,
                            mode=mode,
                            model=model,
                            temperature=temperature,
                            max_round=max_round,
                            use_sync_chat=use_sync_chat
                        )
                    )
                    return result
                except Exception as e:
                    error_msg = f"Error during sync analysis: {str(e)}"
                    self.log_message(f"Sync analysis failed: {error_msg}", level=EventType.ERROR)
                    import traceback
                    self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                    return {"status": "error", "result": error_msg}
                finally:
                    if not is_running:
                        loop.close()
                        asyncio.set_event_loop(None)

        except Exception as e:
            error_msg = f"Unexpected error in run_analysis: {str(e)}"
            self.log_message(error_msg, level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            return {"status": "error", "result": error_msg}

    async def _gather_web_data(self, brief: str, focus_areas: List[str]) -> List[str]:
        """Gather web data asynchronously"""
        try:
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
            # Initialize progress tracking
            self.progress_tracker.start_stage("Initializing Analysis")
            
            # Sanitize inputs
            self.log_message("Starting project brief sanitization")
            sanitized_brief, warnings, focus_areas = self.sanitize_project_brief(project_brief, focus_areas)
            self.log_message(f"Brief sanitization completed. Length: {len(sanitized_brief)}")
            
            # Process project brief
            self.progress_tracker.start_stage("Processing Project Brief")
            prompt_task_id = self.progress_tracker.start_async_task(
                "Creating Analysis Prompt", 
                "Processing brief and generating analysis prompts"
            )
            try:
                prompt_data = await self.create_analysis_prompt(sanitized_brief, focus_areas, mode)
                self.progress_tracker.complete_async_task(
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
                self.progress_tracker.complete_async_task(
                    prompt_task_id, 
                    error=f"Failed to create analysis prompt: {str(e)}"
                )
            
            # Gather information
            self.progress_tracker.start_stage("Gathering Information")
            
            # Run async tasks concurrently with better error handling
            web_task_id = self.progress_tracker.start_async_task(
                "Web Data Gathering", 
                "Collecting relevant web articles and data"
            )
            financial_task_id = self.progress_tracker.start_async_task(
                "Financial Data Gathering", 
                "Retrieving financial metrics and performance data"
            )
            librarian_task_id = self.progress_tracker.start_async_task(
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
                self.progress_tracker.complete_async_task(
                    web_task_id,
                    f"Gathered {len(web_articles)} web articles"
                )
                self.progress_tracker.complete_async_task(
                    financial_task_id,
                    f"Retrieved financial data for {len(financial_data) if isinstance(financial_data, dict) else 0} areas"
                )
                self.progress_tracker.complete_async_task(
                    librarian_task_id,
                    f"Received librarian insights ({len(librarian_insights)} characters)"
                )
                
            except Exception as e:
                import traceback
                error_msg = f"Error in data gathering: {str(e)}"
                self.log_message(error_msg, level=EventType.ERROR)
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                
                # Mark all tasks as failed
                self.progress_tracker.complete_async_task(web_task_id, error=f"Web data gathering failed: {str(e)}")
                self.progress_tracker.complete_async_task(financial_task_id, error=f"Financial data gathering failed: {str(e)}")
                self.progress_tracker.complete_async_task(librarian_task_id, error=f"Librarian insights failed: {str(e)}")
                
                # Use empty data to continue
                web_articles = []
                financial_data = {}
                librarian_insights = ""
            
            # Analyze data
            self.progress_tracker.start_stage("Analyzing Data")
            
            # Execute the multi-agent analysis using group chat
            try:
                self.log_message("Starting multi-agent analysis via group chat")
                # Initialize agents for the analysis
                self.initialize_agents(model=model)
                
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
                
                # Process the results
                analysis_result = self._process_groupchat_results(chat_messages)
                
                # Replace the initial prompt with the actual analysis result
                prompt_data["initial_prompt"] = analysis_result
                self.log_message("Group chat analysis completed successfully")
                
            except Exception as e:
                error_msg = f"Error in multi-agent analysis: {str(e)}"
                self.log_message(error_msg, level=EventType.ERROR)
                import traceback
                self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
                # Keep the initial prompt as fallback if group chat fails
                self.log_message("Using initial prompt as fallback due to group chat failure")
            
            # Format results
            self.progress_tracker.start_stage("Generating Insights")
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
            self.progress_tracker.start_stage("Finalizing Results")
            self.progress_tracker.complete_processing()
            
            return formatted_results
            
        except Exception as e:
            self.log_message(f"Async analysis failed: {str(e)}", level=EventType.ERROR)
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}", level=EventType.ERROR)
            return {"status": "error", "result": str(e)}

    def _format_analysis_results(self, prompt_data: Dict, web_articles: List[str], 
                               financial_data: Dict, librarian_insights: str, mode: str) -> str:
        """Helper method to format the final analysis results."""
        try:
            # Start with the base template
            template = """
            <div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">
                <div class="relative overflow-hidden rounded-t-xl mb-8 border-b border-gray-200/50 pb-6">
                    <h2 class="text-3xl font-bold text-gray-800">{mode} Analysis Results</h2>
                </div>
                
                {librarian_section}
                
                {web_section}
                
                {financial_section}
                
                <div class="mb-8">
                    <h3 class="text-xl font-semibold mb-4">Analysis:</h3>
                    <div class="prose max-w-none">
                        {analysis_content}
                    </div>
                </div>
            </div>
            """
            
            # Format librarian insights if available
            librarian_section = ""
            if librarian_insights:
                librarian_section = f"""
                <div class="mb-8">
                    <h3 class="text-xl font-semibold mb-4">Expert Insights:</h3>
                    <div class="bg-blue-50 p-4 rounded-lg">
                        {librarian_insights}
                    </div>
                </div>
                """
            
            # Format web articles if available
            web_section = ""
            if web_articles:
                articles_summary = self._summarize_articles(web_articles)
                web_section = f"""
                <div class="mb-8">
                    <h3 class="text-xl font-semibold mb-4">Web Research:</h3>
                    <div class="bg-gray-50 p-4 rounded-lg">
                        {articles_summary}
                    </div>
                </div>
                """
            
            # Format financial data if available
            financial_section = ""
            if financial_data:
                financial_section = f"""
                <div class="mb-8">
                    <h3 class="text-xl font-semibold mb-4">Financial Analysis:</h3>
                    <div class="bg-green-50 p-4 rounded-lg">
                        {json.dumps(financial_data, indent=2)}
                    </div>
                </div>
                """
            
            # Format the final result
            return template.format(
                mode=mode.capitalize(),
                librarian_section=librarian_section,
                web_section=web_section,
                financial_section=financial_section,
                analysis_content=prompt_data["initial_prompt"]
            )
            
        except Exception as e:
            self.log_message(f"Error formatting analysis results: {str(e)}")
            return str(prompt_data.get("initial_prompt", "Error formatting results"))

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
        self.log_message("Creating group chat for analysis")
        
        # Create a basic user proxy that can receive messages
        user_proxy = self.user_proxy
        
        # Configure the assistant manager using AgentFactory
        from agents.agent_factory import AgentFactory
        
        # Prepare messages with system context
        messages = [
            {"role": "system", "content": system_context},
            # We'll add introductions by setting send_introductions=True in GroupChat
        ]
        
        # Get the group chat using AgentFactory
        groupchat = AgentFactory.create_group_chat(
            agents=self.agents,
            user_proxy=user_proxy,
            messages=messages,
            max_round=max_round
        )
        
        # Set the send_introductions flag to ensure agents introduce themselves
        if hasattr(groupchat, 'send_introductions'):
            groupchat.send_introductions = True
        
        # Create conversation manager using AgentFactory
        manager = AgentFactory.create_conversation_manager(
            agents=self.agents,
            user_proxy=user_proxy,
            max_round=max_round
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
            # Use AgentFactory to run the chat asynchronously
            from agents.agent_factory import AgentFactory
            
            # Run the chat using AgentFactory's async method
            await AgentFactory.run_chat_async(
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
            # Use AgentFactory to run the chat
            from agents.agent_factory import AgentFactory
            
            # Run the chat using AgentFactory's method
            AgentFactory.run_chat(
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
        
        # Extract the analysis results
        results = []
        current_agent = None
        current_messages = []

        for message in chat_messages:
            # Extract message properties consistently
            if isinstance(message, dict):
                role = message.get("role", "")
                name = format_agent_name(message.get("name", "unknown"))
                content = message.get("content", "")
            else:
                role = getattr(message, 'role', '')
                name = format_agent_name(getattr(message, 'name', 'unknown'))
                content = getattr(message, 'content', '')
                
            # Log message details for debugging
            self.log_message(f"Processing message - Role: {role}, Name: {name}, Content length: {len(content) if content else 0}")
                
            # Skip empty content
            if not content or not content.strip():
                continue
                
            # Skip system messages, but keep agent messages even if role is assistant
            if role == "system":
                continue
                
            # Skip user messages unless they contain valuable content
            if role == "user" and not any(keyword in content.lower() for keyword in ["analysis", "insights", "findings", "recommendations"]):
                continue
                
            # If this is a new agent, start collecting their messages
            if name != current_agent:
                # Add the previous agent's messages if we have any
                if current_agent and current_messages:
                    agent_result = f"### {current_agent}\n\n" + "\n\n".join(current_messages)
                    results.append(agent_result)
                    
                # Reset for the new agent
                current_agent = name
                current_messages = [content]
            else:
                # Continue collecting messages from the same agent
                current_messages.append(content)
                
        # Add the last agent's messages
        if current_agent and current_messages:
            agent_result = f"### {current_agent}\n\n" + "\n\n".join(current_messages)
            results.append(agent_result)
            
        # If no results were processed, return a default message
        if not results:
            self.log_message("No valid messages were processed from the group chat")
            return "No analysis could be generated from the group chat."
            
        # Join all agent results with separators
        final_result = "\n\n---\n\n".join(results)
        self.log_message(f"Processed {len(results)} agent results")
        return final_result