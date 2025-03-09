#!/usr/bin/env python
"""
Documentation Generator Script

This script generates comprehensive documentation for all Python modules in the project.
It leverages the existing DocGenerator class to extract documentation from code and
organizes it in a modular, sustainable way.
"""

import os
import sys
import glob
import shutil
import logging
import importlib.util
from datetime import datetime
from typing import List, Dict, Any

# Add the project root to the Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Import core modules
from core import Config
from services.utils.doc_generator import DocGenerator, DocItem

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("doc_generator_script")

class DocumentationManager:
    """Manages the documentation generation process"""
    
    def __init__(self):
        """Initialize the documentation manager"""
        self.project_root = PROJECT_ROOT
        self.doc_generator = DocGenerator()
        
        # Define documentation directories
        self.docs_dir = os.path.join(self.project_root, 'docs')
        self.modules_dir = os.path.join(self.docs_dir, 'modules')
        self.concepts_dir = os.path.join(self.docs_dir, 'concepts')
        self.guides_dir = os.path.join(self.docs_dir, 'guides')
        self.api_dir = os.path.join(self.docs_dir, 'api')
        
        # Ensure directories exist
        for directory in [self.docs_dir, self.modules_dir, self.concepts_dir, 
                         self.guides_dir, self.api_dir]:
            os.makedirs(directory, exist_ok=True)
            
        logger.info(f"Documentation manager initialized with project root: {self.project_root}")
    
    def find_python_modules(self) -> List[str]:
        """Find all Python modules in the project"""
        python_files = []
        
        # Find all Python files in the services directory
        services_pattern = os.path.join(self.project_root, 'services', '**', '*.py')
        logger.info(f"Searching for Python files in: {services_pattern}")
        python_files.extend(glob.glob(services_pattern, recursive=True))
        
        # Add core.py
        core_path = os.path.join(self.project_root, 'core.py')
        if os.path.exists(core_path):
            python_files.append(core_path)
        
        # Exclude test files and __init__.py
        python_files = [f for f in python_files if not (
            f.endswith('__init__.py') or 
            'test_' in os.path.basename(f) or
            os.path.basename(f).startswith('_')
        )]
        
        logger.info(f"Found {len(python_files)} Python files: {python_files}")
        return python_files
    
    def generate_module_docs(self, module_paths: List[str]) -> None:
        """Generate documentation for all modules"""
        logger.info(f"Generating documentation for {len(module_paths)} modules")
        
        for module_path in module_paths:
            try:
                # Get module name
                module_name = os.path.splitext(os.path.basename(module_path))[0]
                logger.info(f"Processing module: {module_name}")
                
                # Generate documentation
                doc_item = self.doc_generator.document_module_from_file(module_path)
                
                if doc_item:
                    # Save to markdown file
                    output_path = os.path.join(self.modules_dir, f"{module_name}.md")
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.write(self._format_module_doc(doc_item, module_path))
                    
                    logger.info(f"Documentation saved to {output_path}")
            except Exception as e:
                logger.error(f"Error processing {module_path}: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
    
    def _format_module_doc(self, doc_item: DocItem, module_path: str) -> str:
        """Format module documentation with additional metadata"""
        rel_path = os.path.relpath(module_path, self.project_root)
        
        # Build header
        header = f"# {doc_item.name}\n\n"
        header += f"**Path:** `{rel_path}`\n\n"
        
        # Add module docstring
        content = f"## Overview\n\n{doc_item.docstring or 'No description available.'}\n\n"
        
        # Add table of contents
        toc = "## Table of Contents\n\n"
        
        # Add classes to TOC
        class_items = [child for child in doc_item.children if child.item_type == 'class']
        if class_items:
            toc += "- [Classes](#classes)\n"
            for class_item in class_items:
                toc += f"  - [{class_item.name}](#class-{class_item.name.lower()})\n"
        
        # Add functions to TOC
        func_items = [child for child in doc_item.children if child.item_type == 'function']
        if func_items:
            toc += "- [Functions](#functions)\n"
            for func_item in func_items:
                toc += f"  - [{func_item.name}](#function-{func_item.name.lower()})\n"
        
        toc += "- [Dependencies](#dependencies)\n"
        toc += "- [Usage Examples](#usage-examples)\n\n"
        
        content = header + toc + content
        
        # Add classes
        if class_items:
            content += "## Classes\n\n"
            for class_item in class_items:
                content += self._format_class_doc(class_item)
        
        # Add functions
        if func_items:
            content += "## Functions\n\n"
            for func_item in func_items:
                content += self._format_function_doc(func_item)
        
        # Add dependencies section
        content += "## Dependencies\n\n"
        content += "This module depends on the following:\n\n"
        content += "*(Dependencies are automatically detected from imports)*\n\n"
        
        # Add usage examples section
        content += "## Usage Examples\n\n"
        content += "```python\n# Example usage of this module\n# (These examples can be manually added later)\n```\n\n"
        
        # Add footer
        content += f"\n\n---\n\nGenerated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        return content
    
    def _format_class_doc(self, class_item: DocItem) -> str:
        """Format a class's documentation"""
        content = f"<a id=\"class-{class_item.name.lower()}\"></a>\n"
        content += f"### Class: {class_item.name}\n\n"
        
        content += f"{class_item.docstring or 'No description available.'}\n\n"
        
        # Add methods
        method_items = [child for child in class_item.children if child.item_type == 'method']
        if method_items:
            content += "#### Methods\n\n"
            for method_item in method_items:
                content += f"##### `{method_item.signature}`\n\n"
                content += f"{method_item.docstring or 'No description available.'}\n\n"
                
                # Add parameters if available
                if method_item.parameters:
                    content += "Parameters:\n\n"
                    for param in method_item.parameters:
                        content += f"- **{param['name']}** (`{param['type']}`): {param['description']}\n"
                    content += "\n"
                
                # Add return info if available
                if method_item.return_type or method_item.return_description:
                    content += "Returns:\n\n"
                    if method_item.return_type:
                        content += f"- `{method_item.return_type}`: {method_item.return_description or ''}\n"
                    else:
                        content += f"- {method_item.return_description or ''}\n"
                    content += "\n"
        
        return content
    
    def _format_function_doc(self, func_item: DocItem) -> str:
        """Format a function's documentation"""
        content = f"<a id=\"function-{func_item.name.lower()}\"></a>\n"
        content += f"### Function: `{func_item.signature}`\n\n"
        
        content += f"{func_item.docstring or 'No description available.'}\n\n"
        
        # Add parameters if available
        if func_item.parameters:
            content += "Parameters:\n\n"
            for param in func_item.parameters:
                content += f"- **{param['name']}** (`{param['type']}`): {param['description']}\n"
            content += "\n"
        
        # Add return info if available
        if func_item.return_type or func_item.return_description:
            content += "Returns:\n\n"
            if func_item.return_type:
                content += f"- `{func_item.return_type}`: {func_item.return_description or ''}\n"
            else:
                content += f"- {func_item.return_description or ''}\n"
            content += "\n"
        
        return content
    
    def create_business_logic_doc(self) -> None:
        """Create the business logic concepts document"""
        output_path = os.path.join(self.concepts_dir, 'business_logic.md')
        
        content = """# Business Logic Concepts

This document provides an overview of the business logic and ontology used in the xSwarm-V2 system.

## Core Business Concepts

### Business Analysis Process

The xSwarm-V2 system follows a structured approach to business analysis:

1. **Information Gathering**: Collecting data from multiple sources
   - Web articles through WebScraper
   - Financial data through FinancialDataRetriever
   - Expert knowledge through OpenAIAssistant

2. **Data Processing**: Transforming raw data into usable insights
   - Keyword extraction and analysis
   - Text summarization
   - Domain-specific filtering

3. **Intelligence Generation**: Creating business intelligence from processed data
   - Multi-agent analysis
   - Collaborative reasoning
   - Evidence-based recommendations

4. **Output Presentation**: Formatting and delivering insights
   - Structured business reports
   - Evidence citations
   - Confidence scoring

### System Ontology

The system uses the following core entities and their relationships:

#### Business Analyzer
Central orchestrator that coordinates the analysis process and integrates all components.

#### Domain Cache
Manages web content caching with domain awareness, ensuring efficient and respectful data retrieval.

#### Financial Data Retriever
Retrieves and processes financial data, including company metrics, sector performance, and news sentiment.

#### Keyword Analyzer
Extracts and analyzes key terms and concepts from text, providing the semantic foundation for analysis.

#### OpenAI Assistant
Provides expert knowledge and reasoning capabilities through the OpenAI API.

#### Web Scraper
Intelligent web content retriever with content relevance scoring and filtering.

#### Prompt Manager
Optimizes prompts for LLM interactions, ensuring efficient token usage and relevant outputs.

## Integration Points

The following diagram illustrates how these components integrate:

```
BusinessAnalyzer
    ├── WebScraper: Gathers web articles
    ├── FinancialDataRetriever: Provides financial metrics
    ├── KeywordAnalyzer: Extracts key concepts
    ├── OpenAIAssistant: Provides expert reasoning
    ├── DomainCache: Manages caching
    └── PromptManager: Optimizes LLM interactions
```

## Business Rules and Constraints

1. **Domain Access Control**: Trusted domains are prioritized, blocked domains are avoided, and unknown domains are rate-limited.

2. **Information Freshness**: Cache validity is time-bounded to ensure analysis uses current information.

3. **Source Citation**: Business insights include verifiable source citations when enabled.

4. **Financial Analysis Depth**: Financial analysis is tailored to the type of entity (company, sector, or topic).

5. **Agent Collaboration Model**: Multiple specialized agents collaborate to provide comprehensive analysis.

---

This document provides a high-level overview of the business logic. For detailed implementation, refer to the individual module documentation.
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
        logger.info(f"Business logic document created at {output_path}")
    
    def update_readme(self) -> None:
        """Update the README.md file with documentation links"""
        readme_path = os.path.join(self.project_root, 'README.md')
        
        if not os.path.exists(readme_path):
            logger.warning(f"README.md not found at {readme_path}")
            return
        
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if documentation section exists
        doc_section = "## 📚 Documentation\n\n"
        doc_end_markers = ["## ", "# "]
        
        if doc_section in content:
            # Update existing documentation section
            start_idx = content.find(doc_section) + len(doc_section)
            
            # Find the end of the section
            end_idx = len(content)
            for marker in doc_end_markers:
                marker_idx = content.find(marker, start_idx)
                if marker_idx != -1 and marker_idx < end_idx:
                    end_idx = marker_idx
            
            # Generate new documentation links
            doc_links = self._generate_doc_links()
            
            # Replace content
            new_content = content[:start_idx] + doc_links + content[end_idx:]
        else:
            # Add documentation section
            doc_links = self._generate_doc_links()
            
            # Find where to insert
            license_idx = content.find("## License")
            if license_idx != -1:
                new_content = content[:license_idx] + doc_section + doc_links + "\n\n" + content[license_idx:]
            else:
                new_content = content + "\n\n" + doc_section + doc_links + "\n"
        
        # Save updated README
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"README.md updated with documentation links")
    
    def _generate_doc_links(self) -> str:
        """Generate markdown links to documentation files"""
        # Get all module documentation files
        module_docs = glob.glob(os.path.join(self.modules_dir, '*.md'))
        module_names = [os.path.splitext(os.path.basename(doc))[0] for doc in module_docs]
        
        links = "The project documentation is organized as follows:\n\n"
        links += "### Module Documentation\n\n"
        
        for module_name in sorted(module_names):
            rel_path = os.path.join('docs', 'modules', f"{module_name}.md")
            links += f"- [{module_name}]({rel_path})\n"
        
        links += "\n### Conceptual Documentation\n\n"
        links += "- [Business Logic](docs/concepts/business_logic.md)\n"
        
        links += "\n### Maintenance\n\n"
        links += "Documentation is automatically generated using the [generate_docs.py](docs/generate_docs.py) script.\n"
        links += "To update documentation after code changes, run:\n\n"
        links += "```bash\n"
        links += "python docs/generate_docs.py\n"
        links += "```\n\n"
        links += "This ensures documentation stays in sync with the codebase. Documentation follows a modular\n"
        links += "approach where each Python module has its own documentation file.\n"
        
        return links

def main():
    """Main function to generate documentation"""
    start_time = datetime.now()
    logger.info("Starting documentation generation...")
    
    # Initialize documentation manager
    doc_manager = DocumentationManager()
    
    # Find Python modules
    module_paths = doc_manager.find_python_modules()
    logger.info(f"Found {len(module_paths)} Python modules to document")
    
    # Generate module documentation
    doc_manager.generate_module_docs(module_paths)
    
    # Create business logic document
    doc_manager.create_business_logic_doc()
    
    # Update README
    doc_manager.update_readme()
    
    # Print summary
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    logger.info(f"Documentation generation complete in {duration:.2f} seconds")
    logger.info(f"Documentation files saved to: {doc_manager.docs_dir}")

if __name__ == "__main__":
    main() 