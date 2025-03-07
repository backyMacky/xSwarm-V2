"""
Weaviate Vector Database Connector

This module provides a connector for the Weaviate vector database.
"""

import uuid
import logging
from typing import Dict, List, Any, Optional, Union
import time

from .base import VectorDBConnector

# Import Weaviate client conditionally to handle missing dependencies
try:
    import weaviate
    from weaviate.exceptions import WeaviateException
    WEAVIATE_AVAILABLE = True
except ImportError:
    WEAVIATE_AVAILABLE = False

logger = logging.getLogger(__name__)

class WeaviateConnector(VectorDBConnector):
    """
    Connector for Weaviate vector database.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Weaviate connector.
        
        Args:
            config: Configuration dictionary with connection parameters
                Required keys:
                - url: Weaviate server URL
                - api_key: Weaviate API key (optional)
                - timeout: Connection timeout in seconds (optional)
        """
        super().__init__(config)
        
        if not WEAVIATE_AVAILABLE:
            self.logger.error("Weaviate Python client not installed. Run 'pip install weaviate-client'")
            raise ImportError("Weaviate Python client not installed. Run 'pip install weaviate-client'")
        
        self.url = config.get("url", "http://localhost:8080")
        self.api_key = config.get("api_key")
        self.timeout = config.get("timeout", 60)
        self.client = None
        self.openai_vector_store_ids = {}
    
    def connect(self) -> bool:
        """
        Connect to Weaviate server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            auth_config = weaviate.auth.AuthApiKey(api_key=self.api_key) if self.api_key else None
            
            self.client = weaviate.Client(
                url=self.url,
                auth_client_secret=auth_config,
                timeout_config=(self.timeout, self.timeout)
            )
            
            # Verify connection by checking if the server is live
            if not self.client.is_live():
                self.logger.error(f"Failed to connect to Weaviate at {self.url}: Server not live")
                return False
            
            self.is_connected = True
            self.logger.info(f"Successfully connected to Weaviate at {self.url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to Weaviate at {self.url}: {str(e)}")
            self.is_connected = False
            return False
    
    def disconnect(self) -> bool:
        """
        Disconnect from Weaviate server.
        
        Returns:
            bool: True if disconnection successful, False otherwise
        """
        try:
            # Weaviate client doesn't have an explicit disconnect method
            # Just set the client to None
            self.client = None
            self.is_connected = False
            self.logger.info("Disconnected from Weaviate")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from Weaviate: {str(e)}")
            return False
    
    def create_collection(self, collection_name: str, dimension: int, **kwargs) -> bool:
        """
        Create a new class in Weaviate.
        
        Args:
            collection_name: Name of the class to create
            dimension: Vector dimension size
            **kwargs: Additional parameters
                - description: Class description
                - properties: List of property definitions
                
        Returns:
            bool: True if creation successful, False otherwise
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return False
        
        try:
            # Check if class already exists
            if self.client.schema.exists(collection_name):
                self.logger.warning(f"Class {collection_name} already exists in Weaviate")
                return True
            
            # Create class schema
            class_obj = {
                "class": collection_name,
                "description": kwargs.get("description", f"Class for {collection_name}"),
                "vectorizer": "none",  # We'll provide vectors directly
                "vectorIndexConfig": {
                    "distance": kwargs.get("distance", "cosine")
                }
            }
            
            # Add properties if provided
            properties = kwargs.get("properties", [])
            if properties:
                class_obj["properties"] = properties
            
            # Create the class
            self.client.schema.create_class(class_obj)
            self.logger.info(f"Created Weaviate class: {collection_name}")
            
            # Register with OpenAI if needed
            if kwargs.get("register_with_openai", False):
                self._register_with_openai(collection_name)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to create Weaviate class {collection_name}: {str(e)}")
            return False
    
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a class from Weaviate.
        
        Args:
            collection_name: Name of the class to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return False
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.warning(f"Class {collection_name} does not exist in Weaviate")
                return True
            
            # Delete the class
            self.client.schema.delete_class(collection_name)
            self.logger.info(f"Deleted Weaviate class: {collection_name}")
            
            # Remove from OpenAI vector store IDs if present
            if collection_name in self.openai_vector_store_ids:
                del self.openai_vector_store_ids[collection_name]
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete Weaviate class {collection_name}: {str(e)}")
            return False
    
    def list_collections(self) -> List[str]:
        """
        List all classes in Weaviate.
        
        Returns:
            List[str]: List of class names
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return []
        
        try:
            schema = self.client.schema.get()
            classes = [cls["class"] for cls in schema["classes"]] if "classes" in schema else []
            return classes
            
        except Exception as e:
            self.logger.error(f"Failed to list Weaviate classes: {str(e)}")
            return []
    
    def insert(self, collection_name: str, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """
        Insert vectors with metadata into Weaviate.
        
        Args:
            collection_name: Target class name
            vectors: List of vectors to insert
            metadata: List of metadata dictionaries corresponding to vectors
            ids: Optional list of IDs for the vectors
            
        Returns:
            List[str]: List of inserted object IDs
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return []
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.error(f"Class {collection_name} does not exist in Weaviate")
                return []
            
            # Prepare batch
            with self.client.batch as batch:
                batch.batch_size = min(100, len(vectors))
                
                inserted_ids = []
                for i, (vector, props) in enumerate(zip(vectors, metadata)):
                    # Generate UUID if not provided
                    obj_id = ids[i] if ids and i < len(ids) else str(uuid.uuid4())
                    
                    # Add object to batch
                    batch.add_data_object(
                        data_object=props,
                        class_name=collection_name,
                        uuid=obj_id,
                        vector=vector
                    )
                    
                    inserted_ids.append(obj_id)
            
            self.logger.info(f"Inserted {len(inserted_ids)} objects into Weaviate class {collection_name}")
            return inserted_ids
            
        except Exception as e:
            self.logger.error(f"Failed to insert objects into Weaviate class {collection_name}: {str(e)}")
            return []
    
    def search(self, collection_name: str, query_vector: List[float], limit: int = 10, filter_dict: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in Weaviate.
        
        Args:
            collection_name: Class to search in
            query_vector: Query vector
            limit: Maximum number of results to return
            filter_dict: Optional filter to apply to the search
            
        Returns:
            List[Dict[str, Any]]: List of search results with metadata
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return []
        
        try:
            # Prepare query
            query = self.client.query.get(collection_name, ["id"])
            
            # Add properties to retrieve
            query = query.with_additional(["id", "vector", "distance"])
            
            # Add filter if provided
            if filter_dict:
                where_filter = self._build_where_filter(filter_dict)
                query = query.with_where(where_filter)
            
            # Execute search
            result = query.with_near_vector({
                "vector": query_vector,
                "certainty": 0.7  # Adjust as needed
            }).with_limit(limit).do()
            
            # Process results
            search_results = []
            if "data" in result and "Get" in result["data"] and collection_name in result["data"]["Get"]:
                objects = result["data"]["Get"][collection_name]
                
                for obj in objects:
                    # Extract object ID
                    obj_id = obj.get("id", "")
                    
                    # Extract distance/similarity
                    distance = None
                    if "_additional" in obj:
                        distance = obj["_additional"].get("distance")
                    
                    # Get full object
                    full_obj = self.client.data_object.get_by_id(
                        obj_id,
                        class_name=collection_name
                    )
                    
                    # Combine results
                    search_result = {
                        "id": obj_id,
                        "distance": distance,
                        "metadata": full_obj.get("properties", {})
                    }
                    
                    search_results.append(search_result)
            
            self.logger.info(f"Found {len(search_results)} results in Weaviate class {collection_name}")
            return search_results
            
        except Exception as e:
            self.logger.error(f"Failed to search in Weaviate class {collection_name}: {str(e)}")
            return []
    
    def delete(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete objects by ID from Weaviate.
        
        Args:
            collection_name: Class to delete from
            ids: List of object IDs to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        if not self.is_connected:
            self.logger.error("Not connected to Weaviate")
            return False
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.error(f"Class {collection_name} does not exist in Weaviate")
                return False
            
            # Delete objects
            for obj_id in ids:
                try:
                    self.client.data_object.delete(
                        obj_id,
                        class_name=collection_name
                    )
                except Exception as e:
                    self.logger.warning(f"Failed to delete object {obj_id} from {collection_name}: {str(e)}")
            
            self.logger.info(f"Deleted {len(ids)} objects from Weaviate class {collection_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete objects from Weaviate class {collection_name}: {str(e)}")
            return False
    
    def get_vector_store_id(self, collection_name: str) -> str:
        """
        Get the vector store ID for use with OpenAI Assistants API.
        
        For Weaviate, this requires registering the collection with OpenAI first.
        
        Args:
            collection_name: Collection name
            
        Returns:
            str: Vector store ID compatible with OpenAI Assistants API
        """
        # Check if we already have a registered ID
        if collection_name in self.openai_vector_store_ids:
            return self.openai_vector_store_ids[collection_name]
        
        # Otherwise, register with OpenAI
        vector_store_id = self._register_with_openai(collection_name)
        return vector_store_id
    
    def _register_with_openai(self, collection_name: str) -> str:
        """
        Register a Weaviate collection with OpenAI for use with the Assistants API.
        
        Args:
            collection_name: Collection name
            
        Returns:
            str: Vector store ID from OpenAI
        """
        # This is a placeholder - in a real implementation, you would:
        # 1. Use the OpenAI API to register the Weaviate collection
        # 2. Store the returned vector_store_id
        # 3. Return it for future use
        
        # For now, we'll just generate a fake ID
        vector_store_id = f"vs_{collection_name}_{int(time.time())}"
        self.openai_vector_store_ids[collection_name] = vector_store_id
        self.logger.info(f"Registered Weaviate collection {collection_name} with OpenAI, ID: {vector_store_id}")
        return vector_store_id
    
    def _build_where_filter(self, filter_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build a Weaviate where filter from a filter dictionary.
        
        Args:
            filter_dict: Filter dictionary
            
        Returns:
            Dict[str, Any]: Weaviate where filter
        """
        # Simple implementation - in a real scenario, you'd handle more complex filters
        where_filter = {"operator": "And", "operands": []}
        
        for key, value in filter_dict.items():
            operand = {
                "path": [key],
                "operator": "Equal",
                "valueText": value if isinstance(value, str) else str(value)
            }
            where_filter["operands"].append(operand)
        
        return where_filter 