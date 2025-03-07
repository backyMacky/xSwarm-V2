# Vector Database Connectors

This module provides a unified interface for connecting to various vector databases including Weaviate, Airweave, and others. It allows the LibrarianAgent to seamlessly work with different vector database backends.

## Supported Vector Databases

- **Weaviate**: A scalable vector search engine with semantic search capabilities
- **Airweave**: Custom vector database with similar API to Weaviate

## Configuration

Vector databases can be configured in two ways:

### 1. Environment Variables

```bash
# Weaviate configuration
WEAVIATE_CONFIG='{"url": "http://localhost:8080", "api_key": "your-api-key", "auto_register": true}'

# Airweave configuration
AIRWEAVE_CONFIG='{"url": "http://localhost:8081", "api_key": "your-api-key", "auto_register": true}'

# Vector store IDs (can be used directly or populated automatically)
VECTOR_STORE_IDS=vs_id1,vs_id2
```

### 2. Programmatic Configuration

```python
from services.vector_db import get_connector

# Configure Weaviate
weaviate_config = {
    "url": "http://localhost:8080",
    "api_key": "your-api-key"
}
weaviate_connector = get_connector("weaviate", weaviate_config)

# Connect to Weaviate
if weaviate_connector.connect():
    # Create a collection
    weaviate_connector.create_collection(
        collection_name="Articles",
        dimension=1536,
        description="Collection of article embeddings",
        properties=[
            {
                "name": "title",
                "dataType": ["string"]
            },
            {
                "name": "content",
                "dataType": ["text"]
            }
        ]
    )
    
    # Insert vectors
    weaviate_connector.insert(
        collection_name="Articles",
        vectors=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
        metadata=[
            {"title": "Article 1", "content": "Content of article 1"},
            {"title": "Article 2", "content": "Content of article 2"}
        ]
    )
    
    # Search for similar vectors
    results = weaviate_connector.search(
        collection_name="Articles",
        query_vector=[0.1, 0.2, ...],
        limit=5,
        filter_dict={"title": "Article"}
    )
```

## Integration with LibrarianAgent

The LibrarianAgent automatically detects and uses configured vector databases:

```python
from agents.librarian_agent import LibrarianAgent

# LibrarianAgent will automatically use configured vector databases
librarian = LibrarianAgent(
    name="librarian",
    llm_config=llm_config,
    system_message=system_message,
    openai_assistant=openai_assistant,
    assistant_id=assistant_id,
    vector_store_ids=vector_store_ids,  # Can be empty if using auto_register
    config=config  # Config object with VECTOR_DB_CONFIG
)

# Enable file search with all vector stores
librarian.enable_file_search()
```

## Adding New Vector Database Support

To add support for a new vector database:

1. Create a new connector class that inherits from `VectorDBConnector`
2. Implement all required abstract methods
3. Add the connector to the factory function in `factory.py`
4. Update the environment variable handling in `core.py`

Example:

```python
# 1. Create a new connector class
class NewDBConnector(VectorDBConnector):
    # Implement all required methods
    ...

# 2. Add to factory.py
def get_connector(db_type: str, config: Dict[str, Any]) -> VectorDBConnector:
    if db_type == 'weaviate':
        return WeaviateConnector(config)
    elif db_type == 'airweave':
        return AirweaveConnector(config)
    elif db_type == 'newdb':
        return NewDBConnector(config)
    else:
        raise ValueError(f"Unsupported vector database type: {db_type}") 