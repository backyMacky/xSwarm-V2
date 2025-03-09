# airweave_connector

**Path:** `services/vector_db/airweave_connector.py`

## Overview

This module provides functionality for connecting to Airweave vector database.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: AirweaveConnector

Airweave Vector Database Connector with extended capabilities
    
    Configuration Options:
        url (required): Cluster endpoint URL
        api_key (required): Authentication token
        timeout: Connection timeout in seconds (default: 60)
        api_base_url: Management API endpoint (default: https://api.airweave.ai)
        max_retries: Connection retry attempts (default: 3)
        openai_integration: Auto-register collections (default: False)
    
    Example: Advanced Configuration
    -------------------------------
    config = {
        "url": "https://vector.airweave.cloud",
        "api_key": "prod_sk_...",
        "timeout": 120,
        "max_retries": 5,
        "openai_integration": True,
        "query_cache": {
            "enabled": True,
            "ttl": 3600
        }
    }

**Inherits from:** VectorDBConnector



## Functions

### Function: `__init__(self, config: Dict[str, Any])`

Initialize the Airweave connector.
        
        Args:
            config: Configuration dictionary with connection parameters
                Required keys:
                - url: Airweave server URL
                - api_key: Airweave API key (optional)
                - timeout: Connection timeout in seconds (optional)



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
