# librarian_agent

**Path:** `agents/librarian_agent.py`

## Overview

This module provides functionality for providing research and information retrieval capabilities.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: LibrarianAgent

LibrarianAgent provides advanced research and analysis capabilities using OpenAI's API and vector databases.

    Attributes:
        name (str): Identifier for the agent.
        llm_config (Dict): Configuration for the language model.
        system_message (str): Base system message for the agent.
        openai_assistant (Optional[Any]): Instance of OpenAI assistant.
        assistant_id (str): Identifier for the OpenAI assistant.
        vector_store_ids (List[str]): Identifiers for vector stores.
        config (Config): Application configuration object.

    Methods:
        enable_file_search(): Enables file search capabilities.
        break_down_brief_to_questions(project_brief): Decomposes a complex brief into focused questions.
        process_message(message): Processes an incoming message to provide a researched response.
        search(query, vector_store_type, collection, limit, filter_dict): Searches vector databases.
        query(question, context, vector_store_type, collection): Queries the agent with a specific question.
        get_available_vector_stores(): Returns information about available vector stores.

**Inherits from:** autogen.AssistantAgent



## Functions

### Function: `__init__(self, name: str, llm_config: Dict = None, system_message: str = None,
                 openai_assistant: Any = None, assistant_id: str = None,
                 vector_store_ids: List[str] = None, config: Any = None)`

Initializes the LibrarianAgent with necessary configurations and connections.

        Args:
            name (str): Identifier for the agent.
            llm_config (Dict): Configuration for the language model.
            system_message (str): Base system message for the agent.
            openai_assistant (Optional[Any]): Instance of OpenAI assistant.
            assistant_id (str): Identifier for the OpenAI assistant.
            vector_store_ids (List[str]): Identifiers for vector stores.
            config (Config): Application configuration object.

        Raises:
            ValueError: If the OpenAI client or assistant verification fails.

### Function: `_initialize_vector_db_connectors(self)`

Initialize vector database connectors from configuration.

### Function: `_register_collections_with_openai(self, connector, collections)`

Register collections with OpenAI and add their IDs to vector_store_ids.

### Function: `_refresh_vector_store_ids(self)`

Refresh vector store IDs from all connected vector databases.



## Dependencies

This module depends on the following:

- Core system modules
- External libraries

## Usage Examples

```python
# Example usage of this module
# (These examples can be manually added later)
```

---

Generated at: 2025-03-09 21:51:24
