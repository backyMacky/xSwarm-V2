"""
Base Vector Database Connector

This module defines the abstract base class for all vector database connectors.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Union
import logging

logger = logging.getLogger(__name__)

class VectorDBConnector(ABC):
    """
    Abstract base class for vector database connectors.
    
    All vector database implementations should inherit from this class
    and implement its abstract methods.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the vector database connector.
        
        Args:
            config: Configuration dictionary with connection parameters
        """
        self.config = config
        self.client = None
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.is_connected = False
        
    @abstractmethod
    def connect(self) -> bool:
        """
        Establish connection to the vector database.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> bool:
        """
        Close connection to the vector database.
        
        Returns:
            bool: True if disconnection successful, False otherwise
        """
        pass
    
    @abstractmethod
    def create_collection(self, collection_name: str, dimension: int, **kwargs) -> bool:
        """
        Create a new collection/class/index in the vector database.
        
        Args:
            collection_name: Name of the collection to create
            dimension: Vector dimension size
            **kwargs: Additional database-specific parameters
            
        Returns:
            bool: True if creation successful, False otherwise
        """
        pass
    
    @abstractmethod
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection/class/index from the vector database.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        pass
    
    @abstractmethod
    def list_collections(self) -> List[str]:
        """
        List all collections/classes/indices in the vector database.
        
        Returns:
            List[str]: List of collection names
        """
        pass
    
    @abstractmethod
    def insert(self, collection_name: str, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """
        Insert vectors with metadata into the specified collection.
        
        Args:
            collection_name: Target collection name
            vectors: List of vectors to insert
            metadata: List of metadata dictionaries corresponding to vectors
            ids: Optional list of IDs for the vectors
            
        Returns:
            List[str]: List of inserted vector IDs
        """
        pass
    
    @abstractmethod
    def search(self, collection_name: str, query_vector: List[float], limit: int = 10, filter_dict: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in the specified collection.
        
        Args:
            collection_name: Collection to search in
            query_vector: Query vector
            limit: Maximum number of results to return
            filter_dict: Optional filter to apply to the search
            
        Returns:
            List[Dict[str, Any]]: List of search results with metadata
        """
        pass
    
    @abstractmethod
    def delete(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete vectors by ID from the specified collection.
        
        Args:
            collection_name: Collection to delete from
            ids: List of vector IDs to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_vector_store_id(self, collection_name: str) -> str:
        """
        Get the vector store ID for use with OpenAI Assistants API.
        
        Args:
            collection_name: Collection name
            
        Returns:
            str: Vector store ID compatible with OpenAI Assistants API
        """
        pass
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check the health of the vector database connection.
        
        Returns:
            Dict[str, Any]: Health status information
        """
        try:
            if not self.is_connected:
                return {"status": "disconnected", "message": "Not connected to database"}
            
            # Basic check - list collections
            collections = self.list_collections()
            return {
                "status": "healthy",
                "collections": collections,
                "count": len(collections)
            }
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
        
    def __repr__(self):
        """String representation of the connector."""
        return f"{self.__class__.__name__}(connected={self.is_connected})" 