"""
Database models for xSwarm application.
"""
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.db_config import Base

class Analysis(Base):
    """Analysis data model for storing user analysis requests and results."""
    __tablename__ = 'analyses'
    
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
    
    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey('analyses.id'))
    agent_name = Column(String(100))
    agent_version = Column(String(20))
    
    # Relationships
    analysis = relationship("Analysis", back_populates="agents")

class DomainCache(Base):
    """Domain cache data for webscraper."""
    __tablename__ = 'domain_cache'
    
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
    
    id = Column(Integer, primary_key=True)
    client_ip = Column(String(50), unique=True, index=True)
    settings = Column(JSON)
    timestamp = Column(DateTime, server_default=func.now(), onupdate=func.now())