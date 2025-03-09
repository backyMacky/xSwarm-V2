"""
This module defines the AgentFactory class for managing AI assistant agents.
It provides functionalities to load, validate, create, and save agent definitions from a JSON configuration file.
"""

from core import *
from agents.librarian_agent import LibrarianAgent
import logging
import re
logger = logging.getLogger(__name__)


class AgentFactory:
    """
    A factory class for creating and managing AI assistant agents dynamically.
    
    This class provides centralized functionality for:
    - Loading and validating agent definitions from JSON configuration
    - Creating agent instances with appropriate configuration
    - Managing agent versions and capabilities
    - Handling agent updates and deletions
    
    The factory implements the singleton pattern to ensure consistent agent management
    across the application. It uses a JSON-based configuration system for flexibility
    and maintainability.

    Attributes:
        AGENT_FILE (str): Path to the JSON file containing agent definitions
        DEFAULT_VERSION (str): Default version string for agents without explicit versions
        REQUIRED_FIELDS (Dict): Mapping of required fields to their expected types
        REQUIRED_METADATA (Dict): Mapping of required metadata fields to their types
    """

    AGENT_FILE = 'agents/agents.json'
    DEFAULT_VERSION = '1.0'
    
    # Class-level constants for validation
    REQUIRED_FIELDS = {
        'name': str,
        'version': (str, float, int),
        'metadata': dict,
        'system_message': str
    }
    
    REQUIRED_METADATA = {
        'description': str,
        'tags': list,
        'tasks': list,
        'capabilities': list
    }

    @classmethod
    def load_and_validate_agents(cls) -> List[Dict]:
        """
        Loads and validates agent definitions from the configuration file.
        
        This method performs comprehensive validation including:
        - File existence and JSON format validation
        - Required field presence and type checking
        - Metadata validation
        - Function map validation if present
        
        Returns:
            List[Dict]: List of validated agent definitions
            
        Raises:
            FileNotFoundError: If the agent configuration file is not found
            json.JSONDecodeError: If the configuration file contains invalid JSON
            Exception: For other unexpected errors during loading/validation
        """
        logger = logging.getLogger(__name__)
        logger.info(f"Loading agent definitions from {cls.AGENT_FILE}")
        
        try:
            if not os.path.exists(cls.AGENT_FILE):
                logger.error(f"Agent configuration file not found: {cls.AGENT_FILE}")
                raise FileNotFoundError(f"Agent configuration file not found: {cls.AGENT_FILE}")

            with open(cls.AGENT_FILE, 'r', encoding='utf-8') as f:
                agents = json.load(f)
                
            validated_agents = []
            for agent in agents:
                try:
                    if cls.validate_agent(agent):
                        # Add timestamp for tracking
                        agent['_metadata'] = {
                            'last_validated': datetime.now().isoformat(),
                            'validation_status': 'valid'
                        }
                        validated_agents.append(agent)
                    else:
                        logger.warning(f"Invalid agent definition found: {agent.get('name', 'unknown')}")
                except Exception as validation_error:
                    logger.error(f"Error validating agent {agent.get('name', 'unknown')}: {str(validation_error)}")
                    continue
                    
            logger.info(f"Successfully loaded and validated {len(validated_agents)} agent definitions")
            return validated_agents
            
        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in agent configuration file: {str(e)}"
            logger.error(error_msg)
            raise json.JSONDecodeError(error_msg, e.doc, e.pos)
        except Exception as e:
            error_msg = f"Unexpected error loading agent definitions: {str(e)}"
            logger.error(error_msg)
            raise

    @staticmethod
    def validate_agent(agent: Dict) -> bool:
        """
        Performs comprehensive validation of an agent definition.
        
        Validates the following aspects:
        - Required fields presence and type correctness
        - Metadata completeness and validity
        - Function map structure and completeness (if present)
        - Version format and compatibility
        
        Args:
            agent (Dict): The agent definition dictionary to validate
            
        Returns:
            bool: True if the agent definition is valid, False otherwise
            
        Raises:
            ValueError: If the agent definition is fundamentally invalid
        """
        logger = logging.getLogger(__name__)
        
        try:
            # Basic structure validation
            if not isinstance(agent, dict):
                logger.error("Agent definition must be a dictionary")
                return False

            # Required fields validation
            for field, field_type in AgentFactory.REQUIRED_FIELDS.items():
                if field not in agent:
                    logger.warning(f"Missing required field '{field}'")
                    return False
                if not isinstance(agent[field], field_type):
                    logger.warning(f"Invalid type for field '{field}': expected {field_type}, got {type(agent[field])}")
                    return False

            # Metadata validation
            metadata = agent.get('metadata', {})
            for field, field_type in AgentFactory.REQUIRED_METADATA.items():
                if field not in metadata:
                    logger.warning(f"Missing required metadata field '{field}'")
                    return False
                if not isinstance(metadata[field], field_type):
                    logger.warning(f"Invalid type for metadata field '{field}'")
                    return False

            # Function map validation
            if 'function_map' in agent:
                if not isinstance(agent['function_map'], dict):
                    logger.warning("Invalid function_map type")
                    return False
                    
                for func_name, func_def in agent['function_map'].items():
                    required_func_fields = {'description', 'parameters', 'return'}
                    if not all(field in func_def for field in required_func_fields):
                        logger.warning(f"Missing required fields in function '{func_name}'")
                        return False
                        
                    # Validate parameter structure
                    if not isinstance(func_def['parameters'], dict):
                        logger.warning(f"Invalid parameters structure for function '{func_name}'")
                        return False

            # Version validation
            version = str(agent['version'])
            try:
                major, minor = version.split('.')[:2]
                float(f"{major}.{minor}")
            except (ValueError, IndexError):
                logger.warning(f"Invalid version format: {version}")
                return False

            return True
            
        except Exception as e:
            logger.error(f"Validation error: {str(e)}")
            return False

    @classmethod
    def get_agent(cls, agent_name: str, version: Optional[str] = None) -> Optional[Dict]:
        """
        Retrieves a specific agent definition with version control support.
        
        This method implements smart version handling:
        - Returns exact version match if version is specified
        - Returns latest version if no version is specified
        - Implements semantic versioning comparison
        
        Args:
            agent_name (str): Name of the agent to retrieve
            version (Optional[str]): Specific version to retrieve, defaults to latest
            
        Returns:
            Optional[Dict]: The agent definition if found, None otherwise
            
        Raises:
            ValueError: If the agent name is invalid
        """
        if not agent_name or not isinstance(agent_name, str):
            raise ValueError("Invalid agent name")
            
        agents = cls.load_and_validate_agents()
        matching_agents = [
            agent for agent in agents
            if agent['name'].lower() == agent_name.lower()
        ]
        
        if not matching_agents:
            return None
            
        if version:
            # Exact version match
            exact_match = next(
                (agent for agent in matching_agents if str(agent['version']) == str(version)),
                None
            )
            if exact_match:
                return exact_match
                
            # Try semantic version matching
            try:
                requested_version = float(version)
                compatible_agents = [
                    agent for agent in matching_agents
                    if float(str(agent['version'])) >= requested_version
                ]
                if compatible_agents:
                    return min(compatible_agents, key=lambda x: float(str(x['version'])))
            except ValueError:
                pass
                
            return None
            
        # Return latest version
        return max(
            matching_agents,
            key=lambda x: float(str(x['version']))
        )

    @classmethod
    def create_agent(cls, agent_def: Dict, config: Config) -> Optional[autogen.AssistantAgent]:
        """
        Create an agent instance based on the provided agent definition.
        
        Args:
            agent_def: Agent definition dictionary
            config: Configuration object
            
        Returns:
            Optional[autogen.AssistantAgent]: Created agent or None if creation fails
        """
        if not cls.validate_agent(agent_def):
            logger.error(f"Invalid agent definition: {agent_def.get('name', 'unknown')}")
            return None
            
        try:
            name = str(agent_def['name']).lower()
            system_message = agent_def['system_message']
            
            # Create specific agent types based on name
            if name == 'librarian':
                if not all(hasattr(config, attr) for attr in ['llm_config', 'openai_assistant', 'ASSISTANT_ID', 'VECTOR_STORE_IDS']):
                    raise ValueError("Missing required configuration for Librarian agent")
                try:
                    assistant_info = config.openai_assistant.client.beta.assistants.retrieve(
                        assistant_id=config.ASSISTANT_ID
                    )
                    logger.info(f"Assistant verified: {assistant_info}")
                except Exception as e:
                    logger.error(f"Assistant verification failed: {str(e)}")
                    raise ValueError("Invalid or unregistered ASSISTANT_ID provided in configuration")
    
                agent = LibrarianAgent(
                    name=name,
                    llm_config=config.llm_config,
                    system_message=system_message,
                    openai_assistant=config.openai_assistant,
                    assistant_id=config.ASSISTANT_ID,
                    vector_store_ids=config.VECTOR_STORE_IDS,
                    config=config  # Make sure we pass config to LibrarianAgent
                )
            else:
                if not hasattr(config, 'llm_config'):
                    raise ValueError("Missing required llm_config in configuration")
                    
                agent = autogen.AssistantAgent(
                    name=name,
                    llm_config=config.llm_config,
                    system_message=system_message
                )
                
                # Check if this agent needs vector store access through a librarian
                if 'api_config' in agent_def and 'vector_store' in agent_def['api_config']:
                    vector_store_config = agent_def['api_config']['vector_store']
                    logger.info(f"Agent {name} requires vector store access: {vector_store_config}")
                    
                    # Store vector store configuration on the agent for AgentFunctionHandler to use
                    agent.vector_store_config = vector_store_config
                
            logger.info(f"Successfully created agent '{name}' version '{agent_def['version']}'")
            
            # If this is a regular AssistantAgent (not a LibrarianAgent), add the termination function
            if isinstance(agent, autogen.AssistantAgent) and not isinstance(agent, LibrarianAgent):
                # Define termination message check function
                def is_termination_msg(message: Dict) -> bool:
                    """Check if the message should trigger termination"""
                    # Add a small delay to allow agents to complete their responses
                    import time
                    time.sleep(2)
                    
                    # Check if the message contains the termination keyword
                    if "TERMINATE" in message.get("content", ""):
                        return True
                    return False
                
                # Set the termination function on the agent
                agent.is_termination_msg = is_termination_msg
            
            hash_input = f"{agent_def['name']}_{agent_def['version']}_{system_message}"
            config_hash = hashlib.md5(hash_input.encode()).hexdigest()
        
            agent._metadata = {
                'created_at': datetime.now().isoformat(),
                'version': agent_def['version'],
                'config_hash': config_hash
            }
            
            return agent
            
        except Exception as e:
            error_msg = f"Error creating agent '{agent_def.get('name', 'unknown')}': {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg) from e

    @classmethod
    def save_agents(cls, agents: List[Dict]) -> bool:
        """
        Saves agent definitions back to the configuration file.
        
        This method implements:
        - Pre-save validation of all agents
        - Atomic file writing
        - Backup creation
        - Error recovery
        
        Args:
            agents (List[Dict]): List of agent definitions to save
            
        Returns:
            bool: True if save successful, False otherwise
            
        Raises:
            IOError: If file operations fail
            ValueError: If agent validation fails
        """
        logger = logging.getLogger(__name__)
        
        if not isinstance(agents, list):
            raise ValueError("Agents parameter must be a list")
            
        try:
            # Validate all agents before saving
            validated_agents = []
            for agent in agents:
                if cls.validate_agent(agent):
                    # Add save metadata
                    agent['_metadata'] = {
                        'last_saved': datetime.now().isoformat(),
                        'validation_status': 'valid'
                    }
                    validated_agents.append(agent)
                else:
                    logger.warning(f"Agent '{agent.get('name', 'unknown')}' failed validation")
            
            if len(validated_agents) != len(agents):
                logger.warning(f"{len(agents) - len(validated_agents)} agents failed validation")
            
            if not validated_agents:
                raise ValueError("No valid agents to save")
                
            # Create backup of existing file
            if os.path.exists(cls.AGENT_FILE):
                backup_path = f"{cls.AGENT_FILE}.bak"
                os.replace(cls.AGENT_FILE, backup_path)
                logger.info(f"Created backup at {backup_path}")
            
            # Write new file atomically
            temp_path = f"{cls.AGENT_FILE}.tmp"
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(validated_agents, f, indent=4)
            os.replace(temp_path, cls.AGENT_FILE)
            
            logger.info(f"Successfully saved {len(validated_agents)} agent definitions")
            return True
            
        except Exception as e:
            error_msg = f"Error saving agent definitions: {str(e)}"
            logger.error(error_msg)
            
            # Attempt to restore from backup
            backup_path = f"{cls.AGENT_FILE}.bak"
            if os.path.exists(backup_path):
                try:
                    os.replace(backup_path, cls.AGENT_FILE)
                    logger.info("Restored from backup after save failure")
                except Exception as restore_error:
                    logger.error(f"Failed to restore from backup: {str(restore_error)}")
            
            raise IOError(error_msg) from e

    @classmethod
    def get_default_agents(cls) -> List[Dict]:
        """
        Returns a list of default agent configurations for business analysis.
        
        Returns:
            List[Dict]: List of default agent configurations
        """
        try:
            # Load all agents
            agents = cls.load_agents()
            
            # Filter to get default business analysis agents
            default_agents = []
            default_agent_names = [
                "business_analyst", 
                "strategy_advisor", 
                "financial_analyst", 
                "market_researcher",
                "risk_mitigator"
            ]
            
            for agent in agents:
                if agent.get('name') in default_agent_names:
                    default_agents.append({
                        'name': agent.get('name'),
                        'version': agent.get('version', cls.DEFAULT_VERSION)
                    })
            
            # If we couldn't find all the default agents, log a warning
            if len(default_agents) < len(default_agent_names):
                missing = set(default_agent_names) - {a.get('name') for a in default_agents}
                logger.warning(f"Could not find all default agents. Missing: {missing}")
            
            return default_agents
            
        except Exception as e:
            logger.error(f"Error getting default agents: {str(e)}")
            # Return a minimal set of agents if we can't load from file
            return [
                {'name': 'business_analyst', 'version': cls.DEFAULT_VERSION},
                {'name': 'strategy_advisor', 'version': cls.DEFAULT_VERSION}
            ]

    @classmethod
    def create_conversation_manager(cls, agents, user_proxy, max_round=30):
        """
        Creates a conversation manager for the given agents.
        
        Args:
            agents (List): List of agent instances
            user_proxy: User proxy agent instance 
            max_round (int): Maximum conversation rounds
            
        Returns:
            The conversation manager object
        """
        try:
            import autogen
            
            # Create the groupchat manager
            manager = autogen.GroupChatManager(
                groupchat=autogen.GroupChat(
                    agents=agents,
                    messages=[],
                    max_round=max_round
                ),
                llm_config=None  # No LLM config needed for manager
            )
            
            logger.info(f"Created conversation manager with {len(agents)} agents and max_round={max_round}")
            return manager
            
        except Exception as e:
            error_msg = f"Error creating conversation manager: {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg) from e

    @classmethod
    def create_group_chat(cls, agents, user_proxy, messages=None, max_round=30):
        """
        Creates a group chat for the given agents.
        
        Args:
            agents (List): List of agent instances
            user_proxy: User proxy agent instance
            messages (List, optional): Initial messages for the group chat
            max_round (int): Maximum conversation rounds
            
        Returns:
            The group chat object
        """
        try:
            import autogen
            
            # Create the group chat
            groupchat = autogen.GroupChat(
                agents=agents,
                messages=messages or [],
                max_round=max_round
            )
            
            logger.info(f"Created group chat with {len(agents)} agents, {len(messages) if messages else 0} messages, and max_round={max_round}")
            return groupchat
            
        except Exception as e:
            error_msg = f"Error creating group chat: {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg) from e
            
    @classmethod
    def run_chat(cls, manager, groupchat, initial_message):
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
            from markdown import markdown as markdown_to_html
            
            # Get the user proxy from the groupchat agents
            user_proxy = next((agent for agent in groupchat.agents if isinstance(agent, autogen.UserProxyAgent)), None)
            if not user_proxy:
                raise ValueError("No UserProxyAgent found in groupchat agents")
            
            # Ensure the group chat is properly initialized with agents
            if not groupchat.agents or len(groupchat.agents) < 2:  # Need at least user_proxy and one agent
                raise ValueError("Group chat must have at least one agent besides user_proxy")
                
            # Log the initial setup
            logger.info(f"Starting group chat with {len(groupchat.agents)} agents")
            for agent in groupchat.agents:
                agent_name = getattr(agent, 'name', str(agent))
                logger.info(f"Agent participating: {agent_name}")
            
            # Run the chat synchronously
            raw_result = user_proxy.initiate_chat(
                manager,
                message=initial_message,
                clear_history=False  # Keep any existing messages (like system message)
            )
            
            # Log all messages in the group chat
            logger.info("\n=== Group Chat Messages ===")
            for message in groupchat.messages:
                if isinstance(message, dict):
                    name = message.get("name", "unknown")
                    role = message.get("role", "")
                    content = message.get("content", "")
                    timestamp = message.get("timestamp", datetime.now().isoformat())
                else:
                    name = getattr(message, 'name', 'unknown')
                    role = getattr(message, 'role', '')
                    content = getattr(message, 'content', '')
                    timestamp = getattr(message, 'timestamp', datetime.now().isoformat())
                
                logger.info(f"[{timestamp}] {role} ({name}): {content}")
            
            # Process messages into HTML results
            results = []
            current_agent = None
            current_messages = []

            for message in groupchat.messages:
                # Extract message properties consistently
                if isinstance(message, dict):
                    role = message.get("role", "")
                    name = cls.format_agent_name(message.get("name", "unknown"))
                    content = message.get("content", "")
                else:
                    role = getattr(message, 'role', '')
                    name = cls.format_agent_name(getattr(message, 'name', 'unknown'))
                    content = getattr(message, 'content', '')

                # Skip user_proxy messages, system messages, and empty content
                if role in ["user_proxy", "system", "manager"] or not content.strip():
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
                        f'<h3 class="text-xl font-semibold text-gray-800">{current_agent}</h3>'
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

            # Process the last agent's messages if any
            if current_agent and current_messages:
                combined_content = "\n\n".join(current_messages)
                html_content = markdown_to_html(combined_content)
                
                results.append(
                    f'<div class="agent-response bg-white rounded-lg shadow-sm p-6 mb-6">'
                    f'<div class="flex items-center mb-4">'
                    f'<div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">'
                    f'<svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">'
                    f'<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="{svg_path}"/>'
                    f'</svg>'
                    f'</div>'
                    f'<h3 class="text-xl font-semibold text-gray-800">{current_agent}</h3>'
                    f'</div>'
                    f'<div class="pl-4 border-l-4 border-blue-100 prose prose-blue max-w-none">'
                    f'{html_content}'
                    f'</div>'
                    f'</div>'
                )
            
            if not results:
                logger.warning("No valid messages were processed from the group chat")
                results.append(
                    '<div class="alert alert-warning">'
                    'No messages were generated by the agents. This might indicate an issue with the conversation flow.'
                    '</div>'
                )
            
            logger.info(f"Group chat completed successfully with {len(results)} processed messages")
            return results, raw_result
            
        except Exception as e:
            error_msg = f"Error running group chat: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

    @staticmethod
    def format_agent_name(name: str) -> str:
        """Format agent name for consistent display."""
        if not name:
            return "unknown"
        # Remove any special prefixes
        name = re.sub(r'^(assistant_|agent_)', '', name.lower())
        # Capitalize words
        return ' '.join(word.capitalize() for word in name.split('_'))

    @classmethod
    async def run_chat_async(cls, manager, groupchat, initial_message):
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
        
        Example Usage (NO HTML Processing):
            # For async operations WITHOUT HTML processing:
            result = await AgentFactory.run_chat_async(manager, groupchat, initial_message)
            
            # If you need HTML processing, use the synchronous version instead:
            # result = AgentFactory.run_chat(manager, groupchat, initial_message)
            # html_results = process_messages_to_html(groupchat.messages)  # Do HTML processing after
        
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
            
            def run_manager_in_thread():
                try:
                    # Get the user proxy from the groupchat agents
                    user_proxy = next((agent for agent in groupchat.agents if isinstance(agent, autogen.UserProxyAgent)), None)
                    if not user_proxy:
                        raise ValueError("No UserProxyAgent found in groupchat agents")
                    
                    # Run chat only - NO HTML processing here
                    return user_proxy.initiate_chat(
                        manager,
                        message=initial_message
                    )
                except Exception as e:
                    logger.error(f"Error in user_proxy.initiate_chat: {str(e)}", exc_info=True)
                    return None
            
            # Run the manager in a thread pool to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, run_manager_in_thread)
            
            # Log all messages in the group chat
            logger.info("=== Group Chat Messages (Async) ===")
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
                
                logger.info(f"[{timestamp}] {role} ({name}): {content}")
            
            logger.info("Async group chat completed successfully")
            return result
            
        except Exception as e:
            error_msg = f"Error running async group chat: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e