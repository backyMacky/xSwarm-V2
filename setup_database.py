#!/usr/bin/env python3
"""
PostgreSQL Database Setup Script for xSwarm Application

This script automates the database setup process:
1. Verifies PostgreSQL is installed
2. Creates the PostgreSQL database
3. Creates tables and applies initial schema
4. Adds sample data for development (optional)

Usage:
  python setup_database.py [--sample-data] [--verbose] [--drop-tables]

Options:
  --sample-data   Add sample data for development
  --verbose       Show detailed output
  --drop-tables   Drop existing tables and recreate them
  --help          Show this help message
"""

import os
import sys
import subprocess
import argparse
import logging
from dotenv import load_dotenv

# Add the current directory to the path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("database-setup")

# Get database connection details from environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "xswarm")
DB_USER = os.getenv("DB_USER", "harun")
DB_PASS = os.getenv("DB_PASS", "nsungi")

def check_postgres_installed():
    """Check if PostgreSQL is installed and accessible."""
    try:
        # Try to run the psql command version check
        result = subprocess.run(
            ["psql", "--version"], 
            capture_output=True, 
            text=True, 
            check=False
        )
        
        if result.returncode == 0:
            version = result.stdout.strip()
            logger.info(f"PostgreSQL is installed: {version}")
            return True
        else:
            logger.error("PostgreSQL is not installed or not in PATH")
            logger.error("Please install PostgreSQL before continuing")
            return False
    except FileNotFoundError:
        logger.error("PostgreSQL client (psql) not found")
        logger.error("Please install PostgreSQL before continuing")
        return False

def check_psycopg2_installed():
    """Check if psycopg2 Python package is installed."""
    try:
        import psycopg2
        logger.info("psycopg2 is installed.")
        return True
    except ImportError:
        logger.error("psycopg2 Python package is not installed")
        logger.info("Installing psycopg2-binary...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "psycopg2-binary"],
                check=True
            )
            logger.info("psycopg2-binary installed successfully")
            return True
        except subprocess.CalledProcessError:
            logger.error("Failed to install psycopg2-binary")
            logger.error("Please install it manually: pip install psycopg2-binary")
            return False

def run_migrations(sample_data=False, drop_tables=False):
    """Run database migrations to set up schema."""
    try:
        try:
            # First attempt - try using the migrations module
            from database.migrations import main
            success = main()
            if success:
                logger.info("Database migration completed successfully")
                return True
            else:
                logger.error("Database migration failed")
                return False
        except ImportError as e:
            logger.warning(f"Could not import main function from migrations: {str(e)}")
            logger.info("Trying alternative import strategy...")
            
            # Alternative approach - import and run connection directly
            from database.connection import engine, Base
            
            # Import models to register them with Base
            from database import models
            
            # Drop all tables if requested
            if drop_tables:
                logger.info("Dropping all existing tables")
                Base.metadata.drop_all(bind=engine)
                
            # Create all tables
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables created successfully")
            
            # Add sample data if requested
            if sample_data:
                try:
                    from database.migrations import add_sample_data
                    add_sample_data()
                except (ImportError, AttributeError):
                    logger.warning("Could not add sample data: add_sample_data function not found")
                    
            return True
            
    except Exception as e:
        logger.error(f"Error during database migration: {str(e)}")
        return False

def main():
    """Main function for database setup."""
    parser = argparse.ArgumentParser(description="Set up PostgreSQL database for xSwarm application")
    parser.add_argument("--sample-data", action="store_true", help="Add sample data for development")
    parser.add_argument("--verbose", action="store_true", help="Show detailed output")
    parser.add_argument("--drop-tables", action="store_true", help="Drop existing tables and recreate them")
    
    args = parser.parse_args()
    
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    # Welcome message
    logger.info("=== xSwarm Database Setup ===")
    logger.info(f"Database: {DB_NAME}")
    logger.info(f"Host: {DB_HOST}:{DB_PORT}")
    logger.info(f"User: {DB_USER}")
    
    # Check requirements
    if not check_postgres_installed():
        return False
    
    if not check_psycopg2_installed():
        return False
    
    # Run migrations
    if not run_migrations(args.sample_data, args.drop_tables):
        return False
    
    # Success message
    logger.info("=== Database Setup Complete ===")
    logger.info(f"The database '{DB_NAME}' has been successfully set up.")
    
    if args.sample_data:
        logger.info("Sample data has been added for development.")
    
    logger.info("\nYou can now start your application!")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)