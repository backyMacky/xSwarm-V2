 
import time
import random
from colorama import init, Fore, Back, Style

 

# Initialize colorama for cross-platform colored terminal output
init()

from core import *

# -----------------------------------
# ASCII Art and Loading Messages
# -----------------------------------

SWARM_LOGO = """
   ██████╗    ██╗    ██╗     █████╗    ██████╗    ███╗   ███╗
  ██╔════╝    ██║    ██║    ██╔══██╗   ██╔══██╗   ████╗ ████║
  ╚█████╗     ██║ █╗ ██║    ███████║   ██████╔╝   ██╔████╔██║
   ╚═══██╗    ██║███╗██║    ██╔══██║   ██╔══██╗   ██║╚██╔╝██║
  ██████╔╝    ╚███╔███╔╝    ██║  ██║   ██║  ██║   ██║ ╚═╝ ██║
  ╚═════╝      ╚══╝╚══╝     ╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚═╝     ╚═╝
"""

LOADING_MESSAGES = [
    "Waking up the AI agents... They're not morning people 🤖☕",
    "Brewing algorithmic coffee for our digital workforce...",
    "Teaching the agents to play nice with each other...",
    "Untangling the neural networks... they got into the spaghetti code again!",
    "Polishing the digital crystal ball for predictions...",
    "Feeding the data hamsters that power our analytics...",
    "Convincing our AI not to take over the world today...",
    "Sharpening the digital scissors for web scraping...",
    "Loading digital consciousness... please wait...",
    "Synchronizing with parallel universes where the code works perfectly...",
    "Bribing the CPU with extra electrons for better performance...",
    "Calculating the meaning of life, the universe, and your business strategy...",
    "Breaking down complex problems into smaller, equally frustrating problems...",
    "Teaching AI to understand human humor... still working on it!",
    "Applying machine learning to predict when the coffee machine will break...",
]

def display_loading_animation(duration=3, message=None):
    """Display a loading animation with an optional message."""
    animation = "|/-\\"
    start_time = time.time()
    i = 0
    
    if not message:
        message = random.choice(LOADING_MESSAGES)
    
    print()  # Empty line for spacing
    while time.time() - start_time < duration:
        print(f"{Fore.CYAN}{animation[i % len(animation)]}{Style.RESET_ALL} {Fore.YELLOW}{message}{Style.RESET_ALL}", end="\r")
        time.sleep(0.1)
        i += 1
    print(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")
    print()  # Empty line for spacing

def show_startup_sequence():
    """Show a fun and informative startup sequence."""
    print(f"\n{Fore.CYAN}{SWARM_LOGO}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}Welcome to xSwarm AI Platform{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'=' * 70}{Style.RESET_ALL}\n")
    
    display_loading_animation(2, "Initializing system components...")
    display_loading_animation(1.5, "Loading AI modules and dependencies...")
    display_loading_animation(1, "Connecting to OpenAI services...")
    display_loading_animation(1.5, "Preparing web scrapers and data analyzers...")
    display_loading_animation(1.5, "Setting up agent communication channels...")
    display_loading_animation(1, "Warming up the neural networks...")
    display_loading_animation(2, "Checking environment configuration...")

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
    # Initialize the database
    from database.connection import init_db
    try:
        init_db()
        print(f"{Fore.GREEN}Database initialized successfully{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}Error initializing database: {str(e)}{Style.RESET_ALL}")
    
    # Initialize Redis cache hooks if Redis is enabled
    from database.cache_hooks import setup_cache_invalidation_hooks
    try:
        setup_cache_invalidation_hooks()
        print(f"{Fore.GREEN}Cache invalidation hooks set up successfully{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}Could not set up cache invalidation hooks: {str(e)}{Style.RESET_ALL}")
    
    # Show the startup animation
    show_startup_sequence()
    
    # Ensure that the necessary environment variables are set
    missing_vars = []
    required_vars = ['OPENAI_API_KEY', 'SECRET_KEY', 'ASSISTANT_ID', 'VECTOR_STORE_IDS', 'GOOGLE_API_KEY', 'GOOGLE_SEARCH_ENGINE_ID']
    
    print(f"{Fore.CYAN}Checking required environment variables...{Style.RESET_ALL}")
    for var in required_vars:
        if not getattr(config, var):
            missing_vars.append(var)
            print(f"  {Fore.RED}✗ {var} is missing{Style.RESET_ALL}")
        else:
            print(f"  {Fore.GREEN}✓ {var} is set{Style.RESET_ALL}")
    
    if missing_vars:
        print(f"\n{Fore.RED}Error: Missing required environment variables: {', '.join(missing_vars)}{Style.RESET_ALL}")
        print(f"{Fore.RED}Please check your configuration and try again.{Style.RESET_ALL}")
        exit(1)
    
    print(f"\n{Fore.GREEN}All systems nominal! Starting xSwarm platform...{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}Server starting at: http://0.0.0.0:5000{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'=' * 70}{Style.RESET_ALL}\n")
    
    # Run the Flask app
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)