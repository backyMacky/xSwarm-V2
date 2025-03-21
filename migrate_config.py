#!/usr/bin/env python3
"""
Database Configuration Migration Tool

This script migrates configuration from the Config class to the database
SystemSetting table, allowing for versioned configuration management.

Usage:
  python migrate_config.py [--force] [--verbose]

Options:
  --force     Force migration even if configurations already exist
  --verbose   Show detailed output during migration
  --help      Show this help message
"""

import argparse
import logging
import os
import sys
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("config-migration")

def run_migration(force=False, verbose=False):
    """Run the configuration migration process."""
    if verbose:
        logger.setLevel(logging.DEBUG)
    
    start_time = datetime.now()
    
    # Import after arg parsing to avoid unnecessary database connections
    try:
        from database.connection import SessionLocal
        from database.models import SystemSetting
        from database.config_migration import migrate_config_to_db
    except ImportError as e:
        logger.error(f"Error importing required modules: {e}")
        logger.error("Make sure your environment is properly set up")
        return False
    
    # Check if any settings already exist
    if not force:
        db = SessionLocal()
        try:
            existing_count = db.query(SystemSetting).count()
            if existing_count > 0:
                logger.warning(f"Found {existing_count} existing settings in the database")
                logger.warning("Use --force to override existing settings")
                logger.info("Migration aborted")
                return False
        except Exception as e:
            logger.error(f"Error checking existing settings: {e}")
            return False
        finally:
            db.close()
    
    # Run the actual migration
    logger.info("Starting configuration migration...")
    try:
        migrate_config_to_db()
        
        # Calculate duration
        duration = datetime.now() - start_time
        logger.info(f"Migration completed in {duration.total_seconds():.2f} seconds")
        return True
    except Exception as e:
        logger.error(f"Error during migration: {e}")
        return False

def main():
    """Main function for command-line operation."""
    parser = argparse.ArgumentParser(
        description="Migrate configurations from Config class to database")
    parser.add_argument("--force", action="store_true", 
                        help="Force migration even if settings already exist")
    parser.add_argument("--verbose", action="store_true", 
                        help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Display banner
    print("=" * 60)
    print("xSwarm Configuration Migration Tool")
    print("=" * 60)
    
    # Run migration
    success = run_migration(force=args.force, verbose=args.verbose)
    
    # Return appropriate exit code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()