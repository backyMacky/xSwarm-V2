# import ssl
#if not hasattr(ssl, 'wrap_socket'):
#    #ssl.wrap_socket = ssl.SSLSocket
#import eventlet.green.thread as green_thread
#if not hasattr(green_thread, 'daemon_threads_allowed'):
#    green_thread.daemon_threads_allowed = True  # or set it to a suitable default value
#import eventlet
#eventlet.monkey_patch()

# Configure system-wide encoding for logging
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Configure logging
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

from core import *


# -----------------------------------
# Web Scraping and Keyword Analysis
# -----------------------------------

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

from services.webscraper import WebScraper

from services.keyword_analyzer import KeywordAnalyzer

from agents.agent_functions import AgentFunctionHandler

from services.financial_data_retriever import FinancialDataRetriever
       
        
# -----------------------------------
# OpenAI Assistant Integration
# -----------------------------------

from services.openai import OpenAIAssistant
       
# -----------------------------------
# Librarian Agent
# -----------------------------------

from agents.librarian_agent import LibrarianAgent

from services.domain_cache import DomainCache

# -----------------------------------
# Agent Factory
# -----------------------------------

from agents.agent_factory import *

# -----------------------------------
# Business Analyzer
# -----------------------------------

from services.utils.progressmonitor import *
from services.business_analyzer import BusinessAnalyzer

# -----------------------------------
# Flask Application Setup
# -----------------------------------

from backend.app import *

# -----------------------------------
# HTML Template
# -----------------------------------

from templates.tools.html_template import HTML_TEMPLATE
from templates.tools.agent_management_template import AGENT_MANAGEMENT_TEMPLATE

# -----------------------------------
# Flask Routes
# -----------------------------------

def get_selected_agents(selected_agents_raw):
    """Update function to use new validation"""
    selected_agents = []
    for agent_str in selected_agents_raw:
        parts = agent_str.split('|')
        if len(parts) != 2:
            logger.warning(f"Invalid agent format: {agent_str}")
            continue
            
        agent = AgentFactory.get_agent(parts[0], parts[1])
        if agent:
            selected_agents.append({
                'name': parts[0],
                'version': parts[1]
            })
            
    return selected_agents

def validate_form_data(project_brief, selected_agents, temperature, max_round):
    """
    Validates the form data and returns a list of error messages if any validation fails.
    """
    errors = []
    if not project_brief:
        errors.append("Project brief cannot be empty.")
    if not selected_agents:
        errors.append("Please select at least one agent to run.")
    if not (0 <= temperature <= 1):
        errors.append("Temperature must be between 0 and 1.")
    if max_round <= 0:
        errors.append("Max rounds must be a positive integer.")
    return errors

# Add this new class to your Python code, before the Flask routes

import backend.socketio.socketio
import backend.routes.core

# -----------------------------------
# Entry Point
# -----------------------------------

if __name__ == "__main__":
    # Ensure that the necessary environment variables are set
    missing_vars = []
    required_vars = ['OPENAI_API_KEY', 'SECRET_KEY', 'ASSISTANT_ID', 'VECTOR_STORE_IDS', 'GOOGLE_API_KEY', 'GOOGLE_SEARCH_ENGINE_ID']
    for var in required_vars:
        if not getattr(config, var):
            missing_vars.append(var)
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        exit(1)
    
    # Log the agents file location
    # logger.info(f"Agents file location: {os.path.abspath(AgentFactory.AGENT_FILE)}")

    # Run the Flask app
    socketio.run(app, host='0.0.0.0', port=int(os.environ.get('FLASK_RUN_PORT', 5000)), debug=False)