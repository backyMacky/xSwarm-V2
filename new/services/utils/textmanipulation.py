"""
Module: textmanipulation.py

Overview:
This utility module provides a collection of functions for manipulating and transforming text
in various formats. It's designed to handle text processing tasks throughout the AI Business
Analyzer Pro platform, with a focus on content extraction, formatting, and presentation.

Key functionalities include:
- Extracting and processing lists from unstructured text
- Converting markdown content to HTML with custom styling
- Formatting agent names for consistent display in the UI
- Handling special text patterns and structures
- Supporting text transformation for various output formats

The module serves as a central repository for text processing utilities that are used
across different components of the system, ensuring consistent text handling and
presentation throughout the application.

Integration points:
- Used by agents to structure their output
- Leveraged by the UI components to format and display text
- Applied in report generation for consistent formatting
- Utilized in data export functions for various formats
"""

from core import *

def _extract_lists_from_text(text: str) -> tuple[str, list]:
    """
    Helper function to extract lists from text while preserving non-list content.
    Returns the non-list text and a list of list items with their indentation levels.
    """
    list_items = []
    non_list_parts = []
    current_text = ''
    
    # Split text into segments based on bullet points
    segments = text.replace('\n- ', '||||- ').replace('- ', '||||- ').split('||||')
    
    for segment in segments:
        if segment.startswith('- '):
            # Process any accumulated non-list text
            if current_text.strip():
                non_list_parts.append(current_text.strip())
                current_text = ''
                
            # Count leading spaces for indentation
            indent = len(segment) - len(segment.lstrip())
            content = segment[2:].strip()  # Remove "- " and whitespace
            list_items.append((indent, content))
        else:
            current_text += segment
            
    # Add any remaining non-list text
    if current_text.strip():
        non_list_parts.append(current_text.strip())
        
    return ' '.join(non_list_parts), list_items
    
def markdown_to_html(markdown_text: str, add_container: bool = True) -> str:
    """
    Convert markdown text to HTML with comprehensive formatting and Tailwind CSS classes.
    
    Args:
        markdown_text (str): The markdown text to convert
        add_container (bool): Whether to wrap content in a container div
        
    Returns:
        str: HTML formatted text with Tailwind CSS classes
    """
    if not markdown_text:
        return ""

    try:
        # Initialize Markdown with desired extensions
        md = markdown.Markdown(
            extensions=[
                'tables',           
                'toc',              
                'nl2br',            
                'sane_lists',       
                'smarty',           
                'attr_list'         
            ],
            extension_configs={
                'codehilite': {
                    'guess_lang': False,
                    'use_pygments': False,
                }
            },
            output_format='html5'
        )

        # Convert Markdown to initial HTML
        initial_html = md.convert(markdown_text)

        # Parse with BeautifulSoup for manipulation
        soup = BeautifulSoup(initial_html, 'html.parser')

        # Define Tailwind CSS classes for different HTML elements
        element_classes = {
            'h1': ["text-4xl", "font-extrabold", "text-gray-900", "my-6"],
            'h2': ["text-3xl", "font-bold", "text-gray-800", "my-5"],
            'h3': ["text-2xl", "font-semibold", "text-gray-700", "my-4"],
            'h4': ["text-xl", "font-medium", "text-gray-600", "my-3"],
            'h5': ["text-lg", "font-medium", "text-gray-600", "my-2"],
            'h6': ["text-base", "font-medium", "text-gray-600", "my-2"],
            'p': ["text-base", "text-gray-700", "my-4", "leading-relaxed"],
            'strong': ["font-semibold", "text-gray-900"],
            'em': ["italic", "text-gray-700"],
            'a': ["text-blue-600", "hover:underline"],
            'ul': ["list-disc", "ml-6", "my-4", "text-gray-700", "space-y-2"],
            'ol': ["list-decimal", "ml-6", "my-4", "text-gray-700", "space-y-2"],
            'li': ["my-1"],
            'hr': ["my-8", "border-t", "border-gray-200"],
            'table': ["min-w-full", "divide-y", "divide-gray-200", "my-4"],
            'th': ["px-6", "py-3", "bg-gray-50", "text-left", "text-xs", "font-medium", "text-gray-500", "uppercase", "tracking-wider"],
            'td': ["px-6", "py-4", "whitespace-nowrap", "text-sm", "text-gray-700"],
            'img': ["rounded", "my-4"],
            'figure': ["my-4"],
            'figcaption': ["text-sm", "text-gray-500", "mt-1", "text-center"],
        }

        # Apply Tailwind classes to elements
        for tag_name, classes in element_classes.items():
            for tag in soup.find_all(tag_name):
                existing_classes = tag.get('class', [])
                tag['class'] = existing_classes + classes

        # Handle nested lists
        for ul in soup.find_all('ul'):
            ul['class'] = ul.get('class', []) + ['list-disc', 'ml-6']
            for nested_li in ul.find_all('li'):
                nested_li['class'] = nested_li.get('class', []) + ['my-1']

        for ol in soup.find_all('ol'):
            ol['class'] = ol.get('class', []) + ['list-decimal', 'ml-6']
            for nested_li in ol.find_all('li'):
                nested_li['class'] = nested_li.get('class', []) + ['my-1']

        # Handle images
        for img in soup.find_all('img'):
            img['class'].append("max-w-full")
            img['alt'] = img.get('alt', '')

        # Handle links
        for a in soup.find_all('a', href=True):
            a['target'] = '_blank'
            a['rel'] = 'noopener noreferrer'

        # Remove pre and code tags
        for tag in soup.find_all(['pre', 'code']):
            tag.unwrap()

        if add_container:
            # Wrap in container div
            container = soup.new_tag('div')
            container['class'] = 'prose prose-lg max-w-none text-gray-700 space-y-4'
            for element in soup.contents:
                container.append(element.extract())
            soup.append(container)

        # Convert back to string
        html_output = str(soup)

        # Clean up HTML entities
        replacements = {
            '&lt;': '<',
            '&gt;': '>',
            '&quot;': '"',
            '&#39;': "'",
            '&amp;': '&'
        }
        for old, new in replacements.items():
            html_output = html_output.replace(old, new)

        return html_output

    except Exception as e:
        logging.error(f"Error in markdown_to_html conversion: {str(e)}")
        escaped_text = markdown_text.replace('<', '&lt;').replace('>', '&gt;')
        return f'<div class="text-gray-700 whitespace-pre-wrap">{escaped_text}</div>'
def format_agent_name(name: str) -> str:
    """
    Format agent name by replacing underscores with spaces and capitalizing words.
    
    Args:
        name (str): The agent name to format
        
    Returns:
        str: Formatted agent name
    """
    # Split by underscores and capitalize each word
    words = name.replace('_', ' ').split()
    capitalized_words = [word.capitalize() for word in words]
    return ' '.join(capitalized_words)