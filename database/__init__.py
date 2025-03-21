"""
Database package for xSwarm application.

This package provides database connectivity, models, and migration capabilities.
It also includes a settings management system for versioned configuration.
"""

# Import base database components first
from database.connection import engine, Base, get_db, SessionLocal

# Import models after base components
from database.models import User, Analysis, ApiLog, CacheEntry, SystemSetting, Agent, Domain

# Import managers last to avoid circular imports
from database.settings_manager import SettingsManager

# Optional managers - only import if needed
from database.agent_manager import AgentManager


__all__ = [
    'engine', 'Base', 'get_db', 'SessionLocal',
    'User', 'Analysis', 'ApiLog', 'CacheEntry', 'SystemSetting', 'Agent', 'Domain',
    'SettingsManager'
]