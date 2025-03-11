"""
Script to apply patches to AutoGen library files.
"""
import os
import shutil
import sys

def apply_logger_utils_patch():
    """Apply the patch to fix the datetime.utcnow() deprecation warning."""
    # Get the virtual environment path
    venv_path = os.path.join(os.getcwd(), 'xswenv')
    
    # Path to the original file
    original_file = os.path.join(venv_path, 'Lib', 'site-packages', 'autogen', 'logger', 'logger_utils.py')
    
    # Path to the patch file
    patch_file = os.path.join(os.getcwd(), 'patches', 'logger_utils_patch.py')
    
    # Backup the original file
    backup_file = original_file + '.bak'
    
    if not os.path.exists(original_file):
        print(f"Error: Original file not found at {original_file}")
        return False
    
    try:
        # Create backup if it doesn't exist
        if not os.path.exists(backup_file):
            print(f"Creating backup of {original_file}")
            shutil.copy2(original_file, backup_file)
        
        # Copy the patch file to the original location
        print(f"Applying patch to {original_file}")
        shutil.copy2(patch_file, original_file)
        
        print("Patch applied successfully!")
        return True
    except Exception as e:
        print(f"Error applying patch: {str(e)}")
        return False

def main():
    """Main function to apply all patches."""
    print("Applying patches to AutoGen library files...")
    
    # Apply the logger_utils patch
    if apply_logger_utils_patch():
        print("All patches applied successfully!")
    else:
        print("Failed to apply some patches.")
        sys.exit(1)

if __name__ == "__main__":
    main() 