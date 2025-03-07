
"""
Vector Database Connector Example

This example demonstrates how to use the vector database connector system
for various operations across different vector database backends.
"""

import os
import sys
import logging
import numpy as np
from typing import Dict, List, Any

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import vector database components
from services.vector_db import get_connector, parse_vector_store_ids


def generate_random_embeddings(count: int, dimension: int) -> List[List[float]]:
    """Generate random embeddings for testing."""
    return [list(np.random.rand(dimension).astype(float)) for _ in range(count)]


def example_weaviate_operations():
    """Example operations with Weaviate."""
    logger.info("=== Weaviate Connector Example ===")
    
    # Configuration for Weaviate
    weaviate_config = {
        "url": "http://localhost:8080",  # Replace with your Weaviate instance URL
        "api_key": "your-api-key",       # Replace with your API key if required
        "timeout": 60
    }
    
    # Create the connector
    try:
        weaviate_connector = get_connector("weaviate", weaviate_config)
        logger.info("Created Weaviate connector")
    except ImportError:
        logger.error("Failed to create Weaviate connector: weaviate-client not installed")
        return
    
    # Connect to Weaviate
    if not weaviate_connector.connect():
        logger.error("Failed to connect to Weaviate")
        return
    
    logger.info("Connected to Weaviate")
    
    # List existing collections
    collections = weaviate_connector.list_collections()
    logger.info(f"Existing collections: {collections}")
    
    # Create a test collection
    test_collection = "TestCollection"
    embedding_dim = 384  # Example dimension, adjust based on your embedding model
    
    weaviate_connector.create_collection(
        collection_name=test_collection,
        dimension=embedding_dim,
        description="Test collection for demonstration",
        properties=[
            {
                "name": "title",
                "dataType": ["string"]
            },
            {
                "name": "content",
                "dataType": ["text"]
            },
            {
                "name": "category",
                "dataType": ["string"]
            }
        ]
    )
    logger.info(f"Created collection: {test_collection}")
    
    # Generate test embeddings and metadata
    num_vectors = 5
    vectors = generate_random_embeddings(num_vectors, embedding_dim)
    metadata = [
        {"title": f"Document {i}", "content": f"Content for document {i}", "category": f"Category {i % 3}"}
        for i in range(num_vectors)
    ]
    
    # Insert vectors
    ids = weaviate_connector.insert(
        collection_name=test_collection,
        vectors=vectors,
        metadata=metadata
    )
    logger.info(f"Inserted {len(ids)} vectors with IDs: {ids}")
    
    # Search for similar vectors
    query_vector = vectors[0]  # Use the first vector as query example
    search_results = weaviate_connector.search(
        collection_name=test_collection,
        query_vector=query_vector,
        limit=3,
        filter_dict={"category": "Category 0"}
    )
    
    logger.info(f"Search results: {len(search_results)} found")
    for i, result in enumerate(search_results):
        logger.info(f"Result {i+1}: ID={result.get('id')}, Distance={result.get('distance')}")
        logger.info(f"Metadata: {result.get('metadata')}")
    
    # Get vector store ID for OpenAI integration
    vector_store_id = weaviate_connector.get_vector_store_id(test_collection)
    logger.info(f"Vector store ID for {test_collection}: {vector_store_id}")
    
    # Delete the test collection when done
    weaviate_connector.delete_collection(test_collection)
    logger.info(f"Deleted collection: {test_collection}")
    
    # Verify health check
    health = weaviate_connector.health_check()
    logger.info(f"Health check: {health}")
    
    # Disconnect
    weaviate_connector.disconnect()
    logger.info("Disconnected from Weaviate")


def example_multiple_db_operations():
    """Example of working with multiple vector databases."""
    logger.info("=== Multiple Vector DB Example ===")
    
    # Configuration with multiple databases
    config = {
        "vector_databases": {
            "weaviate": {
                "url": "http://localhost:8080",
                "api_key": "your-weaviate-key"
            },
            "airweave": {
                "url": "http://localhost:8081",
                "api_key": "your-airweave-key"
            }
        }
    }
    
    # Get all vector store IDs across databases
    try:
        from services.vector_db import get_vector_store_ids
        vector_store_ids = get_vector_store_ids(config)
        logger.info(f"Retrieved vector store IDs: {vector_store_ids}")
    except Exception as e:
        logger.error(f"Failed to get vector store IDs: {str(e)}")


def example_librarian_agent_integration():
    """Example of integrating with LibrarianAgent."""
    logger.info("=== LibrarianAgent Integration Example ===")
    
    try:
        # This is a simplified example
        from agents.librarian_agent import LibrarianAgent
        from core import Config
        
        # Create a configuration object
        config = Config()
        
        # Set up vector database configuration
        config.VECTOR_DB_CONFIG = {
            "weaviate": {
                "url": "http://localhost:8080",
                "api_key": "your-weaviate-key",
                "auto_register": True
            }
        }
        
        # Create a librarian agent (simplified example)
        librarian = LibrarianAgent(
            name="librarian",
            llm_config={"config_list": [{"model": "gpt-4", "api_key": "your-openai-key"}]},
            system_message="You are a helpful librarian assistant.",
            openai_assistant=None,
            assistant_id="your-assistant-id",
            vector_store_ids=[],  # Will be populated automatically
            config=config
        )
        
        # Enable file search
        librarian.enable_file_search()
        logger.info("Enabled file search with vector stores")
        
        # Get available vector stores
        vector_stores = librarian.get_available_vector_stores()
        logger.info(f"Available vector stores: {vector_stores}")
        
        # Example search (this would normally require actual documents and embeddings)
        results = librarian.search(
            query="business strategy",
            vector_store_type="weaviate",
            collection="Articles",
            limit=3
        )
        logger.info(f"Search results count: {len(results)}")
        
    except ImportError as e:
        logger.error(f"Failed to import LibrarianAgent: {str(e)}")
    except Exception as e:
        logger.error(f"Error in LibrarianAgent example: {str(e)}")


def example_context_manager():
    """Example of using the connector as a context manager."""
    logger.info("=== Context Manager Example ===")
    
    weaviate_config = {
        "url": "http://localhost:8080",
        "api_key": "your-api-key"
    }
    
    try:
        # Using the connector as a context manager
        with get_connector("weaviate", weaviate_config) as connector:
            logger.info("Connected to Weaviate using context manager")
            
            # List collections
            collections = connector.list_collections()
            logger.info(f"Collections: {collections}")
            
            # Context manager will automatically disconnect when exiting the block
    except Exception as e:
        logger.error(f"Error in context manager example: {str(e)}")


if __name__ == "__main__":
    try:
        # Run examples
        example_weaviate_operations()
        example_multiple_db_operations()
        example_librarian_agent_integration()
        example_context_manager()
        
    except Exception as e:
        logger.error(f"Error running examples: {str(e)}")