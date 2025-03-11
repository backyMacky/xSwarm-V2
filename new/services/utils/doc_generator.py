"""
Documentation Generator for xSwarm-V2
This module provides automatic documentation generation for classes and functions,
with support for collecting, organizing, and exporting documentation in various formats.
"""

import inspect
import os
import re
import json
import sys
import logging
import importlib
from typing import Dict, List, Any, Optional, Callable, Set, Union
from datetime import datetime

from services.utils.event_system import EventSystem, EventType


class DocItem:
    """Represents a documentation item for a function, method, class, or module"""
    
    def __init__(self, 
                name: str, 
                item_type: str,
                docstring: str = None,
                parent: str = None,
                signature: str = None,
                source_file: str = None,
                source_line: int = None):
        """
        Initialize a documentation item
        
        Args:
            name (str): Name of the item
            item_type (str): Type of item (function, method, class, module)
            docstring (str, optional): Docstring of the item
            parent (str, optional): Parent item name
            signature (str, optional): Signature for functions/methods
            source_file (str, optional): Source file path
            source_line (int, optional): Line number in source file
        """
        self.name = name
        self.item_type = item_type
        self.docstring = docstring or ""
        self.parent = parent
        self.signature = signature
        self.source_file = source_file
        self.source_line = source_line
        self.children = []
        self.decorated_by = []
        self.parameters = []
        self.return_type = None
        self.return_description = None
        self.examples = []
        
        # Parse docstring
        self._parse_docstring()
    
    def _parse_docstring(self):
        """Parse the docstring to extract structured information"""
        if not self.docstring:
            return
            
        # Extract parameters section
        params_match = re.search(r'Args:(.*?)(?:Returns:|Raises:|Examples:|$)', 
                                self.docstring, re.DOTALL)
        if params_match:
            params_text = params_match.group(1).strip()
            param_matches = re.findall(r'(\w+)\s*\(([^)]*)\):\s*(.*?)(?=\w+\s*\([^)]*\):|$)', 
                                      params_text + ' ', re.DOTALL)
            
            for param_name, param_type, param_desc in param_matches:
                self.parameters.append({
                    'name': param_name,
                    'type': param_type.strip(),
                    'description': param_desc.strip()
                })
        
        # Extract return section
        returns_match = re.search(r'Returns:(.*?)(?:Raises:|Examples:|$)', 
                                 self.docstring, re.DOTALL)
        if returns_match:
            returns_text = returns_match.group(1).strip()
            return_type_match = re.match(r'([^:]+):(.*)', returns_text, re.DOTALL)
            
            if return_type_match:
                self.return_type = return_type_match.group(1).strip()
                self.return_description = return_type_match.group(2).strip()
            else:
                self.return_description = returns_text
        
        # Extract examples
        examples_match = re.search(r'Examples:(.*?)(?:$)', self.docstring, re.DOTALL)
        if examples_match:
            examples_text = examples_match.group(1).strip()
            self.examples = [example.strip() for example in examples_text.split('\n\n') if example.strip()]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation"""
        return {
            'name': self.name,
            'type': self.item_type,
            'docstring': self.docstring,
            'parent': self.parent,
            'signature': self.signature,
            'source_file': self.source_file,
            'source_line': self.source_line,
            'parameters': self.parameters,
            'return_type': self.return_type,
            'return_description': self.return_description,
            'examples': self.examples,
            'decorated_by': self.decorated_by,
            'children': [child.to_dict() for child in self.children]
        }
    
    def to_markdown(self, level: int = 1) -> str:
        """
        Generate markdown documentation
        
        Args:
            level (int): Heading level
            
        Returns:
            str: Markdown documentation
        """
        heading = '#' * level
        result = [f"{heading} {self.name}"]
        
        if self.signature:
            result.append(f"```python\n{self.signature}\n```")
        
        if self.docstring:
            # Get the first line/paragraph as summary
            summary = self.docstring.split('\n\n')[0].strip()
            result.append(summary)
        
        if self.source_file:
            result.append(f"*Defined in [{os.path.basename(self.source_file)}]('{self.source_file}'):{self.source_line}*")
        
        if self.parameters:
            result.append(f"{heading}# Parameters")
            for param in self.parameters:
                result.append(f"- **{param['name']}** (`{param['type']}`): {param['description']}")
        
        if self.return_type or self.return_description:
            result.append(f"{heading}# Returns")
            if self.return_type:
                result.append(f"- `{self.return_type}`: {self.return_description or ''}")
            else:
                result.append(self.return_description or '')
        
        if self.examples:
            result.append(f"{heading}# Examples")
            for example in self.examples:
                result.append(f"```python\n{example}\n```")
        
        if self.children:
            result.append("")
            for child in self.children:
                result.append(child.to_markdown(level + 1))
        
        return "\n\n".join(result)


class DocGenerator:
    """Generates documentation for Python modules, classes, and functions"""
    
    def __init__(self):
        """Initialize the documentation generator"""
        self.logger = logging.getLogger(__name__)
        self.event_system = EventSystem()
        self.docs = {}  # Stores all documentation items by fully qualified name
        self.modules_processed = set()
        
        # Create output directories
        self.output_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "docs"
        )
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    
    def document_object(self, obj: Any, name: str = None, parent: str = None) -> Optional[DocItem]:
        """
        Generate documentation for an object
        
        Args:
            obj (Any): Object to document
            name (str, optional): Override name
            parent (str, optional): Parent item name
            
        Returns:
            Optional[DocItem]: Documentation item or None
        """
        if obj is None:
            return None
            
        obj_name = name or getattr(obj, '__name__', str(obj))
        full_name = f"{parent}.{obj_name}" if parent else obj_name
        
        try:
            # Skip already processed objects
            if full_name in self.docs:
                return self.docs[full_name]
            
            # Get object information
            doc_item = None
            
            if inspect.ismodule(obj):
                # Module documentation
                doc_item = self._document_module(obj, full_name)
            elif inspect.isclass(obj):
                # Class documentation
                doc_item = self._document_class(obj, full_name, parent)
            elif inspect.isfunction(obj) or inspect.ismethod(obj):
                # Function/method documentation
                doc_item = self._document_function(obj, full_name, parent)
                
            if doc_item:
                self.docs[full_name] = doc_item
                
                # Emit event
                self.event_system.emit(
                    EventType.INFO,
                    f"Documented {doc_item.item_type}: {full_name}",
                    source="DocGenerator"
                )
                
            return doc_item
            
        except Exception as e:
            self.logger.error(f"Error documenting {full_name}: {str(e)}")
            return None
    
    def _document_module(self, module, full_name: str) -> DocItem:
        """Document a module"""
        # Skip if already processed
        if module in self.modules_processed:
            return self.docs.get(full_name)
            
        self.modules_processed.add(module)
        
        # Create documentation item
        doc_item = DocItem(
            name=module.__name__,
            item_type='module',
            docstring=inspect.getdoc(module),
            source_file=getattr(module, '__file__', None)
        )
        
        # Document module members
        for member_name, member in inspect.getmembers(module):
            # Skip private members and imported modules
            if member_name.startswith('_'):
                continue
                
            # Skip imported items from other modules
            if hasattr(member, '__module__') and member.__module__ != module.__name__:
                continue
                
            # Document the member
            child_doc = self.document_object(member, member_name, full_name)
            if child_doc:
                doc_item.children.append(child_doc)
        
        return doc_item
    
    def _document_class(self, cls, full_name: str, parent: str) -> DocItem:
        """Document a class"""
        # Get source file and line number
        try:
            source_file = inspect.getsourcefile(cls)
            source_lines, source_line = inspect.getsourcelines(cls)
        except (TypeError, IOError):
            source_file = None
            source_line = None
        
        # Create documentation item
        doc_item = DocItem(
            name=cls.__name__,
            item_type='class',
            docstring=inspect.getdoc(cls),
            parent=parent,
            source_file=source_file,
            source_line=source_line
        )
        
        # Document class methods and properties
        for member_name, member in inspect.getmembers(cls):
            # Skip private members or inherited members
            if member_name.startswith('_') or not hasattr(member, '__qualname__'):
                continue
                
            # Skip if not defined in this class
            if not member.__qualname__.startswith(cls.__qualname__):
                continue
                
            # Document the member
            child_doc = self.document_object(member, member_name, full_name)
            if child_doc:
                doc_item.children.append(child_doc)
        
        return doc_item
    
    def _document_function(self, func, full_name: str, parent: str) -> DocItem:
        """Document a function or method"""
        # Get source file and line number
        try:
            source_file = inspect.getsourcefile(func)
            source_lines, source_line = inspect.getsourcelines(func)
        except (TypeError, IOError):
            source_file = None
            source_line = None
        
        # Get function signature
        try:
            signature = str(inspect.signature(func))
        except (ValueError, TypeError):
            signature = "()"
            
        # Function or method?
        if parent and '.' in parent and not parent.endswith('module'):
            item_type = 'method'
        else:
            item_type = 'function'
        
        # Create documentation item
        doc_item = DocItem(
            name=func.__name__,
            item_type=item_type,
            docstring=inspect.getdoc(func),
            parent=parent,
            signature=f"{func.__name__}{signature}",
            source_file=source_file,
            source_line=source_line
        )
        
        # Check for decorators
        if hasattr(func, '__closure__') and func.__closure__:
            # This is an approximation, as it's hard to reliably detect all decorators
            doc_item.decorated_by.append("has_decorators")
        
        return doc_item
    
    def document_module_by_name(self, module_name: str) -> Optional[DocItem]:
        """
        Generate documentation for a module by name
        
        Args:
            module_name (str): Module name to import and document
            
        Returns:
            Optional[DocItem]: Documentation item or None
        """
        try:
            module = importlib.import_module(module_name)
            return self.document_object(module)
        except ImportError as e:
            self.logger.error(f"Error importing module {module_name}: {str(e)}")
            return None
    
    def document_module_from_file(self, file_path: str) -> Optional[DocItem]:
        """
        Generate documentation for a module from a file path
        
        Args:
            file_path (str): Path to Python file
            
        Returns:
            Optional[DocItem]: Documentation item or None
        """
        if not os.path.exists(file_path) or not file_path.endswith('.py'):
            self.logger.error(f"Invalid Python file: {file_path}")
            return None
            
        # Extract module name from path
        module_name = os.path.basename(file_path).replace('.py', '')
        
        # Add module directory to import path
        module_dir = os.path.dirname(file_path)
        if module_dir not in sys.path:
            sys.path.insert(0, module_dir)
            
        # Try to import the module
        try:
            module = importlib.import_module(module_name)
            return self.document_object(module)
        except ImportError as e:
            self.logger.error(f"Error importing module from {file_path}: {str(e)}")
            return None
        finally:
            # Clean up import path
            if module_dir in sys.path:
                sys.path.remove(module_dir)
    
    def export_docs_to_markdown(self, output_dir: str = None) -> List[str]:
        """
        Export all documentation to markdown files
        
        Args:
            output_dir (str, optional): Directory to write files to
            
        Returns:
            List[str]: List of generated file paths
        """
        output_dir = output_dir or os.path.join(self.output_dir, "markdown")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        generated_files = []
        
        # Create index file
        index_path = os.path.join(output_dir, "index.md")
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write("# API Documentation\n\n")
            f.write(f"Generated on {datetime.now().isoformat()}\n\n")
            
            # Add links to module docs
            f.write("## Modules\n\n")
            for name, doc_item in self.docs.items():
                if doc_item.item_type == 'module':
                    module_file = f"{name.replace('.', '_')}.md"
                    f.write(f"- [{name}]({module_file})\n")
                    
        generated_files.append(index_path)
        
        # Create files for each module
        for name, doc_item in self.docs.items():
            if doc_item.item_type == 'module':
                file_path = os.path.join(output_dir, f"{name.replace('.', '_')}.md")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(doc_item.to_markdown())
                generated_files.append(file_path)
        
        return generated_files
    
    def export_docs_to_json(self, output_dir: str = None) -> str:
        """
        Export all documentation to a JSON file
        
        Args:
            output_dir (str, optional): Directory to write file to
            
        Returns:
            str: Path to generated file
        """
        output_dir = output_dir or os.path.join(self.output_dir, "json")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        # Convert all docs to dictionaries
        docs_dict = {name: doc.to_dict() for name, doc in self.docs.items()}
        
        # Write to file
        output_file = os.path.join(output_dir, "api_documentation.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(docs_dict, f, indent=2)
            
        return output_file
    
    def generate_docs_for_directory(self, directory: str) -> List[DocItem]:
        """
        Generate documentation for all Python files in a directory
        
        Args:
            directory (str): Directory to scan
            
        Returns:
            List[DocItem]: List of generated documentation items
        """
        if not os.path.exists(directory) or not os.path.isdir(directory):
            self.logger.error(f"Invalid directory: {directory}")
            return []
            
        doc_items = []
        
        # Walk through directory
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.endswith('.py') and not file.startswith('_'):
                    file_path = os.path.join(root, file)
                    doc_item = self.document_module_from_file(file_path)
                    if doc_item:
                        doc_items.append(doc_item)
        
        return doc_items 