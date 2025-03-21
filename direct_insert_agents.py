#!/usr/bin/env python3
"""
Direct Agent Insertion Script

This script directly reads agents.json and inserts the data into the database,
bypassing the migration system to ensure data is transferred.
"""

import os
import sys
import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("direct-insert")

def load_agents_from_json():
    """Load agent definitions from JSON file."""
    agents_file = 'agents/agents.json'
    
    if not os.path.exists(agents_file):
        logger.error(f"Agents file not found: {agents_file}")
        return None
        
    try:
        with open(agents_file, 'r', encoding='utf-8') as f:
            agents = json.load(f)
            logger.info(f"Successfully loaded {len(agents)} agents from JSON file")
            return agents
    except Exception as e:
        logger.error(f"Error reading agents file: {str(e)}")
        return None

def insert_agents_into_database(agents):
    """Insert agents directly into the database."""
    try:
        from database.connection import SessionLocal
        from database.models import Agent
        from sqlalchemy.exc import IntegrityError
        
        if not agents:
            logger.error("No agents to insert")
            return False
        
        db = SessionLocal()
        try:
            success_count = 0
            error_count = 0
            
            for agent_data in agents:
                try:
                    # Extract basic information
                    name = agent_data.get('name')
                    version = str(agent_data.get('version', '1.0'))
                    description = agent_data.get('metadata', {}).get('description', '')
                    
                    if not name:
                        logger.warning("Skipping agent with missing name")
                        error_count += 1
                        continue
                    
                    # Convert metadata for database storage
                    metadata = agent_data.get('metadata', {})
                    meta_info = json.dumps({
                        "tags": metadata.get('tags', []),
                        "capabilities": metadata.get('capabilities', []),
                        "tasks": metadata.get('tasks', [])
                    })
                    
                    # Check if agent already exists
                    existing = db.query(Agent).filter(
                        Agent.name == name,
                        Agent.version == version
                    ).first()
                    
                    if existing:
                        logger.info(f"Agent {name} v{version} already exists, updating")
                        existing.system_message = agent_data.get('system_message', '')
                        existing.description = description
                        existing.function_map = agent_data.get('function_map', {})
                        existing.meta_info = meta_info
                        existing.api_config = agent_data.get('api_config', {})
                        existing.updated_at = datetime.now()
                    else:
                        logger.info(f"Creating new agent {name} v{version}")
                        new_agent = Agent(
                            name=name,
                            version=version,
                            system_message=agent_data.get('system_message', ''),
                            description=description,
                            meta_info=meta_info,
                            function_map=agent_data.get('function_map', {}),
                            api_config=agent_data.get('api_config', {}),
                            is_active=True,
                            created_at=datetime.now(),
                            updated_at=datetime.now()
                        )
                        db.add(new_agent)
                    
                    db.flush()  # Flush to check for database errors
                    success_count += 1
                
                except IntegrityError as e:
                    db.rollback()
                    logger.error(f"Database integrity error for agent {agent_data.get('name')}: {str(e)}")
                    error_count += 1
                except Exception as e:
                    db.rollback()
                    logger.error(f"Error processing agent {agent_data.get('name')}: {str(e)}")
                    error_count += 1
            
            # Commit all successful changes
            db.commit()
            logger.info(f"Database insertion complete: {success_count} successful, {error_count} errors")
            return success_count > 0
        
        except Exception as e:
            db.rollback()
            logger.error(f"Database error: {str(e)}")
            return False
        finally:
            db.close()
    
    except ImportError as e:
        logger.error(f"Cannot import database modules: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return False

def verify_insertion():
    """Verify that agents were successfully inserted into the database."""
    try:
        from database.connection import SessionLocal
        from database.models import Agent
        
        db = SessionLocal()
        try:
            count = db.query(Agent).count()
            if count > 0:
                logger.info(f"Insertion verification successful: Found {count} agents in database")
                
                # List all agents for verification
                agents = db.query(Agent).all()
                for agent in agents:
                    logger.info(f"  - Agent: {agent.name} (v{agent.version})")
                    
                return True
            else:
                logger.warning("No agents found in database after insertion")
                return False
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error verifying insertion: {str(e)}")
        return False

def main():
    """Main function for command-line operation."""
    print("=" * 60)
    print("Direct Agent Insertion Tool")
    print("=" * 60)
    
    # Step 1: Load agents from JSON
    print("\nStep 1: Loading agents from JSON...")
    agents = load_agents_from_json()
    if not agents:
        print("ERROR: Unable to load agents from JSON")
        return False
    
    # Step 2: Insert agents into database
    print("\nStep 2: Inserting agents into database...")
    if not insert_agents_into_database(agents):
        print("ERROR: Agent insertion failed")
        return False
    
    # Step 3: Verify insertion success
    print("\nStep 3: Verifying insertion success...")
    if not verify_insertion():
        print("ERROR: Insertion verification failed")
        return False
    
    print("\nAgent insertion completed successfully!")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)