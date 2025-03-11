# agent_factory

**Path:** `agents/agent_factory.py`

## Overview

This module provides functionality for creating and managing agent instances.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: AgentFactory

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



## Functions

### Function: `create_conversation_manager(cls, agents, user_proxy, max_round=30)`

Creates a conversation manager for the given agents.
        
        Args:
            agents (List): List of agent instances
            user_proxy: User proxy agent instance 
            max_round (int): Maximum conversation rounds
            
        Returns:
            The conversation manager object

### Function: `create_group_chat(cls, agents, user_proxy, messages=None, max_round=30)`

Creates a group chat for the given agents.
        
        Args:
            agents (List): List of agent instances
            user_proxy: User proxy agent instance
            messages (List, optional): Initial messages for the group chat
            max_round (int): Maximum conversation rounds
            
        Returns:
            The group chat object

### Function: `run_chat(cls, manager, groupchat, initial_message)`

Run a group chat synchronously and process messages into HTML results.
        
        This method handles:
        1. Running the chat synchronously using user_proxy.initiate_chat
        2. Processing messages into formatted HTML results
        3. Logging all chat messages
        
        Args:
            manager: The GroupChatManager instance
            groupchat: The GroupChat instance
            initial_message (str): The initial message to start the conversation
            
        Returns:
            Tuple[List[str], str]: A tuple containing (html_results, raw_result)

### Function: `run_chat_async(cls, manager, groupchat, initial_message)`

Run a group chat asynchronously by running the synchronous version in a thread pool.
        
        IMPORTANT IMPLEMENTATION NOTES:
        1. This method uses user_proxy.initiate_chat() instead of manager.run_chat() because:
           - initiate_chat properly handles the message flow between agents
           - run_chat has compatibility issues with newer versions of autogen
           - initiate_chat allows for proper message threading and agent introductions
           - This approach ensures messages are properly stored in groupchat.messages
           
        2. HTML Processing Limitation:
           - Do NOT use this async version if you need to process HTML results
           - HTML result processing and message handling MUST use the synchronous version
           - This includes message extraction, formatting, and HTML generation
           - Use run_chat() (synchronous) instead if you need HTML processing
           
        3. Real-time message processing:
           - This implementation captures agent responses in real-time
           - Messages are processed as they arrive rather than only at the end
           - This ensures responses are captured even if the process stops unexpectedly
        
        Example Usage (NO HTML Processing):
            # For async operations WITHOUT HTML processing:
            result = await AgentFactory.run_chat_async(manager, groupchat, initial_message)
            
            # If you need HTML processing, use the synchronous version instead:
            # result = AgentFactory.run_chat(manager, groupchat, initial_message)
            # html_results = process_messages_to_html(groupchat.messages)  # Do HTML processing after
        
        Args:
            manager: The GroupChatManager instance
            groupchat: The GroupChat instance
            initial_message (str): The initial message to start the conversation
            
        Returns:
            The result of the group chat execution

### Function: `message_monitor()`

The message_monitor function provides specific functionality.

### Function: `run_manager_in_thread()`

The run_manager_in_thread function provides specific functionality.

### Function: `process_chat_messages(cls, chat_messages, format_type="markdown")`

Process group chat messages and format them for output.
        
        Args:
            chat_messages (List[Dict]): The messages from the group chat
            format_type (str): The output format - "markdown", "html", or "plain"
            
        Returns:
            Union[str, List[str]]: The processed messages in the requested format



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

Generated at: 2025-03-10 23:11:17
