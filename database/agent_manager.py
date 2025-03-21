"""
Agent Manager for xSwarm

This module provides a centralized interface for managing AI agents in the database.
It supports querying, creating, updating, and versioning of agents.
"""

import logging
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from database.connection import SessionLocal
from database.models import Agent
from pkg_resources import parse_version

logger = logging.getLogger(__name__)

class AgentManager:
    """
    Manager class for agent-related operations.
    
    Usage:
        # Get all agent definitions
        agents = AgentManager.get_all_agents()
        
        # Get a specific agent by name and version
        agent = AgentManager.get_agent("web_researcher", "1.1")
        
        # Create or update an agent
        AgentManager.save_agent(agent_data)
    """
    
    # Cache for agent definitions
    _agent_cache: Dict[str, Dict[str, Any]] = {}
    
    @classmethod
    def _cache_key(cls, name: str, version: str) -> str:
        """Generate a cache key for an agent."""
        return f"{name}|{version}"
    
    @classmethod
    def _clear_cache(cls, name: Optional[str] = None, version: Optional[str] = None):
        """
        Clear the agent cache, optionally for a specific agent version.
        
        Args:
            name: Optional agent name to clear
            version: Optional version to clear (requires name)
        """
        if name and version:
            key = cls._cache_key(name, version)
            cls._agent_cache.pop(key, None)
        elif name:
            # Clear all versions of this agent
            keys_to_remove = [k for k in cls._agent_cache if k.split('|')[0] == name]
            for key in keys_to_remove:
                cls._agent_cache.pop(key, None)
        else:
            # Clear all cached agents
            cls._agent_cache.clear()
    
    @classmethod
    def get_agent(cls, name: str, version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get an agent by name and version. If version is None, get the latest version.
        
        Args:
            name: Name of the agent to get
            version: Optional specific version to get
            
        Returns:
            Agent data dictionary or None if not found
        """
        db = SessionLocal()
        try:
            # Check cache first if version is specified
            if version:
                cache_key = cls._cache_key(name, version)
                if cache_key in cls._agent_cache:
                    return cls._agent_cache[cache_key]
            
            # Query agent from database
            query = db.query(Agent).filter(Agent.name == name, Agent.is_active == True)
            
            if version:
                # Get specific version
                agent = query.filter(Agent.version == version).first()
            else:
                # Get latest version (assuming versions are semver-like)
                agents = query.all()
                if not agents:
                    return None
                
                # Sort versions and get the latest
                agent = max(agents, key=lambda a: cls._parse_version(a.version))
            
            if not agent:
                return None
                
            # Convert to dictionary
            agent_dict = agent.to_dict()
            
            # Cache the agent
            cache_key = cls._cache_key(agent.name, agent.version)
            cls._agent_cache[cache_key] = agent_dict
            
            return agent_dict
            
        except Exception as e:
            logger.error(f"Error getting agent {name} v{version}: {str(e)}")
            return None
        finally:
            db.close()
    

    @classmethod
    def get_all_agents(cls) -> List[Dict[str, Any]]:
        """
        Get all active agents.
        
        Returns:
            List of agent data dictionaries
        """
        db = SessionLocal()
        try:
            agents = db.query(Agent).filter(Agent.is_active == True).all()
            
            result = []
            for agent in agents:
                agent_dict = agent.to_dict()
                
                # Cache the agent
                cache_key = cls._cache_key(agent.name, agent.version)
                cls._agent_cache[cache_key] = agent_dict
                
                result.append(agent_dict)
                
            return result
            
        except Exception as e:
            logger.error(f"Error getting all agents: {str(e)}")
            return []
        finally:
            db.close()
    

    # Save agent
    @classmethod
    def save_agent(cls, agent_data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Save an agent to the database, creating a new one or updating existing.
        
        Args:
            agent_data: Agent data dictionary containing at least name, version, 
                       and system_message
            
        Returns:
            Tuple of (success, message)
        """
        if not agent_data:
            return False, "No agent data provided"
            
        # Validate required fields
        name = agent_data.get('name')
        version = str(agent_data.get('version', '1.0'))
        system_message = agent_data.get('system_message')
        
        if not name or not system_message:
            return False, "Missing required fields: name and system_message"
            
        db = SessionLocal()
        try:
            # Check if agent already exists
            existing_agent = db.query(Agent).filter(
                Agent.name == name,
                Agent.version == version
            ).first()
            
            if existing_agent:
                # Update existing agent
                existing_agent.system_message = system_message
                existing_agent.function_map = agent_data.get('function_map', {})
                existing_agent.metadata = agent_data.get('metadata', {})
                existing_agent.api_config = agent_data.get('api_config', {})
                existing_agent.updated_at = datetime.utcnow()
                db.add(existing_agent)
                db.commit()
                
                # Clear cache for this agent
                cls._clear_cache(name, version)
                
                return True, f"Updated agent {name} v{version}"
            else:
                # Create new agent
                new_agent = Agent(
                    name=name,
                    version=version,
                    system_message=system_message,
                    function_map=agent_data.get('function_map', {}),
                    metadata=agent_data.get('metadata', {}),
                    api_config=agent_data.get('api_config', {}),
                    is_active=True
                )
                db.add(new_agent)
                db.commit()
                
                return True, f"Created agent {name} v{version}"
                
        except Exception as e:
            db.rollback()
            logger.error(f"Error saving agent {name} v{version}: {str(e)}")
            return False, f"Error saving agent: {str(e)}"
        finally:
            db.close()
    
    #  delete_agent
    @classmethod
    def delete_agent(cls, name: str, version: Optional[str] = None) -> bool:
        """
        Delete an agent by name and version.

        Args:
            name: Name of the agent to delete
            version: Optional specific version to delete

        Returns:
            bool: True if successful, False otherwise
        """
        db = SessionLocal()
        try:
            # Build query
            query = db.query(Agent).filter(Agent.name == name)
            if version:
                query = query.filter(Agent.version == version)

            # Get agents to delete
            agents_to_delete = query.all()
            if not agents_to_delete:
                return False

            # Delete agents
            for agent in agents_to_delete:
                db.delete(agent)

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting agent {name}: {str(e)}")
            return False
        finally:
            db.close()

    
    @classmethod
    def get_agents_by_tag(cls, tag: str) -> List[Dict[str, Any]]:
        """
        Get agents that have a specific tag in their metadata.
        
        Args:
            tag: Tag to search for
            
        Returns:
            List of agent data dictionaries
        """
        db = SessionLocal()
        try:
            # This is more complex with JSONB, we need to use database-specific querying
            agents = db.query(Agent).filter(
                Agent.is_active == True,
                Agent.metadata.has_key('tags')  # This is PostgreSQL specific
            ).all()
            
            # Filter in Python since JSONB array containment can be tricky
            result = []
            for agent in agents:
                tags = agent.metadata.get('tags', [])
                if tag in tags:
                    result.append(agent.to_dict())
                    
            return result
            
        except Exception as e:
            logger.error(f"Error getting agents by tag {tag}: {str(e)}")
            return []
        finally:
            db.close()
    
    @classmethod
    def create_version(cls, name: str, old_version: str, new_version: str) -> Tuple[bool, str]:
        """
        Create a new version of an agent based on an existing version.
        
        Args:
            name: Name of the agent
            old_version: Existing version to base the new version on
            new_version: New version to create
            
        Returns:
            Tuple of (success, message)
        """
        db = SessionLocal()
        try:
            # Get existing agent
            existing_agent = db.query(Agent).filter(
                Agent.name == name,
                Agent.version == old_version,
                Agent.is_active == True
            ).first()
            
            if not existing_agent:
                return False, f"Agent {name} v{old_version} not found"
                
            # Check if new version already exists
            new_exists = db.query(Agent).filter(
                Agent.name == name,
                Agent.version == new_version
            ).first()
            
            if new_exists:
                return False, f"Version {new_version} already exists for agent {name}"
                
            # Create new version
            new_agent = Agent(
                name=name,
                version=new_version,
                system_message=existing_agent.system_message,
                function_map=existing_agent.function_map,
                metadata=existing_agent.metadata,
                api_config=existing_agent.api_config,
                is_active=True
            )
            db.add(new_agent)
            db.commit()
            
            return True, f"Created new version {new_version} for agent {name}"
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating version {new_version} for agent {name}: {str(e)}")
            return False, f"Error creating version: {str(e)}"
        finally:
            db.close()
    
    @classmethod
    def _parse_version(cls, version_str: str):
        """
        Properly parse version string using SemVer.

        Args:
            version_str: Version string (e.g., "1.2.3")

        Returns:
            Parsed version object that supports comparison
        """
        # Handle edge cases
        if not version_str:
            return parse_version("0.0.0")

        try:
            return parse_version(version_str)
        except:
            # Fallback for non-standard versions
            parts = []
            for part in version_str.split('.'):
                try:
                    parts.append(int(part))
                except ValueError:
                    parts.append(0)

            # Ensure at least major.minor.patch
            while len(parts) < 3:
                parts.append(0)

            return parse_version('.'.join(str(p) for p in parts))
    
    
    @classmethod
    def export_agents(cls, filename: str) -> Tuple[bool, str]:
        """
        Export agents to a JSON file.
        
        Args:
            filename: Path to save the JSON file
            
        Returns:
            Tuple of (success, message)
        """
        try:
            agents = cls.get_all_agents()
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(agents, f, indent=4)
                
            return True, f"Exported {len(agents)} agents to {filename}"
            
        except Exception as e:
            logger.error(f"Error exporting agents to {filename}: {str(e)}")
            return False, f"Error exporting agents: {str(e)}"
    
    @classmethod
    def import_agents(cls, filename: str, overwrite: bool = False) -> Tuple[bool, str]:
        """
        Import agents from a JSON file.
        
        Args:
            filename: Path to the JSON file
            overwrite: Whether to overwrite existing agents
            
        Returns:
            Tuple of (success, message)
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                agents_data = json.load(f)
                
            if not isinstance(agents_data, list):
                return False, "Invalid agents file format"
                
            success_count = 0
            error_count = 0
            
            for agent_data in agents_data:
                try:
                    # Skip if agent exists and overwrite is False
                    name = agent_data.get('name')
                    version = str(agent_data.get('version', '1.0'))
                    
                    if not overwrite:
                        existing = cls.get_agent(name, version)
                        if existing:
                            continue
                            
                    success, _ = cls.save_agent(agent_data)
                    if success:
                        success_count += 1
                    else:
                        error_count += 1
                        
                except Exception as e:
                    logger.error(f"Error importing agent {agent_data.get('name')}: {str(e)}")
                    error_count += 1
                    
            return True, f"Imported {success_count} agents ({error_count} errors)"
            
        except Exception as e:
            logger.error(f"Error importing agents from {filename}: {str(e)}")
            return False, f"Error importing agents: {str(e)}"