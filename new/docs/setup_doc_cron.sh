#!/bin/bash

# Setup a cron job for regular documentation updates
# This script sets up a daily cron job to run the smart_doc_manager.py

# Get the absolute path to the project root
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Create cron job entry (runs daily at 2:00 AM)
CRON_JOB="0 2 * * * cd $PROJECT_ROOT && python $PROJECT_ROOT/docs/smart_doc_manager.py >> $PROJECT_ROOT/docs/doc_update.log 2>&1"

# Check if cron job already exists
if (crontab -l | grep -q "$PROJECT_ROOT/docs/smart_doc_manager.py"); then
    echo "Cron job for documentation updates already exists."
else
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    echo "Cron job for documentation updates added successfully."
fi

echo "Documentation will be automatically updated daily at 2:00 AM."
echo "To view the cron job, use: crontab -l" 