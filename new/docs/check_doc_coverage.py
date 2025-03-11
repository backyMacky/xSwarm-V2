#!/usr/bin/env python
"""
Documentation Coverage Checker

This script checks for gaps in documentation coverage by comparing 
Python files in the codebase with generated documentation files.
"""

import os
import glob
import sys
from datetime import datetime

def find_all_python_files(base_dir=None):
    """Find all Python files in the project"""
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Define directories to search
    search_dirs = [
        os.path.join(base_dir, "services"),
        os.path.join(base_dir, "agents"),
        os.path.join(base_dir, "backend"),
        os.path.join(base_dir, "services", "utils"),
        os.path.join(base_dir, "services", "vector_db"),
        os.path.join(base_dir, "services", "analysis")
    ]
    
    # Also check for core.py in the base directory
    core_py = os.path.join(base_dir, "core.py")
    
    python_files = []
    for directory in search_dirs:
        if os.path.exists(directory):
            pattern = os.path.join(directory, "**", "*.py")
            files = glob.glob(pattern, recursive=True)
            python_files.extend(files)
    
    # Add core.py if it exists
    if os.path.exists(core_py):
        python_files.append(core_py)
    
    # Exclude test files and __init__.py
    python_files = [f for f in python_files if not (
        f.endswith('__init__.py') or 
        'test_' in os.path.basename(f) or
        os.path.basename(f).startswith('_')
    )]
    
    return python_files

def get_module_names(python_files):
    """Extract module names from file paths"""
    return [os.path.splitext(os.path.basename(file))[0] for file in python_files]

def get_documented_modules(docs_dir):
    """Get list of documented modules"""
    modules_dir = os.path.join(docs_dir, "modules")
    if not os.path.exists(modules_dir):
        return []
    
    doc_files = glob.glob(os.path.join(modules_dir, "*.md"))
    return [os.path.splitext(os.path.basename(file))[0] for file in doc_files]

def check_coverage(python_modules, documented_modules):
    """Check for documentation coverage gaps"""
    covered = set(documented_modules)
    all_modules = set(python_modules)
    
    missing = all_modules - covered
    extra = covered - all_modules
    
    return {
        'total_modules': len(all_modules),
        'documented': len(covered),
        'coverage_percent': round((len(covered) / len(all_modules)) * 100 if all_modules else 0, 2),
        'missing': sorted(list(missing)),
        'extra': sorted(list(extra))
    }

def generate_report(results):
    """Generate a coverage report"""
    report = f"""# Documentation Coverage Report

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary

- Total Python modules: {results['total_modules']}
- Documented modules: {results['documented']}
- Coverage: {results['coverage_percent']}%

## Missing Documentation

The following modules have no documentation:

"""

    if results['missing']:
        for module in results['missing']:
            report += f"- {module}\n"
    else:
        report += "None! All modules are documented.\n"
    
    report += "\n## Possibly Outdated Documentation\n\n"
    report += "The following documentation files exist but do not match any current module:\n\n"
    
    if results['extra']:
        for module in results['extra']:
            report += f"- {module}\n"
    else:
        report += "None! All documentation files match existing modules.\n"
    
    return report

def main():
    """Main function to check documentation coverage"""
    print("Checking documentation coverage...")
    
    # Get base directories
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docs_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Find all Python files
    python_files = find_all_python_files(base_dir)
    python_modules = get_module_names(python_files)
    
    # Get documented modules
    documented_modules = get_documented_modules(docs_dir)
    
    # Check coverage
    results = check_coverage(python_modules, documented_modules)
    
    # Generate report
    report = generate_report(results)
    
    # Save report
    report_path = os.path.join(docs_dir, "coverage_report.md")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Documentation coverage: {results['coverage_percent']}%")
    print(f"Report saved to: {report_path}")
    
    if results['missing']:
        print(f"\nModules missing documentation: {len(results['missing'])}")
        for module in results['missing'][:5]:  # Show first 5
            print(f"- {module}")
        if len(results['missing']) > 5:
            print(f"- ...plus {len(results['missing']) - 5} more (see report)")
    
    # Return non-zero exit code if coverage is less than 100%
    if results['coverage_percent'] < 100:
        print("\nWarning: Some modules are missing documentation!")
        if "-q" not in sys.argv:  # Not quiet mode
            return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 