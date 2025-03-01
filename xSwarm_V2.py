import subprocess
import sys
import time


def run_app():
    """
    Runs app.py in a separate process and restarts it if it crashes.
    """
    while True:
        try:
            print("Starting app.py...")
            process = subprocess.Popen([sys.executable, "app/app.py"], stdout=sys.stdout, stderr=sys.stderr)
            process.wait()
            time.sleep(5)
        except KeyboardInterrupt:
            print("Shutting down xswarm_v2.py...")
            process.terminate()
            break
        except Exception as e:
            print(f"Error occurred: {e}. Restarting app.py in 5 seconds...")
            time.sleep(5)


if __name__ == "__main__":
    run_app()
    
''' import os
from pathlib import Path
import datetime

def generate_directory_structure(start_path='.', output_file='directory_structure.txt', indent='    '):
    """
    Generate a detailed directory structure with file information, ignoring 'xswenv' directory.
    
    Args:
        start_path (str): The starting directory path (defaults to current directory)
        output_file (str): Name of the output file to save the structure
        indent (str): Indentation string for hierarchy levels
    """
    def get_file_info(path):
        """Get detailed information about a file."""
        stats = path.stat()
        size = stats.st_size
        modified = datetime.datetime.fromtimestamp(stats.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
        
        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024 * 1024:
            size_str = f"{size/1024:.1f} KB"
        else:
            size_str = f"{size/(1024*1024):.1f} MB"
            
        return f"[{size_str}, Modified: {modified}]"

    root_path = Path(start_path).resolve()
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"Directory Structure for: {root_path}\n")
        f.write(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("-" * 80 + "\n\n")
        
        for path in sorted(root_path.rglob('*')):
            try:
                # Skip the xswenv directory and its contents
                if 'xswenv' in path.parts:
                    continue
                    
                relative_path = path.relative_to(root_path)
                depth = len(relative_path.parts)
                line_prefix = indent * (depth - 1)
                
                if path.is_file():
                    file_info = get_file_info(path)
                    f.write(f"{line_prefix}📄 {path.name} {file_info}\n")
                else:
                    f.write(f"{line_prefix}📁 {path.name}/\n")
                    
            except (PermissionError, OSError) as e:
                f.write(f"{line_prefix}⚠️ Error accessing {path.name}: {str(e)}\n")

if __name__ == "__main__":
    try:
        directory = input("Enter directory path (press Enter for current directory): ").strip()
        if not directory:
            directory = '.'
            
        output_file = 'directory_structure.txt'
        generate_directory_structure(directory, output_file)
        print(f"\nDirectory structure has been saved to {output_file}")
        
        with open(output_file, 'r', encoding='utf-8') as f:
            print("\nGenerated Structure:")
            print(f.read())
            
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        '''