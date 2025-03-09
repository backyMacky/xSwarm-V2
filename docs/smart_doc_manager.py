#!/usr/bin/env python
"""
Smart Documentation Manager

This script provides a comprehensive solution for maintaining up-to-date documentation
by tracking file changes and leveraging OpenAI to validate and enhance documentation.

Features:
- File change detection using hash tracking
- Selective documentation regeneration only for changed files
- OpenAI integration for documentation validation and enhancement
- Scheduled and on-demand execution

Usage:
    python docs/smart_doc_manager.py [--force] [--check-only]
"""

import os
import sys
import glob
import hashlib
import json
import time
import argparse
import logging
import schedule
from datetime import datetime
from typing import Dict, List, Set, Optional, Tuple, Any

# Add the project root to the Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Import core modules
from core import Config
from services.utils.doc_generator import DocGenerator, DocItem
from services.openai import OpenAIAssistant
from services.prompt_manager import PromptManager, PromptConfig

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("smart_doc_manager")

class FileTracker:
    """
    Tracks file changes using hash-based tracking to detect modifications.
    """
    
    def __init__(self, tracking_file: str = None):
        """
        Initialize the file tracker.
        
        Args:
            tracking_file: Path to the file tracking database
        """
        self.tracking_file = tracking_file or os.path.join(
            PROJECT_ROOT, 'docs', '.file_tracking.json'
        )
        self.file_hashes = self._load_tracking_data()
        
    def _load_tracking_data(self) -> Dict[str, str]:
        """Load file tracking data from disk"""
        if os.path.exists(self.tracking_file):
            try:
                with open(self.tracking_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"Tracking file {self.tracking_file} is corrupted. Creating new.")
                return {}
        return {}
    
    def _save_tracking_data(self):
        """Save tracking data to disk"""
        os.makedirs(os.path.dirname(self.tracking_file), exist_ok=True)
        with open(self.tracking_file, 'w', encoding='utf-8') as f:
            json.dump(self.file_hashes, f, indent=2)
    
    def get_file_hash(self, file_path: str) -> str:
        """
        Calculate the hash of a file's contents.
        
        Args:
            file_path: Path to the file
            
        Returns:
            str: MD5 hash of the file contents
        """
        if not os.path.exists(file_path):
            return ""
            
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def has_file_changed(self, file_path: str) -> bool:
        """
        Check if a file has changed since last tracked.
        
        Args:
            file_path: Path to the file
            
        Returns:
            bool: True if file has changed, False otherwise
        """
        if not os.path.exists(file_path):
            return False
            
        current_hash = self.get_file_hash(file_path)
        previous_hash = self.file_hashes.get(file_path)
        
        return previous_hash != current_hash
    
    def update_file_tracking(self, file_path: str):
        """
        Update the tracking information for a file.
        
        Args:
            file_path: Path to the file
        """
        if os.path.exists(file_path):
            self.file_hashes[file_path] = self.get_file_hash(file_path)
            self._save_tracking_data()
    
    def get_changed_files(self, file_paths: List[str]) -> List[str]:
        """
        Get a list of files that have changed.
        
        Args:
            file_paths: List of file paths to check
            
        Returns:
            List[str]: List of file paths that have changed
        """
        return [path for path in file_paths if self.has_file_changed(path)]


class DocumentationEnhancer:
    """
    Uses OpenAI to validate and enhance documentation.
    """
    
    def __init__(self, config: Config):
        """
        Initialize the documentation enhancer.
        
        Args:
            config: System configuration
        """
        self.config = config
        self.openai_assistant = OpenAIAssistant(config)
        
        # Initialize prompt manager with specific configuration for documentation
        prompt_config = PromptConfig(
            max_length=8000,
            max_tokens=2000,
            model_name="gpt-4o", 
            truncation_strategy="smart"
        )
        self.prompt_manager = PromptManager(prompt_config)
        
        # Map of file extensions to language identifiers
        self.language_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.html': 'html',
            '.css': 'css',
            '.md': 'markdown'
        }
    
    def get_language_identifier(self, file_path: str) -> str:
        """Get language identifier based on file extension"""
        ext = os.path.splitext(file_path)[1]
        return self.language_map.get(ext, 'text')
    
    async def verify_documentation(self, doc_item: DocItem, source_file: str) -> Tuple[bool, str]:
        """
        Verify if documentation matches the source file and is complete.
        
        Args:
            doc_item: Documentation item to verify
            source_file: Source file path
            
        Returns:
            Tuple[bool, str]: (is_valid, reason)
        """
        # Read source file content
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                source_content = f.read()
        except Exception as e:
            logger.error(f"Error reading source file {source_file}: {e}")
            return False, f"Error reading source file: {str(e)}"
            
        # Generate prompt for OpenAI
        language = self.get_language_identifier(source_file)
        
        prompt = f"""Please verify if the documentation for this {language} file is accurate and complete.

Source file ({os.path.basename(source_file)}):
```{language}
{source_content}
```

Current documentation:
{doc_item.to_markdown()}

Please analyze:
1. Is the documentation accurate and consistent with the code?
2. Are all public classes, methods, and functions documented?
3. Are parameter descriptions complete and accurate?
4. Are return value descriptions present where needed?
5. Are there any missing or unclear sections?

Response format:
- is_valid: [true/false]
- issues: [list of specific issues if any]
- suggestions: [specific suggestions for improvement]
"""
        
        # Optimize prompt if needed
        if self.prompt_manager.count_tokens(prompt) > self.prompt_manager.config.max_tokens:
            prompt = self.prompt_manager.optimize_prompt(prompt)
        
        try:
            # Get response from OpenAI
            response = self.openai_assistant.get_expert_advice(prompt)
            
            # Parse response
            is_valid = "is_valid: true" in response.lower()
            
            return is_valid, response
        except Exception as e:
            logger.error(f"Error verifying documentation with OpenAI: {e}")
            return False, f"Error verifying with OpenAI: {str(e)}"
    
    async def enhance_documentation(self, doc_item: DocItem, source_file: str) -> Optional[str]:
        """
        Enhance documentation based on the source file.
        
        Args:
            doc_item: Documentation item to enhance
            source_file: Source file path
            
        Returns:
            Optional[str]: Enhanced markdown documentation or None if failed
        """
        # Read source file content
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                source_content = f.read()
        except Exception as e:
            logger.error(f"Error reading source file {source_file}: {e}")
            return None
            
        # Generate prompt for OpenAI
        language = self.get_language_identifier(source_file)
        
        prompt = f"""Please enhance the documentation for this {language} file.

Source file ({os.path.basename(source_file)}):
```{language}
{source_content}
```

Current documentation:
{doc_item.to_markdown()}

Please:
1. Improve and complete all class, method, and function descriptions
2. Ensure all parameters are documented with types and descriptions
3. Add return value documentation where missing
4. Add usage examples where helpful
5. Maintain the existing markdown structure
6. Focus on business logic and integration points
7. Keep the documentation concise but comprehensive

Please provide the complete enhanced documentation in markdown format.
"""
        
        # Optimize prompt if needed
        if self.prompt_manager.count_tokens(prompt) > self.prompt_manager.config.max_tokens:
            prompt = self.prompt_manager.optimize_prompt(prompt)
        
        try:
            # Get response from OpenAI
            response = self.openai_assistant.get_expert_advice(prompt)
            
            # Extract the markdown content from the response
            # This is a simple approach - we might need more sophisticated parsing if the response format varies
            if "```markdown" in response:
                # Extract content between markdown code blocks
                md_parts = response.split("```markdown")
                if len(md_parts) > 1:
                    md_content = md_parts[1].split("```")[0].strip()
                    return md_content
            
            # Fallback: return the whole response
            return response
        except Exception as e:
            logger.error(f"Error enhancing documentation with OpenAI: {e}")
            return None


class SmartDocumentationManager:
    """
    Smart Documentation Manager coordinates the documentation generation process,
    tracking file changes and using OpenAI to enhance documentation.
    """
    
    def __init__(self):
        """Initialize the smart documentation manager"""
        self.config = Config()
        self.project_root = PROJECT_ROOT
        self.doc_generator = DocGenerator()
        self.file_tracker = FileTracker()
        self.doc_enhancer = DocumentationEnhancer(self.config)
        
        # Define documentation directories
        self.docs_dir = os.path.join(self.project_root, 'docs')
        self.modules_dir = os.path.join(self.docs_dir, 'modules')
        self.concepts_dir = os.path.join(self.docs_dir, 'concepts')
        self.guides_dir = os.path.join(self.docs_dir, 'guides')
        self.api_dir = os.path.join(self.docs_dir, 'api')
        
        # Ensure directories exist
        for directory in [self.docs_dir, self.modules_dir, self.concepts_dir, 
                         self.guides_dir, self.api_dir]:
            os.makedirs(directory, exist_ok=True)
            
        # Last run timestamp
        self.last_run_file = os.path.join(self.docs_dir, '.last_run')
        
        logger.info(f"Smart Documentation Manager initialized with project root: {self.project_root}")
    
    def find_python_files(self) -> List[str]:
        """
        Find all Python files in the project to be documented.
        
        Returns:
            List[str]: List of Python file paths
        """
        python_files = []
        
        # Define directories to search
        dirs_to_search = [
            os.path.join(self.project_root, 'services'),
            os.path.join(self.project_root, 'agents'),
            os.path.join(self.project_root, 'backend')
        ]
        
        # Add additional subdirectories
        services_dir = os.path.join(self.project_root, 'services')
        if os.path.exists(services_dir):
            for subdir in os.listdir(services_dir):
                subdir_path = os.path.join(services_dir, subdir)
                if os.path.isdir(subdir_path):
                    dirs_to_search.append(subdir_path)
        
        # Search all directories
        for directory in dirs_to_search:
            if os.path.exists(directory) and os.path.isdir(directory):
                # Use glob to recursively find .py files
                pattern = os.path.join(directory, '**', '*.py')
                python_files.extend(glob.glob(pattern, recursive=True))
        
        # Add core.py if it exists
        core_path = os.path.join(self.project_root, 'core.py')
        if os.path.exists(core_path):
            python_files.append(core_path)
        
        # Add app.py if it exists
        app_path = os.path.join(self.project_root, 'app.py')
        if os.path.exists(app_path):
            python_files.append(app_path)
        
        # Exclude test files and __init__.py
        python_files = [f for f in python_files if not (
            f.endswith('__init__.py') or 
            'test_' in os.path.basename(f) or
            os.path.basename(f).startswith('_')
        )]
        
        logger.info(f"Found {len(python_files)} Python files for documentation")
        return python_files
    
    def get_changed_files(self, force: bool = False) -> List[str]:
        """
        Get list of files that have changed since last documentation run.
        
        Args:
            force (bool): Force check all files
            
        Returns:
            List[str]: List of changed file paths
        """
        all_files = self.find_python_files()
        
        if force:
            logger.info("Forcing check on all files")
            return all_files
        
        changed_files = self.file_tracker.get_changed_files(all_files)
        logger.info(f"Found {len(changed_files)} changed files out of {len(all_files)} total files")
        return changed_files
    
    async def process_file(self, file_path: str, enhance: bool = True) -> Optional[DocItem]:
        """
        Process a single file for documentation.
        
        Args:
            file_path (str): Path to the file
            enhance (bool): Whether to enhance documentation with OpenAI
            
        Returns:
            Optional[DocItem]: Documentation item or None if failed
        """
        logger.info(f"Processing file: {file_path}")
        
        # Generate documentation
        doc_item = self.doc_generator.document_module_from_file(file_path)
        
        if not doc_item:
            logger.warning(f"Failed to generate documentation for {file_path}")
            return None
        
        if enhance:
            # Verify and enhance documentation with OpenAI
            is_valid, reason = await self.doc_enhancer.verify_documentation(doc_item, file_path)
            
            if not is_valid:
                logger.info(f"Documentation for {file_path} needs enhancement: {reason}")
                enhanced_doc = await self.doc_enhancer.enhance_documentation(doc_item, file_path)
                
                if enhanced_doc:
                    # Save enhanced documentation
                    module_name = os.path.splitext(os.path.basename(file_path))[0]
                    output_path = os.path.join(self.modules_dir, f"{module_name}.md")
                    
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.write(enhanced_doc)
                    
                    logger.info(f"Enhanced documentation saved to {output_path}")
                    
                    # Update file tracking
                    self.file_tracker.update_file_tracking(file_path)
                    return doc_item
            else:
                logger.info(f"Documentation for {file_path} is valid")
        
        # Save documentation
        module_name = os.path.splitext(os.path.basename(file_path))[0]
        output_path = os.path.join(self.modules_dir, f"{module_name}.md")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(doc_item.to_markdown())
        
        logger.info(f"Documentation saved to {output_path}")
        
        # Update file tracking
        self.file_tracker.update_file_tracking(file_path)
        return doc_item
    
    async def run(self, force: bool = False, check_only: bool = False):
        """
        Run the documentation manager.
        
        Args:
            force (bool): Force processing all files
            check_only (bool): Only check for changes without updating docs
        """
        start_time = datetime.now()
        logger.info("Starting Smart Documentation Manager run")
        
        # Get changed files
        changed_files = self.get_changed_files(force)
        
        if check_only:
            logger.info(f"Check only: {len(changed_files)} files have changed")
            if changed_files:
                for file in changed_files:
                    logger.info(f"Changed file: {file}")
            return
        
        if not changed_files:
            logger.info("No files have changed. Documentation is up to date.")
            return
        
        # Process each changed file
        for file_path in changed_files:
            await self.process_file(file_path)
        
        # Update README with documentation links
        self.update_readme()
        
        # Update last run timestamp
        with open(self.last_run_file, 'w') as f:
            f.write(datetime.now().isoformat())
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        logger.info(f"Documentation run completed in {duration:.2f} seconds")
        logger.info(f"Processed {len(changed_files)} files")
    
    def update_readme(self):
        """Update the README.md file with documentation links"""
        readme_path = os.path.join(self.project_root, 'README.md')
        
        if not os.path.exists(readme_path):
            logger.warning(f"README.md not found at {readme_path}")
            return
        
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if documentation section exists
        doc_section = "## 📚 Documentation\n\n"
        doc_end_markers = ["## ", "# "]
        
        if doc_section in content:
            # Update existing documentation section
            start_idx = content.find(doc_section) + len(doc_section)
            
            # Find the end of the section
            end_idx = len(content)
            for marker in doc_end_markers:
                marker_idx = content.find(marker, start_idx)
                if marker_idx != -1 and marker_idx < end_idx:
                    end_idx = marker_idx
            
            # Generate new documentation links
            doc_links = self._generate_doc_links()
            
            # Replace content
            new_content = content[:start_idx] + doc_links + content[end_idx:]
        else:
            # Add documentation section
            doc_links = self._generate_doc_links()
            
            # Find where to insert
            license_idx = content.find("## License")
            if license_idx != -1:
                new_content = content[:license_idx] + doc_section + doc_links + "\n\n" + content[license_idx:]
            else:
                new_content = content + "\n\n" + doc_section + doc_links + "\n"
        
        # Save updated README
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"README.md updated with documentation links")
    
    def _generate_doc_links(self) -> str:
        """Generate markdown links to documentation files"""
        # Get all module documentation files
        module_docs = glob.glob(os.path.join(self.modules_dir, '*.md'))
        module_names = [os.path.splitext(os.path.basename(doc))[0] for doc in module_docs]
        
        links = "The project documentation is organized as follows:\n\n"
        links += "### Module Documentation\n\n"
        
        for module_name in sorted(module_names):
            rel_path = os.path.join('docs', 'modules', f"{module_name}.md")
            links += f"- [{module_name}]({rel_path})\n"
        
        links += "\n### Conceptual Documentation\n\n"
        links += "- [Business Logic](docs/concepts/business_logic.md)\n"
        
        links += "\n### Maintenance\n\n"
        links += "Documentation is automatically maintained using the [smart_doc_manager.py](docs/smart_doc_manager.py) script.\n"
        links += "To update documentation, run:\n\n"
        links += "```bash\n"
        links += "python docs/smart_doc_manager.py\n"
        links += "```\n\n"
        links += "The script intelligently detects file changes and only updates documentation when needed.\n"
        links += "It also leverages OpenAI to enhance and validate documentation quality.\n"
        
        return links
    
    def schedule_regular_updates(self, interval_hours: int = 24):
        """
        Schedule regular documentation updates.
        
        Args:
            interval_hours (int): Interval in hours
        """
        logger.info(f"Scheduling documentation updates every {interval_hours} hours")
        schedule.every(interval_hours).hours.do(self.run)
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute


async def main():
    """Main function to run the Smart Documentation Manager"""
    parser = argparse.ArgumentParser(description="Smart Documentation Manager")
    parser.add_argument("--force", action="store_true", help="Force processing all files")
    parser.add_argument("--check-only", action="store_true", help="Only check for changes without updating docs")
    parser.add_argument("--schedule", type=int, help="Schedule updates with interval in hours", default=0)
    args = parser.parse_args()
    
    doc_manager = SmartDocumentationManager()
    
    if args.schedule > 0:
        # Schedule regular updates
        doc_manager.schedule_regular_updates(args.schedule)
    else:
        # Run once
        await doc_manager.run(force=args.force, check_only=args.check_only)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main()) 