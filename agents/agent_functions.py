from core import *
from agents.agent_factory import AgentFactory
import logging
logger = logging.getLogger(__name__)


class AgentFunctionHandler:
    """
    Handles execution of agent functions defined in agents.json.
    Actual execution of component methods from BusinessAnalyzer.
    """
    def __init__(self, analyzer: 'BusinessAnalyzer'):
        self.analyzer = analyzer
        self.logger = logging.getLogger(__name__)

    def execute_function(self, agent_name: str, message: Dict) -> Optional[Dict]:
        """
        Execute a function based on agent's function_map definition.
        
        Args:
            agent_name (str): Name of the agent requesting the function
            message (Dict): Message containing the function call details
            
        Returns:
            Optional[Dict]: Function execution result or None if execution fails
        """
        try:
            if 'function_call' not in message:
                return None

            # Get function call details
            func_call = message['function_call']
            func_name = func_call.get('name')
            
            # Find agent definition and function
            agent_def = AgentFactory.get_agent(agent_name)
            
            if not agent_def or 'function_map' not in agent_def:
                self.logger.warning(f"No function map for agent {agent_name}")
                return None

            func_def = agent_def['function_map'].get(func_name)
            if not func_def or 'implementation' not in func_def:
                self.logger.warning(f"No implementation for function {func_name}")
                return None

            # Parse implementation path (e.g., 'self.web_scraper.gather_articles' or 'self.get_web_articles')
            implementation = func_def['implementation']
            if not implementation.startswith('self.'):
                return None
                
            path = implementation[5:].split('.')
            if len(path) == 1:  # Direct method on analyzer: 'self.method_name'
                component = self.analyzer
                method_name = path[0]
                method = getattr(component, method_name, None)
            elif len(path) == 2:  # Method on component: 'self.component_name.method_name'
                component_name, method_name = path
                component = getattr(self.analyzer, component_name, None)
                method = getattr(component, method_name, None) if component else None
            else:
                return None

            # Get component and method from analyzer
            if not method:
                self.logger.warning(f"Method {method_name} not found")
                return None

            # Parse and execute with arguments
            try:
                args = json.loads(func_call['arguments']) if isinstance(func_call['arguments'], str) else func_call['arguments']
            except json.JSONDecodeError:
                args = {}
            
            # Check if this is a vector store operation through librarian
            is_vector_store_operation = False
            agent_instance = None
            vector_store_config = None
            
            # Find actual agent instance and its vector store config (if any)
            for agent in self.analyzer.all_agents:
                if agent.name == agent_name:
                    agent_instance = agent
                    if hasattr(agent, 'vector_store_config'):
                        vector_store_config = agent.vector_store_config
                        is_vector_store_operation = component_name == 'librarian'
                    break
            
            # If using a librarian function with a specific vector store
            if is_vector_store_operation and vector_store_config and hasattr(self.analyzer, 'librarian'):
                self.logger.info(f"Agent {agent_name} using librarian with vector store: {vector_store_config}")
                
                # Handle vector store specific operations
                if method_name == 'search' or method_name == 'query':
                    # Add vector store information to args
                    args['vector_store_type'] = vector_store_config.get('type', 'default')
                    args['collection'] = vector_store_config.get('collection', 'default')
                    self.logger.info(f"Vector store search parameters added: {args}")
            
            # Execute the method
            result = method(**args)
            return {'status': 'success', 'result': result}

        except Exception as e:
            self.logger.error(f"Error executing function {func_name}: {str(e)}")
            return None
