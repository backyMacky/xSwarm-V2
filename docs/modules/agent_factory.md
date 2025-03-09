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

No functions defined in this module.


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

Generated at: 2025-03-09 20:15:20
