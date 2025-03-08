"""
Module: markdown_converter.py

Overview:
This utility module provides functions for converting markdown text to HTML with advanced 
formatting options and Tailwind CSS styling. It's designed to produce visually appealing,
consistently styled content for the AI Business Analyzer Pro platform's web interface.

The module handles various markdown features including:
- Standard markdown elements (headings, paragraphs, bold, italic, etc.)
- Tables with responsive styling
- Code blocks with syntax highlighting
- Nested lists with proper indentation
- Blockquotes with styling
- Table of contents generation
- Smart typography replacements
- Custom attribute lists

Integration points:
- Used by agent response formatters to convert markdown outputs to styled HTML
- Leveraged by the web interface to display formatted analysis results
- Applied to documentation display throughout the application

The enhanced HTML output includes accessibility features, responsive design elements,
and consistent styling that matches the application's design system.
"""

from core import *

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

