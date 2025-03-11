"""
This module defines the AgentFactory class for managing AI assistant agents.
It provides functionalities to load, validate, create, and save agent definitions from a JSON configuration file.
"""

from core import *
from agents.librarian_agent import LibrarianAgent
import logging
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
        Loads and validates agent definitions from the database or falls back to the configuration file.

        Returns:
            List[Dict]: List of validated agent definitions
        """
        logger = logging.getLogger(__name__)

        try:
            # Try to load from database first
            from database.db_config import get_db_session
            from database.models import Agent

            session = get_db_session()
            try:
                db_agents = Agent.get_all(session)
                if db_agents:
                    agents = []
                    for agent in db_agents:
                        agent_dict = {
                            'name': agent.name,
                            'version': agent.version,
                            'metadata': agent.metadata,
                            'system_message': agent.system_message,
                            'function_map': agent.function_map,
                            'api_config': agent.api_config,
                            '_metadata': {
                                'last_validated': datetime.now().isoformat(),
                                'validation_status': 'valid',
                                'source': 'database'
                            }
                        }
                        agents.append(agent_dict)

                    logger.info(f"Loaded {len(agents)} agent definitions from the database")
                    return agents
            except Exception as db_error:
                logger.warning(f"Database agent loading failed: {str(db_error)}, falling back to file")
            finally:
                session.close()

            # Fall back to file-based loading if database failed or returned no agents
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
                            'validation_status': 'valid',
                            'source': 'file'
                        }
                        validated_agents.append(agent)
                    else:
                        logger.warning(f"Invalid agent definition found: {agent.get('name', 'unknown')}")
                except Exception as validation_error:
                    logger.error(f"Error validating agent {agent.get('name', 'unknown')}: {str(validation_error)}")
                    continue

            logger.info(f"Successfully loaded and validated {len(validated_agents)} agent definitions from file")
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
        Saves agent definitions to the database and optionally to the configuration file as backup.
        
        Args:
            agents (List[Dict]): List of agent definitions to save
            
        Returns:
            bool: True if save successful, False otherwise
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
            
            # Save to database
            try:
                from database.db_config import get_db_session
                from database.models import Agent
                
                session = get_db_session()
                try:
                    for agent_data in validated_agents:
                        Agent.create_or_update(session, agent_data)
                    
                    logger.info(f"Successfully saved {len(validated_agents)} agent definitions to database")
                except Exception as db_error:
                    logger.error(f"Error saving to database: {str(db_error)}")
                    session.rollback()
                    raise
                finally:
                    session.close()
            except ImportError:
                logger.warning("Database modules not available, falling back to file-based saving")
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
                
                logger.info(f"Successfully saved {len(validated_agents)} agent definitions to file")
                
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