"""
Database models for xSwarm application.
Updated Config class to use the SystemSettings table for configuration management.
This allows for centralized configuration with versioning, history tracking, and metadata.
"""
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.db_config import Base

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Union
import os
import json
import logging
import hashlib
from datetime import datetime, timedelta
import threading

logger = logging.getLogger(__name__)

# Define __all__ to control what gets imported
__all__ = ['Analysis', 'AnalysisAgent', 'DomainCache', 'UserSettings', 'SystemSettings', 'Agent', 'Domain']


class Analysis(Base):
    """Analysis data model for storing user analysis requests and results."""
    __tablename__ = 'analyses'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    project_brief = Column(Text, nullable=False)
    mode = Column(String(50), default='project')
    temperature = Column(Float, default=0.7)
    max_round = Column(Integer, default=7)
    result = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    client_ip = Column(String(50))
    execution_time = Column(Float)
    status = Column(String(20), default='pending')  # pending, completed, failed
    
    # Relationships
    agents = relationship("AnalysisAgent", back_populates="analysis", cascade="all, delete-orphan")
    
class AnalysisAgent(Base):
    """Link table between analysis and agents used."""
    __tablename__ = 'analysis_agents'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey('analyses.id'))
    agent_name = Column(String(100))
    agent_version = Column(String(20))
    
    # Relationships
    analysis = relationship("Analysis", back_populates="agents")

class DomainCache(Base):
    """Domain cache data for webscraper."""
    __tablename__ = 'domain_cache'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    url = Column(String(2048), unique=True, index=True)
    domain = Column(String(255), index=True)
    content = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    trust_status = Column(String(50))
    keywords = Column(JSON)

class UserSettings(Base):
    """User-specific settings."""
    __tablename__ = 'user_settings'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    client_ip = Column(String(50), unique=True, index=True)
    settings = Column(JSON)
    timestamp = Column(DateTime, server_default=func.now(), onupdate=func.now())
 

class SystemSettings(Base):
    """
    System-wide configuration settings with versioning and metadata support.
    
    This model stores application configuration with history tracking, allowing
    for multiple versions of the same setting to be stored with only one active.
    """
    __tablename__ = 'system_settings'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    key = Column(String(255), nullable=False, index=True)
    value = Column(JSON, nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    settings_metadata = Column(JSON, nullable=True)  # Using settings_metadata to avoid conflicts
    
    @classmethod
    def get_value(cls, session, key, default=None):
        """
        Get the active value for a setting.
        
        Args:
            session: Database session
            key: Setting key
            default: Default value if not found
            
        Returns:
            The setting value or default if not found
        """
        try:
            setting = session.query(cls).filter(
                cls.key == key,
                cls.is_active == True
            ).first()
            
            return setting.value if setting else default
            
        except Exception as e:
            logger.error(f"Error getting setting {key}: {str(e)}")
            return default
    
    @classmethod
    def set_value(cls, session, key, value, description=None, category=None, settings_metadata=None):
        """
        Set a value for a setting with versioning support.
        
        Args:
            session: Database session
            key: Setting key
            value: Value to set
            description: Optional setting description
            category: Optional setting category
            settings_metadata: Optional metadata dictionary
            
        Returns:
            The created or updated setting
        """
        try:
            # Check if setting already exists
            existing = session.query(cls).filter(
                cls.key == key,
                cls.is_active == True
            ).first()
            
            if existing:
                # Deactivate the old version
                existing.is_active = False
                
                # Create a new version
                new_version = existing.version + 1
                new_setting = cls(
                    key=key,
                    value=value,
                    description=description or existing.description,
                    category=category or existing.category,
                    is_active=True,
                    version=new_version,
                    settings_metadata=settings_metadata
                )
                
                session.add(new_setting)
                session.commit()
                return new_setting
            else:
                # Create first version
                setting = cls(
                    key=key,
                    value=value,
                    description=description,
                    category=category,
                    is_active=True,
                    version=1,
                    settings_metadata=settings_metadata
                )
                
                session.add(setting)
                session.commit()
                return setting
                
        except Exception as e:
            session.rollback()
            logger.error(f"Error setting value for {key}: {str(e)}")
            raise
    
    @classmethod
    def get_history(cls, session, key):
        """
        Get the history of a setting.
        
        Args:
            session: Database session
            key: Setting key
            
        Returns:
            List of settings, ordered by version descending
        """
        try:
            return session.query(cls).filter(
                cls.key == key
            ).order_by(cls.version.desc()).all()
            
        except Exception as e:
            logger.error(f"Error getting history for {key}: {str(e)}")
            return []
    
    @classmethod
    def get_categories(cls, session):
        """
        Get all unique setting categories.
        
        Args:
            session: Database session
            
        Returns:
            List of unique categories
        """
        try:
            result = session.query(cls.category).distinct().all()
            return [r[0] for r in result if r[0]]
            
        except Exception as e:
            logger.error(f"Error getting categories: {str(e)}")
            return []
    
    def __repr__(self):
        return f"<SystemSettings(key='{self.key}', version={self.version}, active={self.is_active})>"
    

class Agent(Base):
    """Model for storing agent definitions."""
    __tablename__ = 'agents'
    
    # Add extend_existing to __table_args__ and keep the UniqueConstraint
    __table_args__ = (
        UniqueConstraint('name', 'version', name='uq_agent_name_version'),
        {'extend_existing': True}
    )
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    version = Column(String(20), nullable=False)
    # Removed metadata column completely
    agent_metadata = Column(JSON, nullable=True)  # Only use this column name
    system_message = Column(Text, nullable=False)
    function_map = Column(JSON, nullable=True)
    api_config = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    @classmethod
    def get_all(cls, session):
        """Get all agents from the database."""
        return session.query(cls).all()
    
    @classmethod
    def get_by_name(cls, session, name, version=None):
        """Get agent by name and optionally version."""
        query = session.query(cls).filter(cls.name == name)
        if version:
            query = query.filter(cls.version == version)
        return query.order_by(cls.version.desc()).first()
    
    @classmethod
    def create_or_update(cls, session, agent_data):
        """Create or update an agent definition."""
        name = agent_data.get('name')
        version = str(agent_data.get('version', '1.0'))
        
        # Check if agent already exists
        agent = session.query(cls).filter(
            cls.name == name,
            cls.version == version
        ).first()
        
        if agent:
            # Update existing agent
            agent.agent_metadata = agent_data.get('metadata')  # Always use agent_metadata
            agent.system_message = agent_data.get('system_message')
            agent.function_map = agent_data.get('function_map')
            agent.api_config = agent_data.get('api_config')
            agent.updated_at = func.now()
        else:
            # Create new agent
            agent = cls(
                name=name,
                version=version,
                agent_metadata=agent_data.get('metadata'),  # Always use agent_metadata
                system_message=agent_data.get('system_message'),
                function_map=agent_data.get('function_map'),
                api_config=agent_data.get('api_config')
            )
            session.add(agent)
        
        session.commit()
        return agent


# Domain migration from JSON to DB
class Domain(Base):
    """Model for storing domain information."""
    __tablename__ = 'domains'
    
    # Add extend_existing to prevent "Table already exists" errors
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    domain = Column(String(255), unique=True, nullable=False)
    type = Column(String(50), nullable=False)  # 'trusted' or 'blocked'
    description = Column(Text, nullable=True)
    added_at = Column(DateTime, server_default=func.now())
    last_accessed = Column(DateTime, nullable=True)
    access_count = Column(Integer, default=0)
    
    @classmethod
    def get_all(cls, session):
        """Get all domains from the database."""
        return session.query(cls).all()
    
    @classmethod
    def get_by_type(cls, session, domain_type):
        """Get domains by type (trusted or blocked)."""
        return session.query(cls).filter(cls.type == domain_type).all()
    
    @classmethod
    def add_domain(cls, session, domain, domain_type, description=None):
        """Add a new domain or update an existing one."""
        existing = session.query(cls).filter(cls.domain == domain).first()
        
        if existing:
            existing.type = domain_type
            if description:
                existing.description = description
        else:
            new_domain = cls(
                domain=domain,
                type=domain_type,
                description=description
            )
            session.add(new_domain)
        
        session.commit()
    
    @classmethod
    def remove_domain(cls, session, domain):
        """Remove a domain from the database."""
        domain_obj = session.query(cls).filter(cls.domain == domain).first()
        if domain_obj:
            session.delete(domain_obj)
            session.commit()
            return True
        return False
    
    @classmethod
    def update_access(cls, session, domain):
        """Update last_accessed timestamp and increment access_count."""
        domain_obj = session.query(cls).filter(cls.domain == domain).first()
        if domain_obj:
            domain_obj.last_accessed = func.now()
            domain_obj.access_count += 1
            session.commit()
            return True
        return False