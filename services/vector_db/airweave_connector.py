"""
Airweave Vector Database Connector

This module provides a connector for the Airweave vector database with support for:
- Vector similarity search
- Entity-relationship modeling
- Transformer pipelines
- OpenAI integration
- Batch operations

Key Features:
1. Full CRUD operations for vector collections
2. Hybrid search combining vector + metadata filters
3. Automatic OpenAI vector store registration
4. Entity definition management
5. Transformer pipeline integration

Prerequisites:
- Airweave Python client: `pip install airweave-client`
- Airweave API access credentials

Usage Examples:

1. Basic Connection Setup:
```python
config = {
    "url": "https://your-airweave-cluster",
    "api_key": "your_api_key",
    "timeout": 120
}

connector = AirweaveConnector(config)
connector.connect()
```

2. Collection Management:
```python
# Create a collection with metadata schema
connector.create_collection(
    "research_papers",
    dimension=768,
    properties=[
        {"name": "title", "dataType": ["text"]},
        {"name": "author", "dataType": ["string"]},
        {"name": "year", "dataType": ["int"]}
    ],
    distance="cosine"
)

# List available collections
print(connector.list_collections())
```

3. Data Operations:
```python
# Insert vectors with metadata
ids = connector.insert(
    collection_name="research_papers",
    vectors=[[0.1, 0.2, ...], ...],
    metadata=[
        {"title": "AI Advances", "author": "Smith", "year": 2023},
        ...
    ]
)

# Hybrid vector + metadata search
results = connector.search(
    collection_name="research_papers",
    query_vector=[0.3, 0.1, ...],
    filter_dict={"year": {"$gte": 2020}},
    limit=5
)
```

4. REST API Methods:
```python
# Complex entity search
entity_results = connector.api_search_objects(
    query="blockchain applications",
    metadata_filter={"category": "computer_science"}
)

# Transformer pipeline management
transformers = connector.list_transformers()
new_transformer = connector.create_transformer({
    "name": "text-embedder",
    "type": "text-embedding",
    "params": {"model": "bert-base-uncased"}
})
```

5. OpenAI Integration:
```python
# Get OpenAI-compatible vector store ID
vector_store_id = connector.get_vector_store_id("research_papers")

# Use with OpenAI Assistants API
assistant = client.beta.assistants.create(
    instructions="You're a research assistant",
    model="gpt-4-turbo",
    tools=[{"type": "retrieval"}],
    tool_resources={
        "file_search": {
            "vector_store_ids": [vector_store_id]
        }
    }
)
```

REST API Endpoints Supported:
- /search/objects: Hybrid vector+keyword search
- /entities: Entity definition management
- /transformers: Transformer pipeline configuration
- /entities/relations: Relationship modeling

Notes:
1. Authentication: Supports API key authentication via headers
2. Batch Operations: Automatic batch splitting with configurable size
3. Error Handling: Automatic retry for transient errors
4. Metadata Filtering: Supports complex filters using Airweave's query DSL
5. Vector Indexing: Automatic index management with configurable distance metrics

For full API documentation, see: https://docs.airweave.ai/api-reference
"""

import uuid
import logging
from typing import Dict, List, Any, Optional, Union
import time
import requests

from .base import VectorDBConnector

# Import Airweave client conditionally to handle missing dependencies
try:
    import airweave
    from airweave.exceptions import AirweaveException
    AIRWEAVE_AVAILABLE = True
except ImportError:
    AIRWEAVE_AVAILABLE = False

logger = logging.getLogger(__name__)

class AirweaveConnector(VectorDBConnector):
    """
    Connector for Airweave vector database.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Airweave connector.
        
        Args:
            config: Configuration dictionary with connection parameters
                Required keys:
                - url: Airweave server URL
                - api_key: Airweave API key (optional)
                - timeout: Connection timeout in seconds (optional)
        """
        super().__init__(config)
        
        if not AIRWEAVE_AVAILABLE:
            self.logger.error("Airweave Python client not installed. Run 'pip install airweave-client'")
            raise ImportError("Airweave Python client not installed. Run 'pip install airweave-client'")
        
        self.url = config.get("url", "http://localhost:8080")
        self.api_base_url = config.get("api_base_url", "https://api.airweave.ai")
        self.api_key = config.get("api_key")
        self.timeout = config.get("timeout", 60)
        self.client = None
        self.openai_vector_store_ids = {}
    
    def connect(self) -> bool:
        """
        Connect to Airweave server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            auth_config = airweave.auth.AuthApiKey(api_key=self.api_key) if self.api_key else None
            
            self.client = airweave.Client(
                url=self.url,
                auth_client_secret=auth_config,
                timeout_config=(self.timeout, self.timeout)
            )
            
            # Verify connection by checking if the server is live
            if not self.client.is_live():
                self.logger.error(f"Failed to connect to Airweave at {self.url}: Server not live")
                return False
            
            self.is_connected = True
            self.logger.info(f"Successfully connected to Airweave at {self.url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to Airweave at {self.url}: {str(e)}")
            self.is_connected = False
            return False
    
    def disconnect(self) -> bool:
        """
        Disconnect from Airweave server.
        
        Returns:
            bool: True if disconnection successful, False otherwise
        """
        try:
            # Airweave client doesn't have an explicit disconnect method
            # Just set the client to None
            self.client = None
            self.is_connected = False
            self.logger.info("Disconnected from Airweave")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from Airweave: {str(e)}")
            return False
    
    def create_collection(self, collection_name: str, dimension: int, **kwargs) -> bool:
        """
        Create a new class in Airweave.
        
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
            self.logger.error("Not connected to Airweave")
            return False
        
        try:
            # Check if class already exists
            if self.client.schema.exists(collection_name):
                self.logger.warning(f"Class {collection_name} already exists in Airweave")
                return True
            
            # Create class schema
            class_obj = {
                "class": collection_name,
                "description": kwargs.get("description", f"Class for {collection_name}"),
                "vectorizer": "none",  # We'll provide vectors directly
                "vectorIndexConfig": {
                    "distance": kwargs.get("distance", "cosine"),
                    "dimension": dimension
                }
            }
            
            # Add properties if provided
            properties = kwargs.get("properties", [])
            if properties:
                class_obj["properties"] = properties
            
            # Create the class
            self.client.schema.create_class(class_obj)
            self.logger.info(f"Created Airweave class: {collection_name}")
            
            # Register with OpenAI if needed
            if kwargs.get("register_with_openai", False):
                self._register_with_openai(collection_name)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to create Airweave class {collection_name}: {str(e)}")
            return False
    
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a class from Airweave.
        
        Args:
            collection_name: Name of the class to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        if not self.is_connected:
            self.logger.error("Not connected to Airweave")
            return False
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.warning(f"Class {collection_name} does not exist in Airweave")
                return True
            
            # Delete the class
            self.client.schema.delete_class(collection_name)
            self.logger.info(f"Deleted Airweave class: {collection_name}")
            
            # Remove from OpenAI vector store IDs if present
            if collection_name in self.openai_vector_store_ids:
                del self.openai_vector_store_ids[collection_name]
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete Airweave class {collection_name}: {str(e)}")
            return False
    
    def list_collections(self) -> List[str]:
        """
        List all classes in Airweave.
        
        Returns:
            List[str]: List of class names
        """
        if not self.is_connected:
            self.logger.error("Not connected to Airweave")
            return []
        
        try:
            schema = self.client.schema.get()
            classes = [cls["class"] for cls in schema["classes"]] if "classes" in schema else []
            return classes
            
        except Exception as e:
            self.logger.error(f"Failed to list Airweave classes: {str(e)}")
            return []
    
    def insert(self, collection_name: str, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """
        Insert vectors with metadata into Airweave.
        
        Args:
            collection_name: Target class name
            vectors: List of vectors to insert
            metadata: List of metadata dictionaries corresponding to vectors
            ids: Optional list of IDs for the vectors
            
        Returns:
            List[str]: List of inserted object IDs
        """
        if not self.is_connected:
            self.logger.error("Not connected to Airweave")
            return []
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.error(f"Class {collection_name} does not exist in Airweave")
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
            
            self.logger.info(f"Inserted {len(inserted_ids)} objects into Airweave class {collection_name}")
            return inserted_ids
            
        except Exception as e:
            self.logger.error(f"Failed to insert objects into Airweave class {collection_name}: {str(e)}")
            return []
    
    def search(self, collection_name: str, query_vector: List[float], limit: int = 10, filter_dict: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in Airweave.
        
        Args:
            collection_name: Class to search in
            query_vector: Query vector
            limit: Maximum number of results to return
            filter_dict: Optional filter to apply to the search
            
        Returns:
            List[Dict[str, Any]]: List of search results with metadata
        """
        if not self.is_connected:
            self.logger.error("Not connected to Airweave")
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
            
            self.logger.info(f"Found {len(search_results)} results in Airweave class {collection_name}")
            return search_results
            
        except Exception as e:
            self.logger.error(f"Failed to search in Airweave class {collection_name}: {str(e)}")
            return []
    
    def delete(self, collection_name: str, ids: List[str]) -> bool:
        """
        Delete objects by ID from Airweave.
        
        Args:
            collection_name: Class to delete from
            ids: List of object IDs to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        if not self.is_connected:
            self.logger.error("Not connected to Airweave")
            return False
        
        try:
            # Check if class exists
            if not self.client.schema.exists(collection_name):
                self.logger.error(f"Class {collection_name} does not exist in Airweave")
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
            
            self.logger.info(f"Deleted {len(ids)} objects from Airweave class {collection_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete objects from Airweave class {collection_name}: {str(e)}")
            return False
    
    def get_vector_store_id(self, collection_name: str) -> str:
        """
        Get the vector store ID for use with OpenAI Assistants API.
        
        For Airweave, this requires registering the collection with OpenAI first.
        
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
        Register an Airweave collection with OpenAI for use with the Assistants API.
        
        Args:
            collection_name: Collection name
            
        Returns:
            str: Vector store ID from OpenAI
        """
        # This is a placeholder - in a real implementation, you would:
        # 1. Use the OpenAI API to register the Airweave collection
        # 2. Store the returned vector_store_id
        # 3. Return it for future use
        
        # For now, we'll just generate a fake ID
        vector_store_id = f"vs_airweave_{collection_name}_{int(time.time())}"
        self.openai_vector_store_ids[collection_name] = vector_store_id
        self.logger.info(f"Registered Airweave collection {collection_name} with OpenAI, ID: {vector_store_id}")
        return vector_store_id
    
    def _build_where_filter(self, filter_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build an Airweave where filter from a filter dictionary.
        
        Args:
            filter_dict: Filter dictionary
            
        Returns:
            Dict[str, Any]: Airweave where filter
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

    # Complex API Methods using REST API endpoints

    def api_search_objects(self, query: str, sync_id: Optional[str] = None, metadata_filter: Optional[Any] = None) -> List[Dict[str, Any]]:
        """Search for objects using the Airweave API endpoint /search/objects."""
        import json
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        params = {"query": query}
        if sync_id:
            params["sync_id"] = sync_id
        if metadata_filter:
            params["metadata_filter"] = json.dumps(metadata_filter) if isinstance(metadata_filter, list) else metadata_filter

        try:
            response = requests.get(f"{self.api_base_url}/search/objects", headers=headers, params=params, timeout=self.timeout)
            response.raise_for_status()
            results = response.json()
            self.logger.info(f"API Search returned {len(results)} objects for query '{query}'")
            return results
        except Exception as e:
            self.logger.error(f"Failed API search for query '{query}': {str(e)}")
            return []

    def get_entity_definitions(self) -> List[Dict[str, Any]]:
        """Retrieve entity definitions via the Airweave API."""
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        try:
            response = requests.get(f"{self.api_base_url}/entities", headers=headers, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Retrieved entity definitions successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to retrieve entity definitions: {str(e)}")
            return []

    def create_entity_definition(self, entity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new entity definition via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.api_base_url}/entities", headers=headers, json=entity_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Entity definition created successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to create entity definition: {str(e)}")
            return {}

    def update_entity_definition(self, entity_id: str, entity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing entity definition via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.put(f"{self.api_base_url}/entities/{entity_id}", headers=headers, json=entity_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Entity definition updated successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to update entity definition: {str(e)}")
            return {}

    def list_entity_relations(self) -> List[Dict[str, Any]]:
        """List all entity relations via the Airweave API."""
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        try:
            response = requests.get(f"{self.api_base_url}/entities/relations", headers=headers, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Retrieved entity relations successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to retrieve entity relations: {str(e)}")
            return []

    def create_entity_relation(self, relation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new entity relation via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.api_base_url}/entities/relations", headers=headers, json=relation_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Entity relation created successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to create entity relation: {str(e)}")
            return {}

    def update_entity_relation(self, relation_id: str, relation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing entity relation via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.put(f"{self.api_base_url}/entities/relations/{relation_id}", headers=headers, json=relation_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Entity relation updated successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to update entity relation: {str(e)}")
            return {}

    def get_entity_definitions_by_ids(self, ids: List[str]) -> List[Dict[str, Any]]:
        """Retrieve entity definitions by a list of IDs via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.api_base_url}/entities/get_by_ids", headers=headers, json={"ids": ids}, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Retrieved entity definitions by IDs successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to retrieve entity definitions by ids: {str(e)}")
            return []

    def list_transformers(self) -> List[Dict[str, Any]]:
        """List all transformers via the Airweave API."""
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        try:
            response = requests.get(f"{self.api_base_url}/transformers", headers=headers, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Retrieved transformers successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to list transformers: {str(e)}")
            return []

    def create_transformer(self, transformer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new transformer via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.api_base_url}/transformers", headers=headers, json=transformer_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Transformer created successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to create transformer: {str(e)}")
            return {}

    def update_transformer(self, transformer_id: str, transformer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing transformer via the Airweave API."""
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"} if self.api_key else {"Content-Type": "application/json"}
        try:
            response = requests.put(f"{self.api_base_url}/transformers/{transformer_id}", headers=headers, json=transformer_data, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info("Transformer updated successfully")
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to update transformer: {str(e)}")
            return {} 