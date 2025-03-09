#!/usr/bin/env python
"""
Comprehensive Documentation Generator

This script creates documentation files for all Python modules in the project,
including backend, agents, and all subdirectories in services.
"""

import os
import glob
from datetime import datetime
import subprocess
import sys
import re

# Project structure to document
PROJECT_STRUCTURE = {
    "services": {
        "path": "services",
        "description": "Core service components for the system"
    },
    "services_utils": {
        "path": "services/utils",
        "description": "Utility functions and helper classes"
    },
    "services_vector_db": {
        "path": "services/vector_db",
        "description": "Vector database connectors and utilities"
    },
    "services_analysis": {
        "path": "services/analysis",
        "description": "Analysis components and algorithms"
    },
    "agents": {
        "path": "agents",
        "description": "AI agent definitions and capabilities"
    },
    "backend": {
        "path": "backend",
        "description": "Backend server components and API endpoints"
    }
}

# Define the documentation template
TEMPLATE = """# {module_name}

**Path:** `{module_path}`

## Overview

This module provides functionality for {description}.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

{classes_section}

{functions_section}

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

Generated at: {generation_date}
"""

# Module descriptions
DESCRIPTIONS = {
    "business_analyzer": "business analysis and intelligence generation using AI agents",
    "domain_cache": "caching web content with domain-specific rules and policies",
    "financial_data_retriever": "retrieving and processing financial data from external APIs",
    "keyword_analyzer": "extracting and analyzing keywords from text content",
    "openai_assistant": "interfacing with OpenAI's API for AI assistance",
    "webscraper": "scraping web content with intelligent filtering and processing",
    "openai": "OpenAI API integration and management",
    "prompt_manager": "managing and optimizing prompts for LLM interactions",
    "agent_factory": "creating and managing agent instances",
    "agent_function_handler": "handling agent function calls and responses",
    "librarian_agent": "providing research and information retrieval capabilities",
    "doc_generator": "generating documentation for the system",
    "event_system": "managing system-wide events and notifications",
    "markdown_converter": "converting markdown to other formats",
    "progressmonitor": "monitoring and reporting on task progress",
    "state_manager": "managing application state",
    "textmanipulation": "manipulating and processing text",
    "base": "providing base classes and interfaces",
    "factory": "creating and managing object instances",
    "weaviate_connector": "connecting to Weaviate vector database",
    "airweave_connector": "connecting to Airweave vector database"
}

# Main class names (to be detected from code when possible)
MAIN_CLASSES = {
    "business_analyzer": "BusinessAnalyzer",
    "domain_cache": "DomainCache",
    "financial_data_retriever": "FinancialDataRetriever",
    "keyword_analyzer": "KeywordAnalyzer",
    "openai_assistant": "OpenAIAssistant",
    "webscraper": "WebScraper",
    "openai": "OpenAIAssistant",
    "prompt_manager": "PromptManager",
    "agent_factory": "AgentFactory",
    "agent_function_handler": "AgentFunctionHandler",
    "librarian_agent": "LibrarianAgent",
    "doc_generator": "DocGenerator",
    "event_system": "EventSystem",
    "markdown_converter": "MarkdownConverter",
    "progressmonitor": "ProgressMonitor",
    "state_manager": "StateManager",
    "textmanipulation": "TextManipulation",
    "base": "VectorDBConnector",
    "factory": "Factory",
    "weaviate_connector": "WeaviateConnector",
    "airweave_connector": "AirweaveConnector"
}

# Class descriptions
CLASS_DESCRIPTIONS = {
    "BusinessAnalyzer": "Central orchestrator that coordinates the analysis process and integrates all components.",
    "DomainCache": "Manages web content caching with domain awareness, ensuring efficient and respectful data retrieval.",
    "FinancialDataRetriever": "Retrieves and processes financial data, including company metrics, sector performance, and news sentiment.",
    "KeywordAnalyzer": "Extracts and analyzes key terms and concepts from text, providing the semantic foundation for analysis.",
    "OpenAIAssistant": "Provides expert knowledge and reasoning capabilities through the OpenAI API.",
    "WebScraper": "Intelligent web content retriever with content relevance scoring and filtering.",
    "PromptManager": "Optimizes prompts for LLM interactions, ensuring efficient token usage and relevant outputs.",
    "AgentFactory": "Creates and manages AI agent instances with appropriate configuration.",
    "AgentFunctionHandler": "Handles function calls from agents and routes them to appropriate handlers.",
    "LibrarianAgent": "Specialized agent for research and information retrieval tasks.",
    "DocGenerator": "Generates documentation for code and systems.",
    "EventSystem": "Manages system-wide events and notifications.",
    "MarkdownConverter": "Converts markdown to other formats like HTML.",
    "ProgressMonitor": "Monitors and reports on task progress.",
    "StateManager": "Manages application state across components.",
    "TextManipulation": "Utilities for manipulating and processing text.",
    "VectorDBConnector": "Base class for vector database connections.",
    "Factory": "Creates and manages vector database connections.",
    "WeaviateConnector": "Connects to and manages Weaviate vector database.",
    "AirweaveConnector": "Connects to and manages Airweave vector database."
}

def analyze_code_file(file_path):
    """Extract classes and functions from a Python file"""
    classes = []
    functions = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract classes
        class_pattern = re.compile(r'class\s+(\w+)(?:\(([^)]*)\))?:')
        for match in class_pattern.finditer(content):
            class_name = match.group(1)
            parent_classes = match.group(2) or ""
            
            # Try to extract class docstring
            class_pos = match.end()
            docstring = ""
            if class_pos < len(content) and content[class_pos:].strip().startswith('"""'):
                doc_start = content.find('"""', class_pos) + 3
                doc_end = content.find('"""', doc_start)
                if doc_end > doc_start:
                    docstring = content[doc_start:doc_end].strip()
            
            classes.append({
                'name': class_name,
                'parents': parent_classes,
                'docstring': docstring or f"The {class_name} class provides functionality specific to this module."
            })
        
        # Extract functions
        func_pattern = re.compile(r'def\s+(\w+)\s*\(([^)]*)\):')
        for match in func_pattern.finditer(content):
            # Skip if inside a class definition (methods)
            if re.search(r'class\s+\w+[^{]*{[^{]*' + match.group(0), content):
                continue
                
            func_name = match.group(1)
            params = match.group(2)
            
            # Try to extract function docstring
            func_pos = match.end()
            docstring = ""
            if func_pos < len(content) and content[func_pos:].strip().startswith('"""'):
                doc_start = content.find('"""', func_pos) + 3
                doc_end = content.find('"""', doc_start)
                if doc_end > doc_start:
                    docstring = content[doc_start:doc_end].strip()
            
            functions.append({
                'name': func_name,
                'params': params,
                'docstring': docstring or f"The {func_name} function provides specific functionality."
            })
    except Exception as e:
        print(f"Error analyzing {file_path}: {str(e)}")
    
    return classes, functions

def format_classes_section(classes):
    """Format the classes section of the documentation"""
    if not classes:
        return "## Classes\n\nNo classes defined in this module.\n"
    
    result = "## Classes\n\n"
    for cls in classes:
        result += f"### Class: {cls['name']}\n\n"
        result += f"{cls['docstring']}\n\n"
        
        if cls['parents']:
            result += f"**Inherits from:** {cls['parents']}\n\n"
    
    return result

def format_functions_section(functions):
    """Format the functions section of the documentation"""
    if not functions:
        return "## Functions\n\nNo functions defined in this module.\n"
    
    result = "## Functions\n\n"
    for func in functions:
        result += f"### Function: `{func['name']}({func['params']})`\n\n"
        result += f"{func['docstring']}\n\n"
    
    return result

def find_python_files(directory):
    """Find all Python files in a directory recursively"""
    if not os.path.exists(directory):
        return []
        
    pattern = os.path.join(directory, "**", "*.py")
    files = glob.glob(pattern, recursive=True)
    
    # Exclude test files and __init__.py
    files = [f for f in files if not (
        f.endswith('__init__.py') or 
        'test_' in os.path.basename(f) or
        os.path.basename(f).startswith('_')
    )]
    
    return files

def generate_documentation(files, output_dir):
    """Generate documentation for Python files"""
    for file_path in files:
        try:
            # Get module info
            rel_path = file_path.replace("\\", "/")  # Normalize path for display
            module_name = os.path.splitext(os.path.basename(file_path))[0]
            
            # Analyze code
            classes, functions = analyze_code_file(file_path)
            
            # Prepare output path
            output_path = os.path.join(output_dir, f"{module_name}.md")
            
            # Get main class name from analysis or fallback to dictionary
            main_class_name = MAIN_CLASSES.get(module_name, "")
            if not main_class_name and classes:
                main_class_name = classes[0]['name']
            
            # Format sections
            classes_section = format_classes_section(classes)
            functions_section = format_functions_section(functions)
            
            # Fill in the template
            content = TEMPLATE.format(
                module_name=module_name,
                module_path=rel_path,
                description=DESCRIPTIONS.get(module_name, "specific functionality in the system"),
                classes_section=classes_section,
                functions_section=functions_section,
                generation_date=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )
            
            # Write to file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"Created documentation for {module_name} at {output_path}")
        except Exception as e:
            print(f"Error processing {file_path}: {str(e)}")

def setup_automation():
    """Set up automated documentation updates"""
    # Create a pre-commit hook to update documentation
    git_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".git")
    hooks_dir = os.path.join(git_dir, "hooks")
    
    if os.path.exists(git_dir) and os.path.exists(hooks_dir):
        hook_path = os.path.join(hooks_dir, "pre-commit")
        with open(hook_path, 'w') as f:
            f.write("""#!/bin/sh
# Auto-update documentation before commit
echo "Updating documentation..."
python docs/create_basic_docs.py
git add docs/modules/*
""")
        
        # Make the hook executable
        try:
            os.chmod(hook_path, 0o755)
            print("Set up pre-commit hook for automatic documentation updates")
        except Exception as e:
            print(f"Could not set up pre-commit hook: {str(e)}")
    else:
        print("Git hooks directory not found. Skipping automation setup.")
    
    # Create a cron job suggestion for Unix systems
    cron_suggestion = """
# To set up a scheduled documentation update (Unix/Linux systems):
# Run 'crontab -e' and add:
# 0 0 * * * cd /path/to/your/project && python docs/create_basic_docs.py

# For Windows systems, create a scheduled task:
# 1. Open Task Scheduler
# 2. Create a Basic Task
# 3. Set trigger to daily
# 4. Set action to start a program: python.exe
# 5. Set arguments: docs/create_basic_docs.py
# 6. Set start in: path/to/your/project
"""
    print(cron_suggestion)

def main():
    """Main function to generate basic documentation"""
    print("Creating comprehensive documentation files...")
    
    # Create docs directory structure
    docs_dir = os.path.dirname(os.path.abspath(__file__))
    modules_dir = os.path.join(docs_dir, 'modules')
    
    os.makedirs(modules_dir, exist_ok=True)
    
    # Process each directory in the project structure
    for section_name, section_info in PROJECT_STRUCTURE.items():
        path = section_info["path"]
        print(f"Processing {section_name} at {path}...")
        
        # Find Python files in this directory
        python_files = find_python_files(path)
        
        if python_files:
            # Generate documentation for each file
            generate_documentation(python_files, modules_dir)
        else:
            print(f"No Python files found in {path}")
    
    # Process core.py separately
    core_path = os.path.join(os.path.dirname(docs_dir), "core.py")
    if os.path.exists(core_path):
        generate_documentation([core_path], modules_dir)
    
    # Set up automation
    setup_automation()
    
    print("Documentation generation complete!")

if __name__ == "__main__":
    main() 