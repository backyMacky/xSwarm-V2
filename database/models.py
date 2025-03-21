"""
SQLAlchemy Models for xSwarm Application

This module defines all database models for the xSwarm application with
structured PostgreSQL relations instead of JSON fields.
"""

import enum
from datetime import datetime
import json
from typing import Dict, List, Optional, Any

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey, 
    Integer, String, Text, Table, MetaData, create_engine, JSON
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

from database.connection import Base

# Mixins for common fields
class TimestampMixin:
    """Mixin that adds created_at and updated_at columns to a table."""
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

class SoftDeleteMixin:
    """Mixin that adds a deleted flag for soft deletion."""
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)

# Define models
class User(Base, TimestampMixin, SoftDeleteMixin):
    """User model for authentication and personalization."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(255), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    analyses = relationship("Analysis", back_populates="user")
    api_logs = relationship("ApiLog", back_populates="user")
    
    def __repr__(self):
        return f"<User {self.username}>"

class FocusArea(Base, TimestampMixin):
    """Focus areas for analyses."""
    __tablename__ = "focus_areas"
    
    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="focus_areas")
    
    def __repr__(self):
        return f"<FocusArea {self.name}>"

class AnalysisResult(Base, TimestampMixin):
    """Structured storage for analysis results instead of JSON."""
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False)
    key = Column(String(255), nullable=False)
    value = Column(Text, nullable=True)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="results")
    
    def __repr__(self):
        return f"<AnalysisResult {self.key}>"

class Analysis(Base, TimestampMixin):
    """Stores analysis runs and their results."""
    __tablename__ = "analyses"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(255), nullable=False)
    project_brief = Column(Text, nullable=False)
    mode = Column(String(50), default="project", nullable=False)
    model = Column(String(50), nullable=True)
    temperature = Column(Float, default=0.7, nullable=False)
    max_rounds = Column(Integer, default=7, nullable=False)
    result_html = Column(Text, nullable=True)
    execution_time = Column(Float, nullable=True)
    status = Column(String(20), default="pending", nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    focus_areas = relationship("FocusArea", back_populates="analysis", cascade="all, delete-orphan")
    results = relationship("AnalysisResult", back_populates="analysis", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Analysis {self.id} - {self.title}>"

class ApiLog(Base, TimestampMixin):
    """Log of API calls for monitoring and rate limiting."""
    __tablename__ = "api_logs"
    
    id = Column(Integer, primary_key=True)
    api_name = Column(String(100), nullable=False)
    endpoint = Column(String(255), nullable=False)
    response_status = Column(Integer, nullable=True)
    execution_time = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="api_logs")
    parameters = relationship("ApiLogParameter", back_populates="api_log", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ApiLog {self.id} - {self.api_name}>"

class ApiLogParameter(Base, TimestampMixin):
    """Structured storage for API log parameters instead of JSON."""
    __tablename__ = "api_log_parameters"
    
    id = Column(Integer, primary_key=True)
    api_log_id = Column(Integer, ForeignKey("api_logs.id"), nullable=False)
    param_key = Column(String(255), nullable=False)
    param_value = Column(Text, nullable=True)
    
    # Relationships
    api_log = relationship("ApiLog", back_populates="parameters")
    
    def __repr__(self):
        return f"<ApiLogParameter {self.param_key}>"

class CacheEntryItem(Base, TimestampMixin):
    """Individual items in a cache entry."""
    __tablename__ = "cache_entry_items"
    
    id = Column(Integer, primary_key=True)
    cache_entry_id = Column(Integer, ForeignKey("cache_entries.id"), nullable=False)
    item_key = Column(String(255), nullable=False)
    item_value = Column(Text, nullable=True)
    
    # Relationships
    cache_entry = relationship("CacheEntry", back_populates="items")
    
    def __repr__(self):
        return f"<CacheEntryItem {self.item_key}>"

class CacheEntry(Base, TimestampMixin):
    """Cache storage for web scraping and expensive operations."""
    __tablename__ = "cache_entries"
    
    id = Column(Integer, primary_key=True)
    cache_key = Column(String(255), unique=True, nullable=False, index=True)
    cache_type = Column(String(50), nullable=False)
    expires_at = Column(DateTime, nullable=True)
    
    # Relationships
    items = relationship("CacheEntryItem", back_populates="cache_entry", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<CacheEntry {self.cache_key}>"

class SystemSettingMeta(Base, TimestampMixin):
    """Metadata for system settings."""
    __tablename__ = "system_setting_meta"
    
    id = Column(Integer, primary_key=True)
    system_setting_id = Column(Integer, ForeignKey("system_settings.id"), nullable=False)
    meta_key = Column(String(255), nullable=False)
    meta_value = Column(Text, nullable=True)
    
    # Update this line to match the property name in SystemSetting
    system_setting = relationship("SystemSetting", back_populates="meta_items")
    
    def __repr__(self):
        return f"<SystemSettingMeta {self.meta_key}>"


class SystemSetting(Base, TimestampMixin):
    """System-wide settings with version tracking."""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True)
    setting_key = Column(String(255), unique=True, nullable=False, index=True)
    setting_value = Column(Text, nullable=True)
    value_type = Column(String(20), default="string", nullable=False)
    description = Column(Text, nullable=True)
    is_sensitive = Column(Boolean, default=False, nullable=False)
    is_editable = Column(Boolean, default=True, nullable=False)
    setting_group = Column(String(50), default="general", nullable=False)
    
    # This line is already correct, but ensure it's exactly as shown
    meta_items = relationship("SystemSettingMeta", back_populates="system_setting", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<SystemSetting {self.setting_key}>"
    
class AgentTag(Base, TimestampMixin):
    """Tags for categorizing agents."""
    __tablename__ = "agent_tags"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Change this to match the name in AgentTagAssociation
    agent_tag_associations = relationship("AgentTagAssociation", back_populates="tag")
    
    def __repr__(self):
        return f"<AgentTag {self.name}>"
    
class AgentTagAssociation(Base):
    """Association table for many-to-many relationship between agents and tags."""
    __tablename__ = "agent_tag_associations"
    
    agent_id = Column(Integer, ForeignKey("agents.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("agent_tags.id"), primary_key=True)
    
    # Updated to match the relationship name in the Agent class
    agent = relationship("Agent", back_populates="tag_associations")
    tag = relationship("AgentTag", back_populates="agent_tag_associations")

class AgentCapability(Base, TimestampMixin):
    """Capabilities of agents."""
    __tablename__ = "agent_capabilities"
    
    id = Column(Integer, primary_key=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Make sure this matches with a property in Agent
    agent = relationship("Agent", back_populates="capabilities")
    
    def __repr__(self):
        return f"<AgentCapability {self.name}>"
    
class AgentTask(Base, TimestampMixin):
    """Tasks that agents can perform."""
    __tablename__ = "agent_tasks"
    
    id = Column(Integer, primary_key=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Make sure this matches with a property in Agent
    agent = relationship("Agent", back_populates="tasks")
    
    def __repr__(self):
        return f"<AgentTask {self.name}>"
    
class AgentFunction(Base, TimestampMixin):
    """Functions that agents can use."""
    __tablename__ = "agent_functions"
    
    id = Column(Integer, primary_key=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    function_name = Column(String(100), nullable=False)
    function_definition = Column(Text, nullable=True)
    
    # Make sure this matches with a property in Agent
    agent = relationship("Agent", back_populates="functions")
    
    def __repr__(self):
        return f"<AgentFunction {self.function_name}>"
    
class AgentApiConfig(Base, TimestampMixin):
    """API configurations for agents."""
    __tablename__ = "agent_api_configs"
    
    id = Column(Integer, primary_key=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    api_key = Column(String(255), nullable=False)
    api_value = Column(Text, nullable=True)
    
    # Update to match the property name in Agent (api_configs)
    agent = relationship("Agent", back_populates="api_configs")
    
    def __repr__(self):
        return f"<AgentApiConfig {self.api_key}>"
    
class AgentCategory(Base, TimestampMixin):
    """Categories for agents based on their purpose and capabilities."""
    __tablename__ = "agent_categories"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Relationship to Agent
    agents = relationship("Agent", back_populates="category")
    
    def __repr__(self):
        return f"<AgentCategory {self.name}>"

class Agent(Base, TimestampMixin):
    """Agent definitions with versioning."""
    __tablename__ = "agents"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    version = Column(String(20), nullable=False)
    system_message = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Category relationship
    category_id = Column(Integer, ForeignKey("agent_categories.id"), nullable=True)
    
    # Performance metrics
    total_usage_count = Column(Integer, default=0)
    average_performance_score = Column(Float, default=0.0)
    
    # JSON columns for storing structured data
    function_map = Column(JSON, default=dict, nullable=True)
    meta_info = Column(JSON, default=dict, nullable=True)  # This stores tags, capabilities, and tasks
    api_config = Column(JSON, default=dict, nullable=True)
    
    # Relationships
    category = relationship("AgentCategory", back_populates="agents")
    tag_associations = relationship("AgentTagAssociation", back_populates="agent", cascade="all, delete-orphan")
    capabilities = relationship("AgentCapability", back_populates="agent", cascade="all, delete-orphan")
    tasks = relationship("AgentTask", back_populates="agent", cascade="all, delete-orphan")
    functions = relationship("AgentFunction", back_populates="agent", cascade="all, delete-orphan")
    api_configs = relationship("AgentApiConfig", back_populates="agent", cascade="all, delete-orphan")
    usage_logs = relationship("AgentUsageLog", back_populates="agent", cascade="all, delete-orphan")
    
    __table_args__ = {'sqlite_autoincrement': True}
    
    def __repr__(self):
        return f"<Agent {self.name} v{self.version}>"
    
    def to_dict(self):
        """Convert agent to dictionary for serialization."""
        # Add the tags extraction from meta_info
        meta_info_dict = json.loads(self.meta_info) if isinstance(self.meta_info, str) else (self.meta_info or {})
        
        return {
            'id': self.id,
            'name': self.name,
            'version': self.version,
            'system_message': self.system_message,
            'description': self.description,
            'is_active': self.is_active,
            'function_map': self.function_map,
            'metadata': {
                'description': self.description,
                'tags': meta_info_dict.get('tags', []),
                'capabilities': meta_info_dict.get('capabilities', []),
                'tasks': meta_info_dict.get('tasks', [])
            },
            'api_config': self.api_config,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
class AgentUsageLog(Base, TimestampMixin):
    """Detailed logging for agent usage."""
    __tablename__ = "agent_usage_logs"

    id = Column(Integer, primary_key=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    project_brief = Column(Text, nullable=True)
    mode = Column(String(50), nullable=True)  # e.g., 'project', 'negotiation'
    
    # Performance metrics
    execution_time = Column(Float, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    performance_score = Column(Float, nullable=True)
    
    # Error tracking
    error_occurred = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Relationship
    agent = relationship("Agent", back_populates="usage_logs")
    
    def __repr__(self):
        return f"<AgentUsageLog {self.id}>"
    

class DomainCategory(Base, TimestampMixin):
    """Categorization for domains during web scraping."""
    __tablename__ = "domain_categories"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Relationships - specify the back_populates without foreign key
    domains = relationship("Domain", back_populates="category")
    
    def __repr__(self):
        return f"<DomainCategory {self.name}>"
    
class DomainMeta(Base, TimestampMixin):
    """Metadata for domains."""
    __tablename__ = "domain_metadata"
    
    id = Column(Integer, primary_key=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    meta_key = Column(String(255), nullable=False)
    meta_value = Column(Text, nullable=True)
    
    # Change this line to match the property name in Domain
    domain = relationship("Domain", back_populates="meta_items")  # Changed from "metadata_items" to "meta_items"
    
    def __repr__(self):
        return f"<DomainMetadata {self.meta_key}>"
    
class Domain(Base, TimestampMixin):
    """Domain information for web scraping with simplified metadata."""
    __tablename__ = "domains"
    
    id = Column(Integer, primary_key=True)
    domain_name = Column(String(255), unique=True, nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("domain_categories.id"), nullable=True)
    is_trusted = Column(Boolean, default=False, nullable=False)
    is_blocked = Column(Boolean, default=False, nullable=False)
    
    # Access tracking
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=True)
    last_accessed = Column(DateTime, nullable=True)
    access_count = Column(Integer, default=0, nullable=False)
    success_count = Column(Integer, default=0, nullable=True)
    error_count = Column(Integer, default=0, nullable=True)
    
    # Performance metrics
    rate_limit = Column(Float, default=0.5, nullable=False)
    content_quality = Column(Float, default=0.0, nullable=True)
    avg_response_time = Column(Float, default=0.0, nullable=True)
    
    # Metadata as JSON
    domain_meta = Column(JSON, default=dict, nullable=True)

    # Relationships
    category = relationship("DomainCategory", back_populates="domains")
    scrape_logs = relationship("DomainScrapeLog", back_populates="domain", cascade="all, delete-orphan")
    
    # Ensure this property is named to match the back_populates in DomainMeta
    meta_items = relationship("DomainMeta", back_populates="domain", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Domain {self.domain_name}>"
    
class DomainScrapeLog(Base, TimestampMixin):
    """Detailed logging for domain scraping attempts."""
    __tablename__ = "domain_scrape_logs"

    id = Column(Integer, primary_key=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    
    # Scrape attempt details
    url = Column(String(512), nullable=True)
    status_code = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)
    content_length = Column(Integer, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    # Relationship
    domain = relationship("Domain", back_populates="scrape_logs")
    
    def __repr__(self):
        return f"<DomainScrapeLog {self.id}>"