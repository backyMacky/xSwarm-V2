"""
Vector Database Connector Factory

Provides a unified interface to create and manage connections to different vector databases.
Supports Weaviate and Airweave with OpenAI integration capabilities.

Key Features:
- Automatic connector selection based on configuration
- Cross-database vector store ID management
- Simplified interface for multi-database operations

Usage Example:
-------------
# Basic connector initialization
from services.vector_db import factory

# Airweave configuration
airweave_config = {
    "url": "https://airweave.example.com",
    "api_key": "your-api-key",
    "timeout": 45
}

# Get Airweave connector
airweave_connector = factory.get_connector('airweave', airweave_config)

# Get vector store IDs across all configured databases
config = {
    "vector_databases": {
        "airweave": {
            "url": "https://airweave.example.com",
            "api_key": "your-api-key"
        },
        "weaviate": {
            "url": "https://weaviate.example.com"
        }
    }
}

store_ids = factory.get_vector_store_ids(config)
"""

import logging
from typing import Dict, Any, Optional, List, Union

from .base import VectorDBConnector
from .weaviate_connector import WeaviateConnector
from .airweave_connector import AirweaveConnector

logger = logging.getLogger(__name__)

def get_connector(db_type: str, config: Dict[str, Any]) -> VectorDBConnector:
    """
    Factory function to create a vector database connector.
    
    Args:
        db_type: Type of vector database ('weaviate', 'airweave', etc.)
        config: Configuration dictionary with connection parameters
        
    Returns:
        VectorDBConnector: Appropriate vector database connector instance
        
    Raises:
        ValueError: If the specified database type is not supported
    """
    db_type = db_type.lower()
    
    if db_type == 'weaviate':
        return WeaviateConnector(config)
    elif db_type == 'airweave':
        return AirweaveConnector(config)
    else:
        supported_dbs = ['weaviate', 'airweave']
        error_msg = f"Unsupported vector database type: {db_type}. Supported types: {', '.join(supported_dbs)}"
        logger.error(error_msg)
        raise ValueError(error_msg)

def get_vector_store_ids(config: Dict[str, Any], collection_names: Optional[List[str]] = None) -> List[str]:
    """
    Retrieve vector store IDs across configured databases with Airweave-specific handling.
    
    Airweave Integration Notes:
    - Requires prior registration with OpenAI using register_with_openai=True
    - Stores IDs in-memory for repeated access
    - Automatic retry on connection failures
    
    Example:
        # Get all vector store IDs
        store_ids = get_vector_store_ids(config)
        
        # Get specific Airweave collections
        airweave_ids = get_vector_store_ids(config, ["research_papers", "patents"])
    """
    vector_store_ids = []
    
    # Extract database configurations
    db_configs = config.get('vector_databases', {})
    
    for db_type, db_config in db_configs.items():
        try:
            # Create connector
            connector = get_connector(db_type, db_config)
            
            # Connect to database
            if not connector.connect():
                logger.warning(f"Failed to connect to {db_type} database")
                continue
            
            # Get collections to process
            if collection_names:
                collections_to_process = collection_names
            else:
                collections_to_process = connector.list_collections()
            
            # Get vector store IDs
            for collection in collections_to_process:
                try:
                    vector_store_id = connector.get_vector_store_id(collection)
                    if vector_store_id:
                        vector_store_ids.append(vector_store_id)
                except Exception as e:
                    logger.error(f"Error getting vector store ID for {collection} in {db_type}: {str(e)}")
            
            # Disconnect
            connector.disconnect()
            
        except Exception as e:
            logger.error(f"Error processing {db_type} database: {str(e)}")
    
    return vector_store_ids

def parse_vector_store_ids(vector_store_ids_str: Union[str, List[str]]) -> List[str]:
    """
    Parse vector store IDs from string or list.
    
    Args:
        vector_store_ids_str: Vector store IDs as comma-separated string or list
        
    Returns:
        List[str]: List of vector store IDs
    """
    if isinstance(vector_store_ids_str, list):
        return vector_store_ids_str
    
    if not vector_store_ids_str:
        return []
    
    return [id.strip() for id in vector_store_ids_str.split(',') if id.strip()] 