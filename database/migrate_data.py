"""
Data Migration Script for Agents and Domains

This script migrates agents from agents.json and domains from the config 
SCRAPER_TRUSTED_DOMAINS and SCRAPER_BLOCKED_DOMAINS to the database.
It provides a mechanism for the application to work with both file-based
and database-based configuration during the transition.
"""

import os
import sys
import json
import logging
import uuid
from datetime import datetime
from urllib.parse import urlparse

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import Config
from database.connection import SessionLocal
from database.models import Agent, Domain

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
AGENTS_FILE = 'agents/agents.json'
DOMAIN_CACHE_FILE = 'cache/domain_index.json'

def clean_domain(domain: str) -> str:
    """Extract and clean a domain name from a URL if needed."""
    # If already a domain (no scheme), return as is
    if '://' not in domain:
        return domain.lower().strip()
    
    # Extract domain from URL
    parsed = urlparse(domain)
    return parsed.netloc.lower().strip()

def migrate_agents(force=False):
    """
    Migrate agents from agents.json to the database.
    
    Args:
        force: If True, reimport even if agent already exists
    
    Returns:
        tuple: (success_count, error_count)
    """
    if not os.path.exists(AGENTS_FILE):
        logger.error(f"Agents file not found: {AGENTS_FILE}")
        return 0, 1
    
    try:
        # Load agents from JSON file
        with open(AGENTS_FILE, 'r', encoding='utf-8') as f:
            agents_data = json.load(f)
        
        logger.info(f"Loaded {len(agents_data)} agents from {AGENTS_FILE}")
        
        # Open database session
        db = SessionLocal()
        try:
            success_count = 0
            error_count = 0
            
            for agent_data in agents_data:
                try:
                    name = agent_data.get('name')
                    version = str(agent_data.get('version', '1.0'))
                    
                    if not name:
                        logger.warning(f"Skipping agent with missing name")
                        error_count += 1
                        continue
                    
                    # Check if agent already exists
                    existing_agent = db.query(Agent).filter(
                        Agent.name == name,
                        Agent.version == version
                    ).first()
                    
                    if existing_agent and not force:
                        logger.info(f"Agent {name} v{version} already exists, skipping")
                        continue
                    
                    # Create or update agent
                    if existing_agent:
                        # Update existing agent
                        existing_agent.system_message = agent_data.get('system_message', '')
                        existing_agent.function_map = agent_data.get('function_map', {})
                        existing_agent.metadata = agent_data.get('metadata', {})
                        existing_agent.api_config = agent_data.get('api_config', {})
                        existing_agent.updated_at = datetime.utcnow()
                        logger.info(f"Updated agent {name} v{version}")
                    else:
                        # Create new agent
                        new_agent = Agent(
                            name=name,
                            version=version,
                            system_message=agent_data.get('system_message', ''),
                            function_map=agent_data.get('function_map', {}),
                            metadata=agent_data.get('metadata', {}),
                            api_config=agent_data.get('api_config', {}),
                            is_active=True,
                            created_at=datetime.utcnow(),  # Add this line
                            updated_at=datetime.utcnow()   # Add this line
                        )
                        db.add(new_agent)
                        logger.info(f"Created agent {name} v{version}")
                    
                    db.commit()
                    success_count += 1
                    
                except Exception as e:
                    db.rollback()
                    logger.error(f"Error migrating agent {agent_data.get('name')}: {str(e)}")
                    error_count += 1
            
            logger.info(f"Agent migration complete: {success_count} successful, {error_count} errors")
            return success_count, error_count
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Error during agent migration: {str(e)}")
        return 0, 1

def migrate_domains(force=False):
    """
    Migrate domains from various sources to the database.
    
    Args:
        force: If True, reimport even if domain already exists
    
    Returns:
        tuple: (success_count, error_count)
    """
    db = SessionLocal()
    try:
        success_count = 0
        error_count = 0
        
        # Get configuration
        config = Config()
        
        # Process trusted domains
        trusted_domains = getattr(config, 'SCRAPER_TRUSTED_DOMAINS', set())
        for domain in trusted_domains:
            try:
                clean_name = clean_domain(domain)
                if not clean_name:
                    continue
                
                # Check if domain already exists
                existing_domain = db.query(Domain).filter(Domain.domain == clean_name).first()
                
                if existing_domain and not force:
                    logger.info(f"Domain {clean_name} already exists as {existing_domain.category}")
                    
                    # Update category if it's different
                    if existing_domain.category != 'trusted':
                        existing_domain.category = 'trusted'
                        existing_domain.updated_at = datetime.utcnow()
                        db.add(existing_domain)
                        db.commit()
                        logger.info(f"Updated domain {clean_name} to trusted")
                    
                    continue
                
                if existing_domain:
                    # Update existing domain
                    existing_domain.category = 'trusted'
                    existing_domain.updated_at = datetime.utcnow()
                    db.add(existing_domain)
                else:
                    # Create new domain
                    new_domain = Domain(
                        domain=clean_name,
                        category='trusted',
                        access_count=0,
                        first_seen=datetime.utcnow(),
                        metadata={'source': 'migration_from_config'}
                    )
                    db.add(new_domain)
                
                db.commit()
                success_count += 1
                
            except Exception as e:
                db.rollback()
                logger.error(f"Error migrating trusted domain {domain}: {str(e)}")
                error_count += 1
        
        # Process blocked domains
        blocked_domains = getattr(config, 'SCRAPER_BLOCKED_DOMAINS', set())
        for domain in blocked_domains:
            try:
                clean_name = clean_domain(domain)
                if not clean_name:
                    continue
                
                # Check if domain already exists
                existing_domain = db.query(Domain).filter(Domain.domain == clean_name).first()
                
                if existing_domain and not force:
                    logger.info(f"Domain {clean_name} already exists as {existing_domain.category}")
                    
                    # Update category if it's different
                    if existing_domain.category != 'blocked':
                        existing_domain.category = 'blocked'
                        existing_domain.updated_at = datetime.utcnow()
                        db.add(existing_domain)
                        db.commit()
                        logger.info(f"Updated domain {clean_name} to blocked")
                    
                    continue
                
                if existing_domain:
                    # Update existing domain
                    existing_domain.category = 'blocked'
                    existing_domain.updated_at = datetime.utcnow()
                    db.add(existing_domain)
                else:
                    # Create new domain
                    new_domain = Domain(
                        domain=clean_name,
                        category='blocked',
                        access_count=0,
                        first_seen=datetime.utcnow(),
                        metadata={'source': 'migration_from_config'}
                    )
                    db.add(new_domain)
                
                db.commit()
                success_count += 1
                
            except Exception as e:
                db.rollback()
                logger.error(f"Error migrating blocked domain {domain}: {str(e)}")
                error_count += 1
        
        # Try to process domain cache if it exists
        if os.path.exists(DOMAIN_CACHE_FILE):
            try:
                with open(DOMAIN_CACHE_FILE, 'r', encoding='utf-8') as f:
                    domain_cache = json.load(f)
                
                # Process domains in the cache
                if 'domains' in domain_cache:
                    for domain_name, domain_info in domain_cache['domains'].items():
                        try:
                            clean_name = clean_domain(domain_name)
                            if not clean_name:
                                continue
                            
                            # Skip if already processed as trusted or blocked
                            existing_domain = db.query(Domain).filter(Domain.domain == clean_name).first()
                            if existing_domain:
                                continue
                            
                            # Create new domain as 'unknown' category
                            first_seen = domain_info.get('first_seen')
                            last_accessed = domain_info.get('last_accessed')
                            
                            new_domain = Domain(
                                domain=clean_name,
                                category='unknown',
                                access_count=len(domain_info.get('urls', [])),
                                first_seen=datetime.fromisoformat(first_seen) if first_seen else datetime.utcnow(),
                                last_accessed=datetime.fromisoformat(last_accessed) if last_accessed else None,
                                metadata={'source': 'migration_from_cache'}
                            )
                            db.add(new_domain)
                            db.commit()
                            success_count += 1
                            
                        except Exception as e:
                            db.rollback()
                            logger.error(f"Error migrating cached domain {domain_name}: {str(e)}")
                            error_count += 1
            
            except Exception as e:
                logger.warning(f"Error processing domain cache file: {str(e)}")
        
        logger.info(f"Domain migration complete: {success_count} successful, {error_count} errors")
        return success_count, error_count
        
    except Exception as e:
        logger.error(f"Error during domain migration: {str(e)}")
        return 0, 1
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate agents and domains to database")
    parser.add_argument("--agents", action="store_true", help="Migrate agents from agents.json")
    parser.add_argument("--domains", action="store_true", help="Migrate domains from config")
    parser.add_argument("--force", action="store_true", help="Force reimport even if items exist")
    parser.add_argument("--all", action="store_true", help="Migrate both agents and domains")
    
    args = parser.parse_args()
    
    # Default to all if nothing specified
    if not (args.agents or args.domains or args.all):
        args.all = True
    
    if args.agents or args.all:
        agent_success, agent_errors = migrate_agents(args.force)
        print(f"Agents migration: {agent_success} successful, {agent_errors} errors")
    
    if args.domains or args.all:
        domain_success, domain_errors = migrate_domains(args.force)
        print(f"Domains migration: {domain_success} successful, {domain_errors} errors")