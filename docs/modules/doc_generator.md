# doc_generator

**Path:** `services/utils/doc_generator.py`

## Overview

This module provides functionality for generating documentation for the system.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: DocItem

Represents a documentation item for a function, method, class, or module

### Class: DocGenerator

Generates documentation for Python modules, classes, and functions



## Functions

### Function: `__init__(self, 
                name: str, 
                item_type: str,
                docstring: str = None,
                parent: str = None,
                signature: str = None,
                source_file: str = None,
                source_line: int = None)`

Initialize a documentation item
        
        Args:
            name (str): Name of the item
            item_type (str): Type of item (function, method, class, module)
            docstring (str, optional): Docstring of the item
            parent (str, optional): Parent item name
            signature (str, optional): Signature for functions/methods
            source_file (str, optional): Source file path
            source_line (int, optional): Line number in source file

### Function: `_parse_docstring(self)`

Parse the docstring to extract structured information

### Function: `__init__(self)`

Initialize the documentation generator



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

Generated at: 2025-03-10 08:51:14
