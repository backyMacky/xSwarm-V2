"""
Settings Manager Module

This module provides an interface for accessing and managing application settings
stored in the database. It handles type conversion, caching, and default values.
"""

import enum
import json
import logging
from datetime import datetime, timedelta
import os
from typing import Any, Dict, Optional, Tuple, Union, List, Set

# Configure logging
logger = logging.getLogger(__name__)

# Instead of direct import, lazily import Config when needed
def get_config():
    """Get Config instance lazily to avoid circular imports"""
    try:
        from core import Config
        if hasattr(Config, 'instance') and Config.instance is not None:
            return Config.instance
        return Config
    except ImportError:
        logger.error("Failed to import Config from core module")
        return None

class SettingsManager:
    """
    Manages application settings stored in the database.
    Provides a centralized interface for all settings operations.
    """
    
    # Cache settings to reduce database queries
    _settings_cache = {}
    _cache_timestamp = None
    _cache_ttl = timedelta(minutes=5)  # Cache time to live
    
    @classmethod
    def _refresh_cache_if_needed(cls) -> None:
        """
        Refresh the settings cache if it's expired or not initialized.
        """
        now = datetime.now()
        if cls._cache_timestamp is None or now - cls._cache_timestamp > cls._cache_ttl:
            cls._refresh_cache()
    
    @classmethod
    def _refresh_cache(cls) -> None:
        """
        Refresh the settings cache from the database.
        """
        try:
            from database.connection import SessionLocal
            from database.models import SystemSetting
            
            db = SessionLocal()
            try:
                settings = db.query(SystemSetting).all()
                
                # Clear cache and repopulate
                cls._settings_cache.clear()
                for setting in settings:
                    cls._settings_cache[setting.setting_key] = {
                        'value': setting.setting_value,
                        'type': setting.value_type,
                        'sensitive': setting.is_sensitive,
                        'editable': setting.is_editable,
                        'group': setting.setting_group
                    }
                
                cls._cache_timestamp = datetime.now()
                logger.debug(f"Settings cache refreshed with {len(settings)} settings")
                
            except Exception as e:
                logger.error(f"Error refreshing settings cache: {str(e)}")
            finally:
                db.close()
        except ImportError as e:
            logger.warning(f"Database not available for settings cache refresh: {str(e)}")
    
    @classmethod
    def _convert_value(cls, value: str, value_type: str) -> Any:
        """
        Convert a string value to the appropriate Python type.
        
        Args:
            value: The string value to convert
            value_type: The target type ('string', 'int', 'float', 'bool', 'json', etc.)
            
        Returns:
            The converted value
        """
        if value is None:
            return None
            
        try:
            if value_type == 'string':
                return value
            elif value_type == 'int':
                return int(value)
            elif value_type == 'float':
                return float(value)
            elif value_type == 'bool' or value_type == 'boolean':
                return value.lower() in ('true', 'yes', '1', 't', 'y')
            elif value_type == 'json':
                return json.loads(value)
            elif value_type == 'list':
                # Handle list serialized as JSON
                return json.loads(value)
            elif value_type == 'set':
                # Handle set serialized as JSON list
                return set(json.loads(value))
            else:
                logger.warning(f"Unknown value type: {value_type}, returning as string")
                return value
        except Exception as e:
            logger.error(f"Error converting value '{value}' to type {value_type}: {str(e)}")
            return None
    
    @classmethod
    def get(cls, key: str, default: Any = None, type_hint: Optional[str] = None) -> Any:
        """
        Get a setting value from the database.
        
        Args:
            key: The setting key
            default: Default value if setting doesn't exist
            type_hint: Optional type hint for value conversion
            
        Returns:
            The setting value (converted to appropriate type)
        """
        # Refresh cache if needed
        cls._refresh_cache_if_needed()
        
        # Check if setting exists in cache
        if key in cls._settings_cache:
            setting = cls._settings_cache[key]
            value_type = type_hint or setting['type']
            return cls._convert_value(setting['value'], value_type)
        
        # If not in cache, try to get from database
        try:
            from database.connection import SessionLocal
            from database.models import SystemSetting
            
            db = SessionLocal()
            try:
                db_setting = db.query(SystemSetting).filter_by(setting_key=key).first()
                
                if db_setting:
                    # Add to cache
                    cls._settings_cache[key] = {
                        'value': db_setting.setting_value,
                        'type': db_setting.value_type,
                        'sensitive': db_setting.is_sensitive,
                        'editable': db_setting.is_editable,
                        'group': db_setting.setting_group
                    }
                    
                    # Return converted value
                    value_type = type_hint or db_setting.value_type
                    return cls._convert_value(db_setting.setting_value, value_type)
            finally:
                db.close()
        except Exception as e:
            logger.error(f"Error getting setting '{key}' from database: {str(e)}")
        
        # Return default if setting not found
        return default
    
    @classmethod
    def set(cls, key: str, value: Any, user_id: Optional[int] = None) -> bool:
        """
        Set a setting value in the database.
        
        Args:
            key: The setting key
            value: The value to set
            user_id: Optional user ID for audit logging
            
        Returns:
            True if successful, False otherwise
        """
        try:
            from database.connection import SessionLocal
            from database.models import SystemSetting, SystemSettingMeta
            
            # Convert value to string for storage
            if value is None:
                str_value = None
            elif isinstance(value, bool):
                str_value = str(value).lower()
            elif isinstance(value, (list, dict, set)):
                str_value = json.dumps(list(value) if isinstance(value, set) else value)
            else:
                str_value = str(value)
            
            # Determine value type
            if value is None:
                value_type = 'string'
            elif isinstance(value, bool):
                value_type = 'boolean'
            elif isinstance(value, int):
                value_type = 'int'
            elif isinstance(value, float):
                value_type = 'float'
            elif isinstance(value, (list, tuple)):
                value_type = 'json'
            elif isinstance(value, dict):
                value_type = 'json'
            elif isinstance(value, set):
                value_type = 'json'
            else:
                value_type = 'string'
            
            db = SessionLocal()
            try:
                # Check if setting exists
                setting = db.query(SystemSetting).filter_by(setting_key=key).first()
                
                if setting:
                    # Update existing setting
                    if not setting.is_editable:
                        logger.warning(f"Setting '{key}' is not editable")
                        return False
                    
                    setting.setting_value = str_value
                    setting.updated_at = datetime.now()
                    db.commit()
                    logger.info(f"Setting '{key}' updated")
                else:
                    # Create new setting
                    new_setting = SystemSetting(
                        setting_key=key,
                        setting_value=str_value,
                        value_type=value_type,
                        description=f"Dynamically created setting for {key}",
                        is_sensitive=False,
                        is_editable=True,
                        setting_group='dynamic'
                    )
                    db.add(new_setting)
                    db.flush()  # Flush to get the ID
                    
                    # Add metadata entries
                    metadata = SystemSettingMeta(
                        system_setting_id=new_setting.id,
                        meta_key='created_at',
                        meta_value=datetime.now().isoformat()
                    )
                    db.add(metadata)
                    
                    if user_id:
                        user_metadata = SystemSettingMeta(
                            system_setting_id=new_setting.id,
                            meta_key='created_by',
                            meta_value=str(user_id)
                        )
                        db.add(user_metadata)
                    
                    db.commit()
                    logger.info(f"Setting '{key}' created")
                
                # Update cache
                cls._settings_cache[key] = {
                    'value': str_value,
                    'type': value_type,
                    'sensitive': False if not setting else setting.is_sensitive,
                    'editable': True if not setting else setting.is_editable,
                    'group': 'dynamic' if not setting else setting.setting_group
                }
                
                return True
            
            except Exception as e:
                db.rollback()
                logger.error(f"Error setting '{key}' in database: {str(e)}")
                return False
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error in set operation for '{key}': {str(e)}")
            return False
        
    
    @classmethod
    def get_all(cls, group: Optional[str] = None, include_sensitive: bool = False) -> Dict[str, Any]:
        """
        Get all settings, optionally filtered by group.
        
        Args:
            group: Optional group filter
            include_sensitive: Whether to include sensitive settings
            
        Returns:
            Dictionary of settings
        """
        # Refresh cache if needed
        cls._refresh_cache_if_needed()
        
        result = {}
        for key, setting in cls._settings_cache.items():
            # Skip sensitive settings if not requested
            if setting['sensitive'] and not include_sensitive:
                continue
                
            # Apply group filter if specified
            if group and setting['group'] != group:
                continue
                
            # Add to result with converted value
            result[key] = cls._convert_value(setting['value'], setting['type'])
            
        return result
    
    @classmethod
    def delete(cls, key: str) -> bool:
        """
        Delete a setting from the database.
        
        Args:
            key: The setting key
            
        Returns:
            True if successful, False otherwise
        """
        try:
            from database.connection import SessionLocal
            from database.models import SystemSetting
            
            db = SessionLocal()
            try:
                setting = db.query(SystemSetting).filter_by(setting_key=key).first()
                
                if setting:
                    if not setting.is_editable:
                        logger.warning(f"Setting '{key}' is not editable")
                        return False
                        
                    db.delete(setting)
                    db.commit()
                    
                    # Remove from cache
                    if key in cls._settings_cache:
                        del cls._settings_cache[key]
                        
                    logger.info(f"Setting '{key}' deleted")
                    return True
                else:
                    logger.warning(f"Setting '{key}' not found")
                    return False
                    
            except Exception as e:
                db.rollback()
                logger.error(f"Error deleting setting '{key}': {str(e)}")
                return False
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error in delete operation for '{key}': {str(e)}")
            return False
    
    @classmethod
    def get_groups(cls) -> List[str]:
        """
        Get all distinct setting groups.
        
        Returns:
            List of group names
        """
        # Refresh cache if needed
        cls._refresh_cache_if_needed()
        
        # Extract unique groups from cache
        groups = set(setting['group'] for setting in cls._settings_cache.values())
        return sorted(list(groups))
    
    @classmethod
    def clear_cache(cls) -> None:
        """
        Clear the settings cache.
        """
        cls._settings_cache.clear()
        cls._cache_timestamp = None
        logger.debug("Settings cache cleared")


class SettingsSource(enum.Enum):
    """Enum for settings sources"""
    DATABASE = "database"
    FILE = "file"
    ENVIRONMENT = "environment"
    DEFAULT = "default"

class UnifiedSettings:
    """
    Unified settings interface that tracks the source of each setting.
    """
    def __init__(self):
        self._settings = {}
        self._sources = {}
    
    def get(self, key: str, default: Any = None, source_priority: List[SettingsSource] = None):
        """Get setting from prioritized sources with source tracking"""
        if source_priority is None:
            source_priority = [
                SettingsSource.DATABASE,
                SettingsSource.ENVIRONMENT,
                SettingsSource.FILE,
                SettingsSource.DEFAULT
            ]
        
        # Try sources in priority order
        for source in source_priority:
            value = None
            try:
                if source == SettingsSource.DATABASE:
                    value = SettingsManager.get(key)
                elif source == SettingsSource.ENVIRONMENT:
                    env_key = f"XSWARM_{key.upper()}"
                    value = os.getenv(env_key)
                elif source == SettingsSource.FILE:
                    # Try to load from config file - using lazy loading
                    config_class = get_config()
                    if config_class:
                        # Try to get the config instance
                        if hasattr(config_class, 'instance') and config_class.instance is not None:
                            value = getattr(config_class.instance, key, None)
                        # If not an instance, try the class itself
                        else:
                            value = getattr(config_class, key, None)
            except Exception as e:
                logger.debug(f"Error getting setting {key} from {source}: {e}")
                continue
                
            if value is not None:
                self._settings[key] = value
                self._sources[key] = source
                return value
        
        # Fall back to default
        self._settings[key] = default
        self._sources[key] = SettingsSource.DEFAULT
        return default
    
    def get_source(self, key: str) -> SettingsSource:
        """Get the source of a setting"""
        return self._sources.get(key, SettingsSource.DEFAULT)    


# settings validation
def validate_setting(key: str, value: Any) -> Tuple[bool, str]:
    """
    Validate setting value based on its type and constraints.
    
    Args:
        key: Setting key
        value: Setting value
        
    Returns:
        Tuple[bool, str]: (is_valid, error_message)
    """
    # Define validation rules
    validation_rules = {
        "MODEL": lambda v: isinstance(v, str) and v in ["gpt-4o-mini", "gpt-4o", "gpt-4", "gpt-3.5-turbo"],
        "TEMPERATURE": lambda v: isinstance(v, (int, float)) and 0 <= float(v) <= 1,
        "MAX_ROUND": lambda v: isinstance(v, (int, float)) and 1 <= int(v) <= 20,
        "MAX_PRO_RUNS": lambda v: isinstance(v, (int, float)) and 0 <= int(v) <= 100,
    }
    
    # Default validation passes
    if key not in validation_rules:
        return True, ""
    
    # Apply validation
    try:
        if validation_rules[key](value):
            return True, ""
        return False, f"Value '{value}' invalid for setting '{key}'"
    except Exception as e:
        return False, f"Validation error for '{key}': {str(e)}"