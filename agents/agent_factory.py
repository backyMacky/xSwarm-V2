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
        Loads and validates agent definitions from the database with enhanced fallback.

        This method performs comprehensive validation including:
        - Primary database access with robust error handling
        - Secondary file-based fallback with detailed logging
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
        logger.info(f"Loading agent definitions")

        try:
            # Try to get agents from the database first
            try:
                # Check if the database is available
                from database.connection import engine
                if engine is None:
                    raise ImportError("Database engine is not initialized")

                # Query the database directly for better error handling
                from sqlalchemy import text
                from database.connection import SessionLocal

                db = SessionLocal()
                try:
                    # Check if agents table exists
                    db.execute(text("SELECT 1 FROM agents LIMIT 1"))

                    # Query all active agents
                    result = db.execute(text("SELECT * FROM agents WHERE is_active = true"))
                    rows = result.fetchall()

                    if rows:
                        agents = []
                        for row in rows:
                            try:
                                # Parse meta_info properly, handling both dict and string types
                                meta_info = row.meta_info
                                if isinstance(meta_info, str):
                                    meta_info = json.loads(meta_info)
                                elif not isinstance(meta_info, dict):
                                    meta_info = {}

                                # Parse function_map properly
                                function_map = row.function_map
                                if isinstance(function_map, str):
                                    function_map = json.loads(function_map)
                                elif not isinstance(function_map, dict):
                                    function_map = {}

                                # Parse api_config properly
                                api_config = row.api_config
                                if isinstance(api_config, str):
                                    api_config = json.loads(api_config)
                                elif not isinstance(api_config, dict):
                                    api_config = {}

                                # Convert row to dictionary with proper type handling
                                agent = {
                                    'name': row.name,
                                    'version': row.version,
                                    'system_message': row.system_message,
                                    'metadata': {
                                        'description': row.description if isinstance(row.description, (str, type(None))) else str(row.description),
                                        'tags': meta_info.get('tags', []),
                                        'capabilities': meta_info.get('capabilities', []),
                                        'tasks': meta_info.get('tasks', [])
                                    },
                                    'function_map': function_map,
                                    'api_config': api_config
                                }
                                agents.append(agent)
                            except Exception as row_error:
                                logger.warning(f"Error processing agent from database: {str(row_error)}")
                                continue

                        logger.info(f"Loaded {len(agents)} agent definitions from database")

                        # Apply validation
                        validated_agents = []
                        for agent in agents:
                            try:
                                if cls.validate_agent(agent):
                                    # Add timestamp for tracking
                                    agent['_metadata'] = {
                                        'last_validated': datetime.now().isoformat(),
                                        'validation_status': 'valid',
                                        'source': 'database'
                                    }
                                    validated_agents.append(agent)
                                else:
                                    logger.warning(f"Invalid agent definition found: {agent.get('name', 'unknown')}")
                            except Exception as validation_error:
                                logger.error(f"Error validating agent {agent.get('name', 'unknown')}: {str(validation_error)}")
                                continue
                            
                        logger.info(f"Successfully loaded and validated {len(validated_agents)} agent definitions from database")
                        return validated_agents
                finally:
                    db.close()

            except (ImportError, Exception) as db_error:
                logger.warning(f"Failed to load agents from database: {str(db_error)}")
                logger.info("Falling back to file-based agent definitions")

            # Fall back to file-based agents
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

            # Migrate agents to database in the background
            try:
                cls._migrate_agents_to_db(validated_agents)
            except Exception as e:
                logger.warning(f"Failed to migrate agents to database: {str(e)}")

            return validated_agents

        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in agent configuration file: {str(e)}"
            logger.error(error_msg)
            raise json.JSONDecodeError(error_msg, e.doc, e.pos)
        except Exception as e:
            error_msg = f"Unexpected error loading agent definitions: {str(e)}"
            logger.error(error_msg)
            raise


    @classmethod
    def _migrate_agents_to_db(cls, agents: List[Dict]) -> None:
        """Migrate agents to database if possible."""
        try:
            # Import database modules
            from database.connection import engine, SessionLocal
            from sqlalchemy import text

            if engine is None:
                return

            db = SessionLocal()
            try:
                # Check if agents table exists
                try:
                    db.execute(text("SELECT 1 FROM agents LIMIT 1"))
                except Exception:
                    # Table doesn't exist yet
                    return

                # Migrate each agent
                migrated_count = 0
                for agent in agents:
                    try:
                        name = agent.get('name')
                        version = str(agent.get('version', '1.0'))

                        if not name:
                            logger.warning("Skipping agent with missing name")
                            continue
                        
                        # Check if agent already exists
                        result = db.execute(
                            text("SELECT id FROM agents WHERE name = :name AND version = :version"),
                            {"name": name, "version": version}
                        )
                        if result.fetchone():
                            continue

                        # Insert new agent
                        metadata = agent.get('metadata', {})

                        # Ensure metadata is a dict
                        if not isinstance(metadata, dict):
                            metadata = {}

                        # Format the meta_info field correctly
                        meta_info = json.dumps({
                            "tags": metadata.get('tags', []),
                            "capabilities": metadata.get('capabilities', []),
                            "tasks": metadata.get('tasks', [])
                        })

                        # Ensure function_map and api_config are serializable
                        function_map = agent.get('function_map', {})
                        if not isinstance(function_map, dict):
                            function_map = {}

                        api_config = agent.get('api_config', {})
                        if not isinstance(api_config, dict):
                            api_config = {}

                        db.execute(
                            text("""
                                INSERT INTO agents 
                                (name, version, system_message, description, meta_info, function_map, api_config, is_active)
                                VALUES (:name, :version, :system_message, :description, :meta_info, :function_map, :api_config, :is_active)
                            """),
                            {
                                "name": name,
                                "version": version,
                                "system_message": agent.get('system_message', ''),
                                "description": metadata.get('description', ''),
                                "meta_info": meta_info,
                                "function_map": json.dumps(function_map),
                                "api_config": json.dumps(api_config),
                                "is_active": True
                            }
                        )

                        migrated_count += 1

                    except Exception as e:
                        logger.warning(f"Error migrating agent {agent.get('name', 'unknown')}: {str(e)}")
                        continue
                    
                if migrated_count > 0:
                    db.commit()
                    logger.info(f"Migrated {migrated_count} agents to database")

            except Exception as e:
                db.rollback()
                logger.warning(f"Error migrating agents to database: {str(e)}")
            finally:
                db.close()
        except ImportError:
            # Database module not available
            pass
        except Exception as e:
            logger.warning(f"Error during agent migration attempt: {str(e)}")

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

            # Metadata validation with improved type handling
            metadata = agent.get('metadata', {})
            for field, field_type in AgentFactory.REQUIRED_METADATA.items():
                if field not in metadata:
                    logger.warning(f"Missing required metadata field '{field}'")
                    return False

                # Special handling for description field, which might be None or empty string in DB
                if field == 'description':
                    if not isinstance(metadata[field], (str, type(None))):
                        logger.warning(f"Invalid type for metadata field '{field}': expected str or None, got {type(metadata[field])}")
                        return False
                elif not isinstance(metadata[field], field_type):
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
        Creates an agent instance from a validated definition.
        
        This method handles:
        - Definition validation
        - Agent type-specific instantiation
        - Configuration application
        - Error handling and logging
        
        Args:
            agent_def (Dict): The validated agent definition
            config (Config): Configuration object containing necessary parameters
            
        Returns:
            Optional[autogen.AssistantAgent]: Created agent instance if successful
            
        Raises:
            ValueError: If the agent definition is invalid
            RuntimeError: If agent creation fails
        """
        logger = logging.getLogger(__name__)
        
        if not cls.validate_agent(agent_def):
            raise ValueError("Invalid agent definition provided")
            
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
                    vector_store_ids=config.VECTOR_STORE_IDS
                )
            else:
                if not hasattr(config, 'llm_config'):
                    raise ValueError("Missing required llm_config in configuration")
                    
                agent = autogen.AssistantAgent(
                    name=name,
                    llm_config=config.llm_config,
                    system_message=system_message
                )
                
            logger.info(f"Successfully created agent '{name}' version '{agent_def['version']}'")
            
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