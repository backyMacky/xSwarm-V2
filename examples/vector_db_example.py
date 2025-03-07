"""
Vector Database Example

This example demonstrates how agents can use different vector stores through the LibrarianAgent.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Add parent directory to path to import from project
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import Config
from services.openai import OpenAIAssistant
from agents.librarian_agent import LibrarianAgent
from agents.agent_factory import AgentFactory
from services.business_analyzer import BusinessAnalyzer

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """
    Run the vector database example.
    """
    # Load environment variables
    load_dotenv()
    
    # Initialize configuration
    config = Config()
    
    # Initialize OpenAI settings
    config.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    config.ASSISTANT_ID = os.getenv("ASSISTANT_ID", "")
    config.VECTOR_STORE_IDS = os.getenv("VECTOR_STORE_IDS", "").split(",")
    
    # Configure vector databases
    config.VECTOR_DB_CONFIG = {
        "weaviate": {
            "url": os.getenv("WEAVIATE_URL", "http://localhost:8080"),
            "api_key": os.getenv("WEAVIATE_API_KEY", ""),
            "auto_register": True
        },
        "airweave": {
            "host": os.getenv("AIRWEAVE_HOST", "localhost"),
            "port": int(os.getenv("AIRWEAVE_PORT", "6333")),
            "auto_register": True
        }
    }
    
    # Add Qdrant configuration if configured
    if os.getenv("QDRANT_HOST"):
        config.VECTOR_DB_CONFIG["qdrant"] = {
            "host": os.getenv("QDRANT_HOST", "localhost"),
            "port": int(os.getenv("QDRANT_PORT", "6333")),
            "auto_register": True
        }
    
    # Configure AutoGen
    config.llm_config = {
        "config_list": [
            {
                "model": "gpt-4",
                "api_key": config.OPENAI_API_KEY
            }
        ]
    }
    
    # Enable librarian
    config.LIBRARIAN_ENABLED = True
    
    # Initialize OpenAI assistant
    config.openai_assistant = OpenAIAssistant(config.OPENAI_API_KEY)
    
    # Create business analyzer
    analyzer = BusinessAnalyzer(config)
    
    # Get librarian agent from analyzer
    librarian = analyzer.librarian
    
    if not librarian:
        logger.error("Librarian agent is not enabled or unavailable")
        return
    
    # Enable file search with all vector stores
    librarian.enable_file_search()
    
    # Display available vector stores and collections
    vector_stores = librarian.get_available_vector_stores()
    logger.info(f"Available vector stores: {vector_stores}")
    
    # Example scenario: Create a research agent that uses a specific vector store
    # 1. Load agent definitions
    AgentFactory.load_agents()
    
    # 2. Get agent definition
    research_agent_def = AgentFactory.get_agent("research_analyst")
    if not research_agent_def:
        logger.error("Research analyst agent definition not found")
        return
    
    # 3. Add vector store configuration to agent definition
    if "api_config" not in research_agent_def:
        research_agent_def["api_config"] = {}
    
    # Configure to use Weaviate with a specific collection
    research_agent_def["api_config"]["vector_store"] = {
        "type": "weaviate",
        "collection": "Articles"
    }
    
    # 4. Create the agent
    research_agent = AgentFactory.create_agent(research_agent_def, config)
    
    # 5. Add the agent to the analyzer
    analyzer.all_agents.append(research_agent)
    
    # 6. Demonstrate agent using LibrarianAgent's vector store functions
    query = "What are the latest trends in artificial intelligence?"
    
    logger.info(f"Research agent querying: {query}")
    
    # Function call simulation
    search_result = librarian.search(
        query=query,
        vector_store_type="weaviate",
        collection="Articles",
        limit=5
    )
    
    logger.info(f"Search results: {search_result}")
    
    answer = librarian.query(
        question=query,
        vector_store_type="weaviate",
        collection="Articles"
    )
    
    logger.info(f"Query answer: {answer}")
    
    # 7. Another example with a different vector store
    if "airweave" in vector_stores:
        logger.info("Querying Airweave vector store...")
        
        airweave_result = librarian.search(
            query=query,
            vector_store_type="airweave",
            collection=vector_stores["airweave"][0] if vector_stores["airweave"] else "default",
            limit=3
        )
        
        logger.info(f"Airweave results: {airweave_result}")
    
    # 8. Using OpenAI's default vector store
    logger.info("Querying OpenAI vector store...")
    
    openai_result = librarian.search(
        query=query,
        vector_store_type="openai",
        limit=3
    )
    
    logger.info(f"OpenAI results: {openai_result}")
    
    logger.info("Vector database example completed successfully")

if __name__ == "__main__":
    main() 