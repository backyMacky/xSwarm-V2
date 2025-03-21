#!/usr/bin/env python3
"""
Agent Database Cleanup Script

This script identifies and removes duplicate agents from the database,
specifically targeting the Finance Agent that appears twice.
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
logger = logging.getLogger("agent-cleanup")

def clean_duplicate_agents():
    """Remove duplicate agents from the database."""
    try:
        from database.connection import SessionLocal
        from database.models import Agent
        from sqlalchemy import func
        
        db = SessionLocal()
        try:
            # Find all agent names that have duplicates
            duplicate_query = (
                db.query(func.lower(Agent.name).label('name_lower'), func.count(func.lower(Agent.name)).label('count'))
                .group_by(func.lower(Agent.name))
                .having(func.count(func.lower(Agent.name)) > 1)
            )
            
            duplicates = duplicate_query.all()
            
            if not duplicates:
                logger.info("No duplicate agents found.")
                return True
                
            logger.info(f"Found {len(duplicates)} agent names with duplicates:")
            for name, count in duplicates:
                logger.info(f"  - {name}: {count} instances")
                
                # Get all instances of this agent name
                instances = db.query(Agent).filter(func.lower(Agent.name) == func.lower(name)).all()
                
                # Keep track of which one to keep
                keep_instance = None
                deleted_count = 0
                
                # Sort by description and version to ensure consistent results
                instances.sort(key=lambda x: (x.description or "", x.version or ""))
                
                # Keep the instance with a non-empty description if possible
                for instance in instances:
                    if not keep_instance and instance.description:
                        keep_instance = instance
                
                # If all have empty descriptions, keep the one with highest ID
                if not keep_instance and instances:
                    keep_instance = max(instances, key=lambda x: x.id)
                
                # Delete all instances except the one to keep
                for instance in instances:
                    if instance != keep_instance:
                        logger.info(f"    Deleting {instance.name} v{instance.version} (ID: {instance.id})")
                        db.delete(instance)
                        deleted_count += 1
                
                logger.info(f"    Keeping {keep_instance.name} v{keep_instance.version} (ID: {keep_instance.id})")
                logger.info(f"    Deleted {deleted_count} duplicate instances")
            
            # Commit changes
            db.commit()
            logger.info("Duplicate cleanup complete")
            return True
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error during duplicate cleanup: {str(e)}")
            return False
        finally:
            db.close()
            
    except ImportError:
        logger.error("Database modules not found. Check your environment setup.")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return False

def fix_missing_descriptions():
    """Update agents with missing descriptions from agents.json file."""
    try:
        # First load agents.json
        agents_file = 'agents/agents.json'
        if not os.path.exists(agents_file):
            logger.error(f"Agents file not found: {agents_file}")
            return False
            
        with open(agents_file, 'r', encoding='utf-8') as f:
            agents_data = json.load(f)
            
        # Create lookup dictionary for faster reference
        agent_lookup = {}
        for agent in agents_data:
            key = f"{agent.get('name')}|{agent.get('version')}"
            agent_lookup[key] = agent
            
        logger.info(f"Loaded {len(agent_lookup)} agents from JSON file")
        
        # Now update the database
        from database.connection import SessionLocal
        from database.models import Agent
        
        db = SessionLocal()
        try:
            # Get all agents
            db_agents = db.query(Agent).all()
            
            update_count = 0
            for agent in db_agents:
                key = f"{agent.name}|{agent.version}"
                
                if key in agent_lookup:
                    json_agent = agent_lookup[key]
                    metadata = json_agent.get('metadata', {})
                    
                    # Update description if needed
                    if not agent.description and metadata.get('description'):
                        agent.description = metadata.get('description')
                        update_count += 1
                        logger.info(f"Updated description for {agent.name} v{agent.version}")
                    
                    # Update metadata if needed
                    if metadata:
                        meta_info = {
                            "tags": metadata.get('tags', []),
                            "capabilities": metadata.get('capabilities', []),
                            "tasks": metadata.get('tasks', [])
                        }
                        # JSON dumps to ensure it's stored as a JSON string
                        agent.meta_info = json.dumps(meta_info)
                        logger.info(f"Updated meta_info for {agent.name} v{agent.version}")
                        update_count += 1
            
            if update_count > 0:
                db.commit()
                logger.info(f"Updated {update_count} agents with missing information")
            else:
                logger.info("No agents needed updates")
                
            return True
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating agent descriptions: {str(e)}")
            return False
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return False

def verify_agents():
    """Verify agents in the database."""
    try:
        from database.connection import SessionLocal
        from database.models import Agent
        
        db = SessionLocal()
        try:
            # Get all agents
            agents = db.query(Agent).all()
            
            logger.info(f"Found {len(agents)} agents in database:")
            for agent in agents:
                # Log description status
                desc_status = "WITH description" if agent.description else "NO description"
                logger.info(f"  - {agent.name} v{agent.version} ({desc_status})")
            
            # Check for duplicates
            duplicate_check = {}
            for agent in agents:
                key = agent.name
                if key in duplicate_check:
                    duplicate_check[key] += 1
                else:
                    duplicate_check[key] = 1
            
            duplicates = {k: v for k, v in duplicate_check.items() if v > 1}
            if duplicates:
                logger.warning(f"There are still {len(duplicates)} agent names with duplicates:")
                for name, count in duplicates.items():
                    logger.warning(f"  - {name}: {count} instances")
                return False
            else:
                logger.info("No duplicate agents found. Database is clean.")
                return True
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error verifying agents: {str(e)}")
        return False

def fix_log_saving():
    """Fix issue with log messages not being saved."""
    try:
        # Check if logs directory exists
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
            logger.info(f"Created logs directory: {logs_dir}")
        
        # Test log file creation
        test_log_path = os.path.join(logs_dir, f"test_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        try:
            with open(test_log_path, 'w', encoding='utf-8') as f:
                f.write(f"Log test at {datetime.now().isoformat()}\n")
            
            # Verify file was created
            if os.path.exists(test_log_path):
                file_size = os.path.getsize(test_log_path)
                logger.info(f"Successfully created test log file ({file_size} bytes)")
                
                # Set permissions to ensure writability
                try:
                    os.chmod(test_log_path, 0o666)  # rw-rw-rw-
                    logger.info("Set permissions on test log file")
                except Exception as perm_error:
                    logger.warning(f"Could not set permissions on log file: {str(perm_error)}")
                
                # Check log directory permissions
                try:
                    os.chmod(logs_dir, 0o777)  # rwxrwxrwx
                    logger.info("Set permissions on logs directory")
                except Exception as dir_perm_error:
                    logger.warning(f"Could not set permissions on logs directory: {str(dir_perm_error)}")
                
                return True
            else:
                logger.error(f"Test log file was not created: {test_log_path}")
                return False
        except Exception as file_error:
            logger.error(f"Error creating test log file: {str(file_error)}")
            
            # Check directory permissions and ownership
            try:
                import pwd, grp
                stat_info = os.stat(logs_dir)
                uid = stat_info.st_uid
                gid = stat_info.st_gid
                
                user = pwd.getpwuid(uid).pw_name
                group = grp.getgrgid(gid).gr_name
                
                logger.info(f"Logs directory owner: {user}:{group}")
                logger.info(f"Logs directory permissions: {oct(stat_info.st_mode)[-3:]}")
                
                # Get current process user
                current_user = pwd.getpwuid(os.getuid()).pw_name
                logger.info(f"Current process running as: {current_user}")
                
                return False
            except Exception as stat_error:
                logger.error(f"Could not check directory permissions: {str(stat_error)}")
                return False
    except Exception as e:
        logger.error(f"Error fixing log saving: {str(e)}")
        return False

def main():
    """Main function for command-line operation."""
    print("=" * 60)
    print("Agent Database Cleanup Tool")
    print("=" * 60)
    
    success = True
    
    # Step 1: Clean up duplicate agents
    print("\nStep 1: Cleaning up duplicate agents...")
    if not clean_duplicate_agents():
        print("ERROR: Failed to clean up duplicate agents")
        success = False
    
    # Step 2: Fix missing descriptions
    print("\nStep 2: Fixing missing descriptions...")
    if not fix_missing_descriptions():
        print("ERROR: Failed to fix missing descriptions")
        success = False
    
    # Step 3: Verify cleanup was successful
    print("\nStep 3: Verifying agent cleanup...")
    if not verify_agents():
        print("ERROR: Verification failed - duplicates still exist")
        success = False
    
    # Step 4: Fix log saving issues
    print("\nStep 4: Fixing log saving issues...")
    if not fix_log_saving():
        print("ERROR: Failed to fix log saving issues")
        success = False
    
    if success:
        print("\nAgent cleanup completed successfully!")
    else:
        print("\nAgent cleanup completed with some errors.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)