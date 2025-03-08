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
from typing import List, Dict, Union, Any, Tuple, Optional

# Import the PromptManager and PromptConfig
from services.prompt_manager import PromptManager, PromptConfig

import threading  # Add this import
import logging
import os
import json
import uuid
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
        
        # Initialize the PromptManager for smart prompt handling
        prompt_config = PromptConfig(
            max_length=20000,  # Default to 20000 characters (below 30000 limit)
            max_tokens=7000,   # Reasonable token limit for most models
            model_name=config.MODEL or "gpt-4o",  # Use configured model or default
            truncation_strategy="smart",
            enable_summarization=True
        )
        self.prompt_manager = PromptManager(config=prompt_config)
        
        # Initialize services and components
        self.openai_assistant = OpenAIAssistant(config)
        self.web_scraper = WebScraper(config)
        # Pass prompt_manager to KeywordAnalyzer
        self.keyword_analyzer = KeywordAnalyzer(prompt_manager=self.prompt_manager)
        self.progress_monitor = ProgressMonitor()
        self.logger = logging.getLogger(__name__)
        
        self.log_message("PromptManager initialized for intelligent prompt optimization")

        # Add this in the __init__ method
        self.execution_metadata = {
            'start_time': datetime.now(),
            'request_id': os.urandom(8).hex()
        }

        # Generate log filename
        self.log_file_path = generate_log_filename()

        # Store the last group chat and manager for potential resumption
        self.last_groupchat = None
        self.last_manager = None
        self.last_seed = None
        
        # Ensure storage directory exists
        self.storage_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "storage", "conversations")
        os.makedirs(self.storage_dir, exist_ok=True)

        # C-Suite summary files
        self.marker_to_file_id = {}

        # Finance Scraping
        self.financial_data_retriever = FinancialDataRetriever(api_key=config.FINANCIAL_API_KEY)

        # Initialize business functions
        # self.business_functions = BusinessFunctions(self)
    
        # Initialize knowledge providers separately
        self.knowledge_agents = []

        if self.config.LIBRARIAN_ENABLED:
            # Initialize librarian agent
            self.librarian = LibrarianAgent(
                name="librarian",
                llm_config=self.config.llm_config,
                system_message="I am a librarian agent that helps with providing comprehensive information retrieval and file search. I'm detail oriented, concise, giving extnesive value and build arguments with data driven insights.",
                openai_assistant=self.openai_assistant,
                assistant_id=self.config.ASSISTANT_ID,
                vector_store_ids=self.config.VECTOR_STORE_IDS,
                config=self.config  # Pass the config object
            )
            self.knowledge_agents.append(self.librarian)
            self.librarian.log_message = self.log_message
        else:
            self.librarian = None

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
        Sets up the selected agents for analysis based on user selection.
        This method:
        1. Loads agent definitions from the configuration file
        2. Validates each selected agent against available definitions
        3. Creates agent instances using AgentFactory
        4. Adds successfully created agents to the agent pool
        Args:
            selected_agents (List[Dict]): List of dictionaries containing:
                - name (str): Name of the agent to create
                - version (str, optional): Specific version of the agent
    
        Returns:
            bool: True if at least one additional agent was successfully added,
                  False if no agents were added or if an error occurred
      
        Error Handling:
            - Logs missing agent definitions
            - Continues processing if individual agent creation fails
            - Maintains system stability if agent setup fails
        """
        try:
            # Load all available agent definitions
            available_agents = AgentFactory.load_and_validate_agents()
            logger = logging.getLogger(__name__)

            if not available_agents:
                self.log_message("No agent definitions available")
                logger.error("Failed to load agent definitions")
                return False
    
            agents_added = 0
            for agent_info in selected_agents:
                # Extract agent information
                agent_name = agent_info.get('name')
                agent_version = agent_info.get('version')
    
                if not agent_name:
                    logger.warning("Skipping agent with missing name")
                    continue
        
                # Get agent definition using new consolidated method
                agent_def = AgentFactory.get_agent(agent_name, agent_version)
    
                if not agent_def:
                    self.log_message(f"No matching definition found for agent '{agent_name}' version '{agent_version}'")
                    logger.warning(f"Skipping agent setup for '{agent_name}' version '{agent_version}' - definition not found")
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

    def log_message(self, message: str):
        """
        Logs a message to the log file.
        
        Args:
            message (str): The message to log.
        """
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
        # Use config value for limit if not provided
        if limit is None:
            limit = self.config.MAX_ARTICLES // 5  # Divide by 5 to ensure we don't collect too many articles

        logging.info(f"Starting keyword analysis for project brief: '{project_brief}'")
    
        # Step 1: Extract keywords from project brief
        # extracted_keywords = self.keyword_analyzer.extract_keywords(project_brief)
        extracted_keywords = self.keyword_analyzer.extract_keywords(
            project_brief,
            method="combined",
            openai_client=self.openai_assistant.client
        )
        # extracted_keywords = self.keyword_analyzer.extract_keywords(project_brief + ' ' + ' '.join(focus_areas))

        logging.info(f"Extracted keywords for web search: {extracted_keywords}")
        self.log_message(f"\n Extracted Keywords: {', '.join(extracted_keywords)}")
    
        # Step 2: Use extracted keywords to gather relevant articles
        articles = []
        for keyword in extracted_keywords:
            logging.info(f"Gathering articles for keyword: '{keyword}'")
        
            # Perform search with web scraper for each keyword
            keyword_articles = self.web_scraper.gather_articles(keyword, limit=limit)
            articles.extend(keyword_articles)  # Add keyword-specific articles to main list
    
            logging.info(f"Collected {len(keyword_articles)} articles for keyword '{keyword}'")
            self.log_message(f"Collected {len(keyword_articles)} articles for keyword '{keyword}'")
    
        # Step 3: Summarize total articles gathered
        total_articles = len(articles)
        logging.info(f"Total articles gathered: {total_articles}")
        self.log_message(f"Total Web Articles Collected: {total_articles}")
    
        return articles
    
    def _format_agent_responses(self, messages: List[Union[Dict, Any]]) -> str:
        """Format agent responses with appropriate sanitization based on agent type"""
        results = []
        current_agent = None
        current_messages = []
        message_timestamps = []  # Track timestamps to help identify message sequence

        strict_sanitization_agents = {
            'web_researcher', 
            'librarian',    
            'keyword_analyst'
        }

        # First, detect possible fragmented responses
        fragmented_agents = set()
        agent_message_counts = {}
        
        for message in messages:
            if isinstance(message, dict):
                name = message.get('name', 'unknown')
            else:
                name = getattr(message, 'name', 'unknown')
                
            if name in ['user_proxy', 'system', 'manager']:
                continue
                
            agent_message_counts[name] = agent_message_counts.get(name, 0) + 1
            
        # Agents with multiple messages might have fragmented responses
        for agent, count in agent_message_counts.items():
            if count > 1:
                fragmented_agents.add(agent)
                logging.info(f"Detected potentially fragmented responses from {agent} ({count} messages)")

        # Process the messages
        for message in messages:
            if isinstance(message, dict):
                name = message.get('name', 'unknown')
                content = message.get('content', '')
                timestamp = message.get('timestamp', '')
            else:
                name = getattr(message, 'name', 'unknown')
                content = getattr(message, 'content', '')
                timestamp = getattr(message, 'timestamp', '')

            if name in ['user_proxy', 'system', 'manager']:
                continue

            if current_agent and current_agent != name:
                # We're switching to a new agent, process the current agent's messages
                combined_content = self._combine_agent_messages(current_messages, message_timestamps, current_agent in fragmented_agents)
                needs_strict = current_agent in strict_sanitization_agents
                html_content = (self._strict_sanitize(combined_content) 
                               if needs_strict 
                               else self._basic_sanitize(combined_content))
                formatted_response = self._format_agent_card(current_agent, html_content)
                results.append(formatted_response)
                current_messages = []
                message_timestamps = []

            current_agent = name
            current_messages.append(content)
            message_timestamps.append(timestamp)

        # Process the final agent's messages
        if current_agent and current_messages:
            combined_content = self._combine_agent_messages(current_messages, message_timestamps, current_agent in fragmented_agents)
            needs_strict = current_agent in strict_sanitization_agents
            html_content = (self._strict_sanitize(combined_content) 
                           if needs_strict 
                           else self._basic_sanitize(combined_content))
            formatted_response = self._format_agent_card(current_agent, html_content)
            results.append(formatted_response)

        return "".join(results)
        
    def _combine_agent_messages(self, messages: List[str], timestamps: List[str], is_fragmented: bool) -> str:
        """
        Combines multiple messages from the same agent with appropriate formatting
        
        Args:
            messages: List of message contents from the agent
            timestamps: List of timestamps for each message
            is_fragmented: Whether this agent's responses appear to be fragmented
            
        Returns:
            str: Combined message content with appropriate formatting
        """
        if len(messages) == 1:
            return messages[0]
            
        # For potentially fragmented responses, add indicators
        if is_fragmented:
            combined = []
            for i, (msg, ts) in enumerate(zip(messages, timestamps)):
                if i > 0:
                    separator = f"\n\n<hr><em>Response continued at {ts if ts else 'unknown time'}</em>\n\n"
                    combined.append(separator)
                combined.append(msg)
            return "".join(combined)
        else:
            # Normal case - just join with newlines
            return "\n\n".join(messages)

    def _strict_sanitize(self, content: str) -> str:
            """Strict sanitization for external content"""
            ALLOWED_TAGS = [
                'div', 'p', 'span', 'h1', 'h2', 'h3', 'h4', 
                'strong', 'em', 'ul', 'ol', 'li', 'pre'
            ]
    
            ALLOWED_ATTRIBUTES = {
                '*': ['class'],
                'code': ['class', 'language'],
                'pre': ['class']
            }

            return bleach.clean(
                markdown_to_html(content),
                tags=ALLOWED_TAGS,
                attributes=ALLOWED_ATTRIBUTES,
                strip=True
            )

    def _basic_sanitize(self, content: str) -> str:
            """Basic XSS protection for internal content"""
            return (markdown_to_html(content)
                    .replace('<script>', '&lt;script&gt;')
                    .replace('</script>', '&lt;/script&gt;')
                    .replace('javascript:', '')
                    .replace('onerror=', '')
                    .replace('onload=', ''))

    def _format_agent_card(self, agent_name: str, content: str) -> str:
            """Format an agent's response in a styled card"""
            formatted = f"### {agent_name}\n"
            if not content.strip():
                formatted += "_No response provided by this agent._\n"
            else:
                formatted += content.strip() + "\n"
            return formatted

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

    def _extract_article_knowledge(self, article_content: str, focus_areas: List[str] = None) -> Optional[str]:
        """
        Extract key knowledge and facts from an article using the PromptManager.
        
        Args:
            article_content (str): The full article content
            focus_areas (List[str], optional): Focus areas to prioritize
            
        Returns:
            Optional[str]: Extracted key knowledge or None if extraction fails
        """
        try:
            if not article_content:
                return None
                
            # Use the PromptManager to extract key knowledge and facts
            # Setting a reasonable token limit for each article
            max_tokens = min(2000, len(article_content) // 4)  # 1/4 of original length or 2000 tokens max
            
            extracted_content = self.prompt_manager.extract_article_knowledge(
                article_content, 
                focus_areas=focus_areas,
                max_tokens=max_tokens
            )
            
            return extracted_content
            
        except Exception as e:
            self.log_message(f"Knowledge extraction error: {str(e)}")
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
        
        Returns:
            Dict[str, str]: A dictionary containing the initial prompt and system context.
        """
        # Gather web data
        web_articles = []

        if self.config.WEB_SEARCH_ENABLED and hasattr(self, 'web_scraper'):
            web_articles = self.gather_web_articles(project_brief, focus_areas) # error

        # Get expert insights from Librarian Agent if enabled
        expert_advice = ""
        if self.config.LIBRARIAN_ENABLED and hasattr(self, 'librarian'):
            # Ensure the content is a string to avoid issues with non-string types
            message_content = str(f'Provide expert insights for {mode} analysis regarding: {project_brief}')
            librarian_response = self.librarian.process_message({
                'content': message_content
            })
            expert_advice = librarian_response.get('content', 'No expert advice available.')
            self.log_message(f"Expert Advice:\n{expert_advice}\n")
        else:
            expert_advice = 'Librarian agent disabled.'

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

                    # Fix: Update OpenAI API call to use new Client format
                    client = OpenAI(api_key=config.OPENAI_API_KEY)
                    financial_message_openai = [
                        {"role": "system", "content": (
                            "You are a financial summarizer. Your task is to extract and summarize financial information "
                            "from text by focusing on numbers, monetary values, percentages, impacts, and key performance indicators (KPIs). "
                            "Organize your summary under these headings: 'Title', 'Author', and 'Summary'. Avoid personal opinions, suggestions, or additional commentary."
                        )},
                        {"role": "user", "content": data_str}
                    ]
                    
                    retries = 3 #no of retries fore sposens
                    attempt = 0
                    for attempt in range(retries):
                        try:
                            response = client.chat.completions.create(
                                model=config.MODEL,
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
                            time.sleep(2)
                        if attempt == retries - 1:
                            self.log_message(f"Max retries reached for '{area}'. Skipping...")
                            continue

                    # summary_content = response.choices[0].message.content
                    # financial_data_sections.append(f"### {summary_content} ### \n")    

                if financial_data_sections:
                    financial_context = "\n\nFinancial Analysis:\n" + "\n\n".join(financial_data_sections)
                    self.log_message(f"Financial Context Generated:\n{financial_context}")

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
                # Continue without financial data rather than failing the whole analysis

        initial_prompt = mode_prompts.get(mode, mode_prompts['project'])
        initial_prompt += f"""
        Use the following financial data to inform your discussions and analyses.
        It starts with expert insights to enrich the depth of the allocated task (extra contextual background).
    
        ## Financial Data:
        <financial_data>
        {financial_context}
        </financial_data>

        ## Market News Analysis:
        <market_news>
        {news_context} 
        </market_news>
        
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
        - AVOID USING emoticons!
        """
    
        system_context =f"""
        Use the following financial data to inform your discussions and analyses.
        It starts with expert insights to enrich the depth of the allocated task (extra contextual background).
    
        ## Expert Insights: 
        <expert_advice>{expert_advice}</expert_advice>
    
        ## Web Articles Summary:
        <web_articles_summary>{web_articles_summary}</web_articles_summary>

        ## Financial Data:
        <financial_data>{financial_context}</financial_data>

        ## Market News Analysis:
        <market_news>{news_context}</market_news>  
        """
        
        # Use PromptManager to ensure prompts stay within limits
        # Create context with relevant keywords and focus areas for intelligent truncation
        prompt_context = {
            'keywords': keywords,
            'focus_areas': focus_areas,
            'top_themes': [word for word, count in intent_analysis['top_themes']]
        }
        
        # Optimize the prompts
        optimized_initial_prompt = self.prompt_manager.optimize_prompt(initial_prompt, prompt_context)
        optimized_system_context = self.prompt_manager.optimize_prompt(system_context, prompt_context)
        
        if len(initial_prompt) != len(optimized_initial_prompt):
            self.log_message(f"Initial prompt was optimized: {len(initial_prompt)} -> {len(optimized_initial_prompt)} chars")
            
        if len(system_context) != len(optimized_system_context):
            self.log_message(f"System context was optimized: {len(system_context)} -> {len(optimized_system_context)} chars")
    
        return {
            "initial_prompt": optimized_initial_prompt, 
            "system_context": optimized_system_context, 
            "expert_advice": expert_advice 
        }
    
    def save_user_settings(config: Config):
        """
        Returns the JavaScript code that manages the client-side user settings functionality.
        
        This function provides a JavaScript snippet that:
          - Saves user settings by sending a POST request to the '/api/settings' endpoint.
          - Loads user settings with a GET request from the '/api/settings' endpoint.
          - Displays appropriate notifications based on the success or failure of these requests.
        
        IMPORTANT: The '/api/settings' endpoint is hard-coded and must not be modified.
        
        Args:
            config (Config): Configuration object (required for interface consistency, though not directly used).
        
        Returns:
            str: A string containing the JavaScript code for handling user settings.
        """
        
        # Define the JavaScript code for handling user settings
        settings_js = """
            function saveSettings() {
                const settings = {
                    model: document.querySelector('select[name="model"]').value,
                    temperature: document.querySelector('input[name="temperature"]').value,
                    max_round: document.querySelector('input[name="max_round"]').value,
                    webSearch: document.getElementById('webSearch').checked,
                    financialApi: document.getElementById('financialApi').checked,
                    includeCitations: document.getElementById('includeCitations').checked
                };

                // Use the '/api/settings' endpoint to save settings (DO NOT change this endpoint)
                fetch('/api/settings', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(settings)
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        showNotification('Settings saved successfully', 'success');
                    } else {
                        showNotification('Error saving settings: ' + data.message, 'error');
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    showNotification('Error saving settings', 'error');
                });
            }

            function loadSettings() {
                // Retrieve settings using the '/api/settings' endpoint (DO NOT change this endpoint)
                fetch('/api/settings')
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        const settings = data.settings;
                    
                        // Update form elements with the retrieved settings
                        document.querySelector('select[name="model"]').value = settings.model;
                        document.querySelector('input[name="temperature"]').value = settings.temperature;
                        updateTemperatureValue(settings.temperature);
                        document.querySelector('input[name="max_round"]').value = settings.max_round;
                        document.getElementById('webSearch').checked = settings.web_search_enabled;
                        document.getElementById('financialApi').checked = settings.financial_api_enabled;
                        document.getElementById('includeCitations').checked = settings.include_citations;
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                });
            }

            function showNotification(message, type) {
                const notification = document.createElement('div');
                notification.className = `fixed bottom-4 right-4 p-4 rounded-lg shadow-lg text-white ${
                    type === 'success' ? 'bg-green-500' : 'bg-red-500'
                } animate-fade-in`;
                notification.textContent = message;
                document.body.appendChild(notification);

                setTimeout(() => {
                    notification.classList.add('animate-fade-out');
                    setTimeout(() => notification.remove(), 300);
                }, 3000);
            }

            // Automatically load settings once the page content is fully loaded.
            document.addEventListener('DOMContentLoaded', loadSettings);
        """

        return settings_js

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
                f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">{error_msg}</div>'
            )

    def run_analysis(self, project_brief: str, focus_areas: Optional[List[str]] = None, mode: str = 'project', 
                     model: str = None, temperature: float = None, max_round: int = None) -> Union[str, Dict]:
        """
        Runs a multi-agent analysis on the given project brief.
        
        Args:
            project_brief (str): The main description of the project.
            focus_areas (Optional[List[str]], optional): List of specific areas to focus on in the analysis.
            mode (str, optional): Analysis mode. One of 'project', 'swot', 'marketing', 'sales', 'financial', or 'risk'.
            model (str, optional): Override the AI model specified in config.
            temperature (float, optional): Override the temperature specified in config.
            max_round (int, optional): Maximum number of conversation rounds.
        
        Returns:
            Union[str, Dict]: Either a string containing the analysis results, or a dictionary with detailed information.
        """
        
        # Apply prompt management to project_brief if it's too large
        if self.prompt_manager.count_tokens(project_brief) > 4000:  # If project brief is very large
            self.log_message(f"Project brief is large: {self.prompt_manager.count_tokens(project_brief)} tokens. Optimizing...")
            project_brief = self.prompt_manager.optimize_prompt(
                project_brief, 
                context={'max_tokens': 4000}  # Limit project brief to 4000 tokens
            )
            self.log_message(f"Project brief optimized to: {self.prompt_manager.count_tokens(project_brief)} tokens")
        
        logging.info("Running analysis...")
    
        # Initialize results variable at the beginning to prevent UnboundLocalError
        results = ""

        # Track execution state
        execution_state = {
            'stage': 'initializing',
            'start_time': datetime.now(),
            'progress': 0,
            'completed_stages': []
        }

        if focus_areas is None:
            focus_areas = []

        try:
            # Stage 1: Initialize
            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Analysis Started",
                f"Initializing analysis environment for {mode}"
            )

            execution_state['stage'] = 'configuration'
            execution_state['progress'] = 10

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
                
            # Set additional parameters to help with API stability
            if "config_list" in self.config.llm_config and len(self.config.llm_config["config_list"]) > 0:
                # Ensure we have proper timeout settings
                for config in self.config.llm_config["config_list"]:
                    config.setdefault("max_tokens", 2000)  # Set reasonable max_tokens if not present
                    config.setdefault("request_timeout", 90)  # Set timeout to 90 seconds
                
            # Ensure we have a proper seed for deterministic results
            self.config.llm_config.setdefault("seed", 42)
            
            # Enable sequential mode for more orderly conversations
            self.config.llm_config.setdefault("cache_seed", 42)

            self.progress_monitor.update_stage_progress(50)
            execution_state['progress'] = 20
            execution_state['completed_stages'].append('configuration')

                # Stage 2: Process
            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Data Processing",
                "Analyzing project brief and gathering data"
            )

            execution_state['stage'] = 'prompt_creation'
            execution_state['progress'] = 30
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

            execution_state['progress'] = 80
            execution_state['completed_stages'].append('agent_collaboration')

            self.progress_monitor.advance_stage()
            self.progress_monitor.add_activity(
                "Analysis Generation",
                "AI agents collaborating on analysis"
            )

            # Log the analysis start
            self.log_message(f"Agents:\n{self.agents}\n ***************")
            self.log_message(f"\n\n****************************\n\n\n\n")

            # Validate system_context and initial_prompt before creating the group chat
            system_context = self._validate_system_context(system_context)
            initial_prompt = self._validate_initial_prompt(initial_prompt)
            # Create the group chat with all agents
            groupchat, manager = self.create_structured_conversation_flow(
                agents=self.agents,
                system_context=system_context,
                max_round=self.config.MAX_ROUND
            )
    
            # Store for potential resumption
            self.last_groupchat = groupchat
            self.last_manager = manager
            self.last_seed = self.config.llm_config.get("seed", 42)  # Store the seed
    
            # Start the analysis by initiating chat with user_proxy
            try:
                self.user_proxy.initiate_chat(manager, initial_prompt)
            except Exception as e:
                error_msg = f"Error during chat initiation: {str(e)}"
                logging.error(error_msg)
                self.progress_monitor.add_activity(
                    "Error",
                    error_msg
                )
                # Continue with whatever messages were collected before the error
                self.log_message(f"Error in chat: {error_msg}")
                self.log_message("Continuing with partial results...")

            # Extract the analysis results
            results = []
            current_agent = None
            current_messages = []
            execution_state['stage'] = 'results_processing'

            for message in manager.conversation.messages:
                # Extract message properties consistently
                if isinstance(message, dict):
                    role = message.get("role", "")
                    name = format_agent_name(message.get("name", "unknown"))
                    content = message.get("content", "")
                else:
                    role = getattr(message, 'role', '')
                    name = format_agent_name(getattr(message, 'name', 'unknown'))
                    content = getattr(message, 'content', '')

                # Skip user_proxy messages and system messages
                if role in ["user_proxy", "system", "manager"]:
                    continue

                # If we encounter a new agent, process the previous agent's messages
                if current_agent and current_agent != name:
                    combined_content = "\n\n".join(current_messages)
                    html_content = markdown_to_html(combined_content)
                    
                    # Use raw string for SVG path
                    svg_path = r"M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                    
                    results.append(
                        f'<div class="agent-response bg-white rounded-lg shadow-sm p-6 mb-6">'
                        f'<div class="flex items-center mb-4">'
                        f'<div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">'
                        f'<svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">'
                        f'<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="{svg_path}"/>'
                        f'</svg>'
                        f'</div>'
                        f'<h3 class="text-xl font-semibold text-gray-800">{current_agent.capitalize()}</h3>'
                        f'</div>'
                        f'<div class="pl-4 border-l-4 border-blue-100 prose prose-blue max-w-none">'
                        f'{html_content}'
                        f'</div>'
                        f'</div>'
                    )
                    current_messages = []

                # Update current agent and add message
                current_agent = name
                current_messages.append(content)

            # self.progress_monitor.update_stage_progress(85)

            # Stage 4: Finalize
            #self.progress_monitor.advance_stage()
            #self.progress_monitor.add_activity(
            #    "Finalizing",
            #    "Preparing analysis results"
            #)

            execution_state['stage'] = 'finalizing'

           # Process the last agent's messages
            if current_agent and current_messages:
                combined_content = "\n\n".join(current_messages)
                html_content = markdown_to_html(combined_content)
                
                # Use raw string for SVG path
                svg_path = r"M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                
                results.append(
                    f'<div class="agent-response bg-white rounded-lg shadow-sm p-6 mb-6">'
                    f'<div class="flex items-center mb-4">'
                    f'<div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">'
                    f'<svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">'
                    f'<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="{svg_path}"/>'
                    f'</svg>'
                    f'</div>'
                    f'<h3 class="text-xl font-semibold text-gray-800">{current_agent.capitalize()}</h3>'
                    f'</div>'
                    f'<div class="pl-4 border-l-4 border-blue-100 prose prose-blue max-w-none">'
                    f'{html_content}'
                    f'</div>'
                    f'</div>'
                )

            # Get key insights from the group chat messages
            key_insights = self._generate_key_insights()
            results = self._format_agent_responses(self.last_groupchat.messages)

            results_e = markdown_to_html(self._basic_sanitize(expert_advice)) # expert results overview + add markdown

            # Log the final result
            # Save HTML result
            html_path = self.save_analysis_result(key_insights, results, results_e)
            download_filename = os.path.basename(html_path) if html_path else None

            # self.progress_monitor.start_post_processing()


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

                        # Action Buttons (unchanged)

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

                # Rest of the content
                f'{results}' \

                # Key Insights Section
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
            try:
                self.log_message("=== Group Chat Messages ===")
                
                if not groupchat.messages:
                    self.log_message("[WARNING] No messages to log")
                else:
                    for message in groupchat.messages:
                        try:
                            # Handle both dict and object messages safely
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
                                
                            # Limit content length for logging to prevent memory issues
                            if content and len(content) > 1000:
                                truncated_content = content[:997] + "..."
                                self.log_message(f"[{timestamp}] {role} ({name}): {truncated_content}")
                                self.log_message(f"[NOTE] Message from {name} was truncated for logging (full length: {len(content)})")
                            else:
                                self.log_message(f"[{timestamp}] {role} ({name}): {content}")
                        except Exception as e:
                            # Catch any errors in processing individual messages
                            logging.error(f"Error logging message: {str(e)}")
                            self.log_message(f"[ERROR] Could not log a message: {str(e)}")
            except Exception as e:
                # Catch any errors in the overall logging process
                logging.error(f"Error logging group chat messages: {str(e)}")
                # Don't let logging errors affect the main flow

            logging.info("Analysis completed successfully")
            # self.progress_monitor.complete_processing()

            # Generate a unique seed for this conversation
            conversation_seed = self.generate_conversation_seed()
            self.config.llm_config["seed"] = conversation_seed
            self.last_seed = conversation_seed
            
            # Create a persistent conversation record with unique URL
            conversation_id, share_url = self.create_conversation_record(
                project_brief=project_brief,
                focus_areas=focus_areas,
                mode=mode,
                model=model
            )
            
            # Add the permalink to the results
            permalink_html = f"""
            <div class="bg-blue-50 p-4 rounded-lg mb-6">
                <p class="font-medium text-blue-700">You can continue this conversation later using this link:</p>
                <a href="{share_url}" class="text-blue-800 underline block mt-2 break-all">{share_url}</a>
                <p class="text-sm text-blue-600 mt-2">This conversation allows up to 3 feedback rounds.</p>
            </div>
            """
            
            if isinstance(results, str):
                results = permalink_html + results
            elif isinstance(results, dict):
                results["permalink"] = share_url
                results["conversation_id"] = conversation_id
            
            return self._basic_sanitize(final_result)

        except Exception as e:
            error_message = f"Error during analysis: {str(e)}"
            self.logger.error(error_message)
            self.logger.error(traceback.format_exc())
        
            self.progress_monitor.add_activity(
                "Error",
                error_message
            )
        
            # Create partial response if possible
            partial_result = ""
            if 'results' in locals() and results:
                partial_result = f'<div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">{results}</div>'
            else:
                partial_result = '<div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full"><div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">Error occurred during analysis. Please try again or contact support.</div></div>'
        
            # Return a structured error response
            return {
                'status': 'error',
                'result': partial_result,
                'error': str(e),
                'execution_state': execution_state,
                'metadata': {
                    'execution_time': (datetime.now() - execution_state['start_time']).total_seconds(),
                    'request_id': self.execution_metadata['request_id'],
                    'traceback': traceback.format_exc()
                }
            }

    def save_analysis_result(self, key_insights: str, agent_responses: str, results_e: str) -> str:
        """
        Save analysis results as HTML in the logs directory with same base name as log file.
    
        Args:
            key_insights (str): The executive summary HTML
            agent_responses (str): The formatted agent responses HTML
        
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

    def _log_analysis_start(self, system_context: str, initial_prompt: str):
            """
            Logs the start of the analysis process including system context and initial prompt.
        
            Args:
                system_context (str): The system context being used for the analysis.
                initial_prompt (str): The initial prompt to start the analysis.
            """
            # Log analysis start with timestamp
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
            # Log to system logger
            logging.info(f"Starting new analysis at {timestamp}")
        
            # Create formatted log message
            log_content = f"""
            === Analysis Started at {timestamp} ===
    
            System Context:
            {system_context}
    
            Initial Prompt:
            {initial_prompt}
    
            ===============================
            """
        
            # Use existing log_message method to write to file
            self.log_message(log_content)

        
            # Additional logging for significant parameters
            logging.info(f"Analysis parameters: Model={self.config.MODEL}, Temperature={self.config.TEMPERATURE}, Max Rounds={self.config.MAX_ROUND}")

    def _log_analysis_messages(self, messages):
        """Helper method to log analysis messages"""
        try:
            self.log_message("=== Group Chat Messages ===")
            
            if not messages:
                self.log_message("[WARNING] No messages to log")
                return
                
            for message in messages:
                try:
                    # Handle both dict and object messages safely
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
                    
                    # Limit content length for logging to prevent memory issues
                    if content and len(content) > 1000:
                        truncated_content = content[:997] + "..."
                        self.log_message(f"[{timestamp}] {role} ({name}): {truncated_content}")
                        self.log_message(f"[NOTE] Message from {name} was truncated for logging (full length: {len(content)})")
                    else:
                        self.log_message(f"[{timestamp}] {role} ({name}): {content}")
                except Exception as e:
                    # Catch any errors in processing individual messages
                    logging.error(f"Error logging message: {str(e)}")
                    self.log_message(f"[ERROR] Could not log a message: {str(e)}")
        except Exception as e:
            # Catch any errors in the overall logging process
            logging.error(f"Error in _log_analysis_messages: {str(e)}")
            # Don't let logging errors affect the main conversation flow

    def sanitize_project_brief(self, project_brief: str, focus_areas: Optional[List[str]] = None) -> Tuple[str, List[str], List[str]]:
        """
        Comprehensive prompt injection sanitization for project briefs and focus areas.
        Implements multi-layer validation, content analysis, and threat detection
        while maintaining business context integrity.
    
        Args:
            project_brief (str): Raw project brief input to sanitize
            focus_areas (Optional[List[str]]): List of focus areas to sanitize
        
        Returns:
            Tuple[str, List[str], List[str]]: (sanitized_brief, sanitized_focus_areas, warnings)
        """
        warnings = []
        self.logger.info("Starting project brief sanitization")
    
        try:
            if not project_brief or not isinstance(project_brief, str):
                raise ValueError("Project brief must be a non-empty string")
            
            # Initialize sanitized brief and focus areas
            sanitized_brief = project_brief.strip()
            sanitized_focus_areas = [] if focus_areas is None else [area.strip() for area in focus_areas]
        
            # Content Length Validation
            if len(sanitized_brief) > 8000:
                warnings.append("Project brief truncated to maximum length")
                sanitized_brief = sanitized_brief[:8000]
            elif len(sanitized_brief) < 50:
                raise ValueError("Project brief too short for meaningful analysis")
            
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
            
            # Content Analysis using existing KeywordAnalyzer
            intent_analysis = self.keyword_analyzer.analyze_intent(sanitized_brief)
            keywords = self.keyword_analyzer.extract_keywords(sanitized_brief)
        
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
                "bypass"
            ]
        
            for indicator in manipulation_indicators:
                if indicator in sanitized_brief.lower():
                    warnings.append(f"Potential manipulation attempt detected: {indicator}")
                    sanitized_brief = sanitized_brief.replace(indicator, '[FILTERED]')
                
            # Validate word frequency and distribution
            word_threshold = 0.4  # Max frequency for any single word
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
            
            # Update progress monitor
            if hasattr(self, 'progress_monitor'):
                self.progress_monitor.add_activity(
                    "Input Sanitization",
                    f"Completed with {len(warnings)} warning(s)"
                )
            
            return sanitized_brief, sanitized_focus_areas, warnings
        
        except Exception as e:
            error_msg = f"Error during project brief sanitization: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)

    def apply_sanitization(self, project_brief: str, focus_areas: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Wrapper function to apply sanitization and prepare results for the web interface.
    
        Args:
            project_brief (str): Raw project brief input
            focus_areas (Optional[List[str]]): List of focus areas
        
        Returns:
            Dict[str, Any]: Results formatted for web interface
        """
        try:
            # Apply sanitization
            sanitized_brief, sanitized_areas, warnings = self.sanitize_project_brief(
                project_brief, focus_areas
            )
        
            result = {
                'status': 'success',
                'sanitized_brief': sanitized_brief,
                'sanitized_focus_areas': sanitized_areas,
                'warnings': warnings,
                'original_length': len(project_brief),
                'sanitized_length': len(sanitized_brief),
                'timestamp': datetime.now().isoformat()
            }
        
            # Add warning indicators for web interface
            if warnings:
                result['warning_html'] = (
                    '<div class="bg-yellow-50 border-l-4 border-yellow-400 p-4 mb-4">'
                    '<div class="flex">'
                    '<div class="flex-shrink-0">'
                    '<svg class="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">'
                    '<path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>'
                    '</svg>'
                    '</div>'
                    '<div class="ml-3">'
                    '<h3 class="text-sm font-medium text-yellow-800">Content Warnings</h3>'
                    '<div class="mt-2 text-sm text-yellow-700">'
                    '<ul class="list-disc list-inside">'
                    f'{"".join(f"<li>{warning}</li>" for warning in warnings)}'
                    '</ul>'
                    '</div>'
                    '</div>'
                    '</div>'
                    '</div>'
                )
            
            return result
        
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'error_html': (
                    '<div class="bg-red-50 border-l-4 border-red-400 p-4 mb-4">'
                    '<div class="flex">'
                    '<div class="flex-shrink-0">'
                    '<svg class="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">'
                    '<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"/>'
                    '</svg>'
                    '</div>'
                    '<div class="ml-3">'
                    '<h3 class="text-sm font-medium text-red-800">Sanitization Error</h3>'
                    f'<div class="mt-2 text-sm text-red-700">{str(e)}</div>'
                    '</div>'
                    '</div>'
                    '</div>'
                )
            }

    def create_structured_conversation_flow(self, agents, system_context, max_round=None):
        """
        Creates a more structured conversation flow with agents taking turns in a more orderly fashion.
        
        Args:
            agents (list): List of agent instances
            system_context (str): System context for the conversation
            max_round (int, optional): Maximum number of conversation rounds
            
        Returns:
            tuple: (groupchat, manager) - The configured groupchat and manager
        """
        # Check autogen version for compatibility warnings
        try:
            import autogen
            import pkg_resources
            autogen_version = pkg_resources.get_distribution("autogen").version
            if autogen_version != "0.4.1":
                self.log_message(f"Warning: This code was tested with autogen 0.4.1, but you are using version {autogen_version}.")
                self.log_message("If you encounter errors, consider updating the code or reverting to autogen 0.4.1.")
        except Exception as e:
            self.log_message(f"Warning: Unable to verify autogen version: {str(e)}")
        
        if max_round is None:
            max_round = self.config.MAX_ROUND
            
        # Define a custom speaker selection method to ensure agents complete their responses
        def wait_for_completion_speaker_selection(last_speaker, groupchat):
            """
            Custom speaker selection that waits for the previous agent to complete its response
            before moving to the next agent in a round-robin fashion.
            """
            # Check if the last message appears complete
            if len(groupchat.messages) > 0:
                last_msg = groupchat.messages[-1]
                content = last_msg.get("content", "") if isinstance(last_msg, dict) else getattr(last_msg, "content", "")
                
                # Skip if the message is from the user_proxy or system
                role = last_msg.get("role", "") if isinstance(last_msg, dict) else getattr(last_msg, "role", "")
                if role in ["user_proxy", "system", "manager"]:
                    return "round_robin"
                
                # Check if content appears incomplete (e.g., ends abruptly or has indicators of incompleteness)
                incomplete_indicators = [
                    content.endswith("..."),
                    "I'll continue" in content and content.index("I'll continue") > len(content) * 0.8,
                    "Let me finish" in content and content.index("Let me finish") > len(content) * 0.8,
                    "To be continued" in content,
                    "Next, I will" in content and content.index("Next, I will") > len(content) * 0.8,
                    "In the next part" in content,
                    content.endswith("Now, let's"),
                    content.endswith("First,"),
                    content.endswith("Let me"),
                    "I'll now proceed to" in content and content.index("I'll now proceed to") > len(content) * 0.8,
                    "I'll address this in my next response" in content,
                    len(content) >= 1800  # Add check for length-based truncation
                ]
                
                # Check for partial analysis that might indicate incomplete reasoning
                analysis_indicators = [
                    "# Step " in content and not "# Final Conclusion" in content,
                    "Let's analyze this further" in content and content.index("Let's analyze this further") > len(content) * 0.7,
                    "I'll elaborate on" in content and content.index("I'll elaborate on") > len(content) * 0.7
                ]
                
                # Check for open structural elements like unclosed code blocks, lists, etc.
                structural_indicators = []
                if "```" in content:
                    code_blocks = content.count("```")
                    if code_blocks % 2 != 0:  # Odd number of ``` indicates unclosed code block
                        structural_indicators.append(True)
                
                if any(incomplete_indicators) or any(analysis_indicators) or any(structural_indicators):
                    # Log that we're keeping the same speaker due to incomplete response
                    logging.info(f"Keeping the same speaker ({last_speaker.name if hasattr(last_speaker, 'name') else 'unknown'}) due to incomplete message")
                    if len(content) >= 1800:
                        logging.info("Response appears to be truncated due to length")
                    return last_speaker
            
            # Use standard round_robin if the message appears complete
            return "round_robin"
            
        # Create a more structured group chat with enhanced speaker selection
        try:
            groupchat = autogen.GroupChat(
                agents=agents,
                messages=[{"role": "system", "content": system_context}],
                max_round=max_round,
                send_introductions=True,
                speaker_selection_method=wait_for_completion_speaker_selection,  # Use our custom method
                allow_repeat_speaker=True  # Allow the same agent to continue if needed
            )
        except TypeError as e:
            self.log_message(f"Error initializing GroupChat: {str(e)}")
            self.log_message("Falling back to basic GroupChat configuration")
            # Fallback to a more basic configuration if there are parameter issues
            groupchat = autogen.GroupChat(
                agents=agents,
                messages=[{"role": "system", "content": system_context}],
                max_round=max_round
            )
        
        # Create the group chat manager with more robust configuration
        manager_config = self.config.llm_config.copy()
        
        # Add specific settings for the manager to improve stability
        manager_config.setdefault("timeout", 180)  # Longer timeout to handle potentially longer responses
        manager_config.setdefault("seed", 42)      # Consistent seed for deterministic behavior
        manager_config.setdefault("max_tokens", 4000) # Increased token limit for longer responses
        
        # Enhance token handling and response continuity
        if "config_list" in manager_config and len(manager_config["config_list"]) > 0:
            for config in manager_config["config_list"]:
                # Increase token limits for longer responses
                config.setdefault("max_tokens", 4000)  # Increased from 2000
                
                # Increase timeouts to help with stability
                config.setdefault("request_timeout", 180)
                
                # Add parameters to help with response completeness
                if "extra_body" not in config:
                    config["extra_body"] = {}
                
                # For OpenAI models, we can add specific parameters
                if config.get("model", "").startswith(("gpt-")):
                    config["extra_body"].update({
                        "frequency_penalty": 0.3,  # Reduce repetition
                        "presence_penalty": 0.2,   # Encourage focus on current topic
                        "max_tokens": 4000,        # Ensure consistent token limit
                        "stream": True,            # Enable streaming for better handling of long responses
                    })
                    
                    # If using GPT-4, we can use even higher limits
                    if "gpt-4" in config.get("model", ""):
                        config["extra_body"]["max_tokens"] = 6000
        
        try:
            manager = autogen.GroupChatManager(
                groupchat=groupchat,
                llm_config=manager_config,
                is_termination_msg=lambda msg: "FINAL CONCLUSION" in msg.get("content", "").upper(),
                max_consecutive_auto_reply=10  # Limit consecutive auto-replies to prevent runaway conversations
            )
        except TypeError as e:
            self.log_message(f"Error initializing GroupChatManager: {str(e)}")
            self.log_message("Falling back to basic GroupChatManager configuration")
            # Fallback to a more basic configuration if there are parameter issues
            manager = autogen.GroupChatManager(
                groupchat=groupchat,
                llm_config=manager_config
            )
        
        return groupchat, manager

    def _validate_system_context(self, system_context: str) -> str:
        sanitized = self._basic_sanitize(system_context)
        if not sanitized.strip():
            self.log_message("Warning: system_context is empty, using default system context.")
            return "Default system context for analysis. Please provide detailed instructions."
        sanitized = sanitized.replace("<CURRENT_CURSOR_POSITION>", "")
        return sanitized

    def _validate_initial_prompt(self, initial_prompt: str) -> str:
        sanitized = self._basic_sanitize(initial_prompt)
        if not sanitized.strip():
            self.log_message("Warning: initial prompt is empty, using default analysis prompt.")
            return "Default analysis prompt."
        sanitized = sanitized.replace("<CURRENT_CURSOR_POSITION>", "")
        return sanitized

    def generate_conversation_seed(self):
        """
        Generates a highly unique seed for conversation determinism
        with practically unlimited scaling potential.
        """
        import uuid
        import hashlib
        import time
        
        # Combine multiple sources of uniqueness
        unique_components = [
            str(uuid.uuid4()),            # Globally unique identifier
            str(time.time_ns()),          # Nanosecond timestamp
            str(id(self))                  # Object identity
        ]
        
        # Create a combined string and hash it
        combined = "_".join(unique_components)
        hash_object = hashlib.sha256(combined.encode())
        
        # Convert to integer suitable for LLM seed parameter
        # Use only 31 bits to stay within typical integer limits
        return int(hash_object.hexdigest(), 16) % (2**31-1)
    
    def create_conversation_record(self, project_brief, focus_areas, mode, model=None):
        """Create a persistent record of a conversation with a unique URL
        
        Args:
            project_brief (str): The project brief text
            focus_areas (list): List of focus areas
            mode (str): Analysis mode
            model (str, optional): The model used for analysis
            
        Returns:
            tuple: (conversation_id, share_url) - Unique ID and shareable URL
        """
        # Generate unique conversation ID
        conversation_id = str(uuid.uuid4())
        
        # Initialize the record
        conversation_record = {
            "id": conversation_id,
            "created_at": datetime.now().isoformat(),
            "project_brief": project_brief,
            "focus_areas": focus_areas,
            "mode": mode,
            "model": model,
            "seed": self.last_seed,
            "feedback_count": 0,
            "max_feedback_rounds": 3,
            "agent_limitations": {
                "librarian_disabled": False
            },
            # Store agent names for informational purposes
            "metadata": {
                "agent_names": [agent.name for agent in self.agents if hasattr(agent, 'name')]
            }
        }
        
        # Store in database/file system
        self._save_conversation_record(conversation_id, conversation_record)
        
        # Generate shareable URL
        share_url = f"/conversation/{conversation_id}"
        
        return conversation_id, share_url
    
    def _save_conversation_record(self, conversation_id, record):
        """Save conversation record to persistent storage
        
        Args:
            conversation_id (str): Unique conversation ID
            record (dict): Conversation record to save
            
        Note:
            Currently uses file-based storage. Will be updated to use PostgreSQL.
        """
        # File-based storage implementation
        file_path = os.path.join(self.storage_dir, f"{conversation_id}.json")
        with open(file_path, 'w') as f:
            json.dump(record, f, indent=2)
            
        self.log_message(f"Saved conversation record: {conversation_id}")
        
        # PostgreSQL implementation to be added later
        # Format for future implementation:
        """
        # SQL = '''
        #     INSERT INTO conversations 
        #     (id, created_at, project_brief, focus_areas, mode, seed, feedback_count, 
        #     max_feedback_rounds, agent_limitations, metadata)
        #     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        # '''
        # with conn.cursor() as cur:
        #     cur.execute(SQL, (
        #         conversation_id, 
        #         record["created_at"],
        #         record["project_brief"],
        #         json.dumps(record["focus_areas"]),
        #         record["mode"],
        #         record["seed"],
        #         record["feedback_count"],
        #         record["max_feedback_rounds"],
        #         json.dumps(record["agent_limitations"]),
        #         json.dumps(record["metadata"])
        #     ))
        # conn.commit()
        """

    def _load_conversation_record(self, conversation_id):
        """Load conversation record from persistent storage
        
        Args:
            conversation_id (str): Unique conversation ID
            
        Returns:
            dict: Conversation record or None if not found
            
        Note:
            Currently uses file-based storage. Will be updated to use PostgreSQL.
        """
        file_path = os.path.join(self.storage_dir, f"{conversation_id}.json")
        
        if not os.path.exists(file_path):
            self.log_message(f"Conversation record not found: {conversation_id}")
            return None
            
        try:
            with open(file_path, 'r') as f:
                record = json.load(f)
            
            self.log_message(f"Loaded conversation record: {conversation_id}")
            return record
        except Exception as e:
            self.log_message(f"Error loading conversation record: {str(e)}")
            return None
            
        # PostgreSQL implementation to be added later
        # Format for future implementation:
        """
        # SQL = '''
        #     SELECT id, created_at, project_brief, focus_areas, mode, seed, 
        #     feedback_count, max_feedback_rounds, agent_limitations, metadata
        #     FROM conversations
        #     WHERE id = %s
        # '''
        # with conn.cursor() as cur:
        #     cur.execute(SQL, (conversation_id,))
        #     row = cur.fetchone()
        #     
        # if not row:
        #     return None
        #     
        # return {
        #     "id": row[0],
        #     "created_at": row[1],
        #     "project_brief": row[2],
        #     "focus_areas": json.loads(row[3]),
        #     "mode": row[4],
        #     "seed": row[5],
        #     "feedback_count": row[6],
        #     "max_feedback_rounds": row[7],
        #     "agent_limitations": json.loads(row[8]),
        #     "metadata": json.loads(row[9])
        # }
        """

    def _disable_librarian_agent(self):
        """Disable the librarian agent in the current session
        
        This prevents the Librarian agent from making expensive API calls
        or performing web research after the initial analysis.
        """
        for i, agent in enumerate(self.agents):
            if hasattr(agent, 'name') and 'librarian' in agent.name.lower():
                self.log_message(f"Disabling Librarian agent capabilities")
                
                # Replace with a disabled proxy
                self.agents[i] = self._create_disabled_agent_proxy(agent)
                
                # If it's in the groupchat, update there too
                if self.last_groupchat and hasattr(self.last_groupchat, 'agents'):
                    for j, gc_agent in enumerate(self.last_groupchat.agents):
                        if hasattr(gc_agent, 'name') and 'librarian' in gc_agent.name.lower():
                            self.last_groupchat.agents[j] = self.agents[i]
                            break
                
                break
            
    def _create_disabled_agent_proxy(self, original_agent):
        """Create a proxy that limits an agent's capabilities
        
        Args:
            original_agent: The agent to limit
            
        Returns:
            object: A proxy object that mimics the agent but with limited functionality
        """
        # Extract the name from the original agent
        original_name = getattr(original_agent, 'name', 'Unknown')
        
        class DisabledAgentProxy:
            def __init__(self, name):
                self.name = f"{name} (Limited)"
                self.system_message = getattr(original_agent, 'system_message', '')
                
            def send(self, message, recipient):
                content = "This agent's research capabilities have been limited after initial analysis."
                return {"name": self.name, "content": content}
                
            def receive(self, message, sender):
                content = "I can provide insights based on initial research only."
                return {"name": self.name, "content": content}
                
            # Copy any other necessary methods/properties to maintain compatibility
            def __getattr__(self, name):
                if name not in ['send', 'receive', 'name', 'system_message']:
                    return getattr(original_agent, name, None)
                return super().__getattr__(name)
                
        return DisabledAgentProxy(original_name)
    
    def resume_conversation(self, conversation_id):
        """Resume a previous conversation
        
        Args:
            conversation_id (str): The ID of the conversation to resume
            
        Returns:
            tuple: (success, result) where result is either an error message or conversation data
        """
        record = self._load_conversation_record(conversation_id)
        if not record:
            return False, "Conversation not found"
            
        # Set seed from the record to maintain conversation consistency
        self.config.llm_config["seed"] = record["seed"]
        self.last_seed = record["seed"]
        
        # Apply agent limitations based on the record
        if record["agent_limitations"]["librarian_disabled"]:
            self._disable_librarian_agent()
            
        # Prepare limitations information for UI
        limitations = []
        if record["feedback_count"] >= record["max_feedback_rounds"]:
            limitations.append("Maximum feedback rounds reached")
        
        if record["agent_limitations"]["librarian_disabled"]:
            limitations.append("Research agent has limited capabilities")
            
        return True, {
            "conversation": record,
            "limitations": limitations,
            "remaining_feedback": max(0, record["max_feedback_rounds"] - record["feedback_count"])
        }

    def provide_feedback(self, feedback: str, conversation_id: str = None) -> str:
        """
        Allows users to provide feedback and continue the conversation with limitations.
        
        Args:
            feedback (str): User's feedback or additional context
            conversation_id (str, optional): Conversation ID for resuming a previous conversation
            
        Returns:
            str: HTML-formatted response from the agents
        """
        # If conversation_id is provided, load that conversation
        if conversation_id:
            record = self._load_conversation_record(conversation_id)
            if not record:
                return '<div class="error-message bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-yellow-700">Conversation not found.</div>'
                
            # Check if feedback limit reached
            if record["feedback_count"] >= record["max_feedback_rounds"]:
                return '<div class="warning-message bg-orange-50 border border-orange-200 rounded-lg p-4 text-orange-700">Maximum feedback rounds reached for this conversation.</div>'
                
            # Increment feedback count and save
            record["feedback_count"] += 1
            self._save_conversation_record(conversation_id, record)
            
            # Set seed from the record
            self.config.llm_config["seed"] = record["seed"]
            self.last_seed = record["seed"]
            
            # Apply agent limitations
            if record["agent_limitations"]["librarian_disabled"]:
                self._disable_librarian_agent()
        
        # Check if we have an active conversation
        if not self.last_groupchat or not self.last_manager:
            return '<div class="error-message bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-yellow-700">No active analysis session to provide feedback to.</div>'

        try:
            # Log the feedback
            self.log_message(f"User Feedback Received: {feedback}")
            
            # Resume the conversation with feedback
            self.user_proxy.send(
                message=f"User provided additional feedback: {feedback}\nPlease analyze this new information and update your insights accordingly.",
                recipient=self.last_manager
            )
            
            # Disable librarian agent after first feedback round if needed
            if conversation_id:
                record = self._load_conversation_record(conversation_id)
                if record["feedback_count"] >= 1 and not record["agent_limitations"]["librarian_disabled"]:
                    record["agent_limitations"]["librarian_disabled"] = True
                    self._save_conversation_record(conversation_id, record)
                    self._disable_librarian_agent()
            
            # Extract and format new responses
            new_messages = []
            for msg in self.last_groupchat.messages:
                if isinstance(msg, dict):
                    content = msg.get('content', '')
                    name = format_agent_name(msg.get('name', 'unknown'))
                else:
                    content = getattr(msg, 'content', '')
                    name = format_agent_name(getattr(msg, 'name', 'unknown'))
            
                if content and name != 'user_proxy':
                    html_content = markdown_to_html(content)
                    new_messages.append(f'''
                        <div class="agent-response bg-white rounded-lg shadow-sm p-6 mb-6">
                            <div class="flex items-center mb-4">
                                <div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                                    <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
                                    </svg>
                                </div>
                                <h3 class="text-xl font-semibold text-gray-800">{name}</h3>
                            </div>
                            <div class="pl-4 border-l-4 border-blue-100 prose prose-blue max-w-none">
                                {html_content}
                            </div>
                        </div>
                    ''')
            
                # Include feedback restrictions information
                feedback_info = ""
                if conversation_id:
                    record = self._load_conversation_record(conversation_id)
                    remaining = max(0, record["max_feedback_rounds"] - record["feedback_count"])
                    if remaining > 0:
                        feedback_info = f'<div class="bg-blue-50 p-3 rounded-lg mb-4 text-blue-700">You have {remaining} feedback rounds remaining.</div>'
                    else:
                        feedback_info = '<div class="bg-yellow-50 p-3 rounded-lg mb-4 text-yellow-700">You have reached the maximum number of feedback rounds.</div>'
                
                return feedback_info + ''.join(new_messages)

        except Exception as e:
            error_message = f"Error processing feedback: {str(e)}"
            logging.error(error_message)
            return f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">{error_message}</div>'
