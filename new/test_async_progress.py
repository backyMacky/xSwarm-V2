import asyncio
import os
import sys
import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import required modules
from services.utils.progressmonitor import ProgressMonitor
from services.utils.event_system import EventSystem, EventType
from services.webscraper import WebScraper
from core import Config

# Configure event subscription for progress events
class ProgressEventSubscriber:
    def __init__(self):
        self.async_tasks = {}
        self.events = []
        
    def handle_event(self, event):
        event_dict = event.to_dict()
        self.events.append(event_dict)
        
        # Track async tasks
        if event.event_type == EventType.ASYNC_TASK and 'data' in event_dict and event_dict['data']:
            task_id = event_dict['data'].get('task_id')
            if task_id:
                self.async_tasks[task_id] = event_dict['data']
                
        # Print to console for debugging
        print(f"[{event.event_type.value.upper()}] {event.timestamp}: {event.message}")
        
        # Print additional data for ASYNC_TASK events
        if event.event_type == EventType.ASYNC_TASK and event.data:
            data = event.data
            if 'progress' in data:
                print(f"  Progress: {data['progress']}%")
            if 'status' in data:
                print(f"  Status: {data['status']}")
            if 'stage' in data:
                print(f"  Stage: {data['stage']}")
                
    def save_events(self, filename):
        with open(filename, 'w') as f:
            json.dump(self.events, f, indent=2)
            
    def print_summary(self):
        print("\n--- ASYNC TASK SUMMARY ---")
        for task_id, task in self.async_tasks.items():
            print(f"Task: {task.get('task_name')} (ID: {task_id})")
            print(f"  Status: {task.get('status', 'unknown')}")
            if 'duration' in task:
                print(f"  Duration: {task.get('duration'):.2f}s")
            if 'error' in task:
                print(f"  Error: {task.get('error')}")
            print()

async def run_test():
    # Set up EventSystem and ProgressMonitor
    event_system = EventSystem()
    progress_monitor = ProgressMonitor(
        stages=["Initialization", "Web Search", "Data Processing", "Completion"],
        process_name="Async Progress Test",
        event_system=event_system
    )
    
    # Create subscriber and subscribe to events
    subscriber = ProgressEventSubscriber()
    event_system.subscribe(EventType.INFO, subscriber.handle_event)
    event_system.subscribe(EventType.PROGRESS, subscriber.handle_event)
    event_system.subscribe(EventType.ASYNC_TASK, subscriber.handle_event)
    event_system.subscribe(EventType.ERROR, subscriber.handle_event)
    
    # Start the test process
    progress_monitor.start_stage("Initialization")
    progress_monitor.add_activity("Test startup", "Initializing test components")
    
    # Create a minimal config for the WebScraper
    config = Config()
    config.WEB_MAX_WORKERS = 3
    config.PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
    config.GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY', '')
    config.GOOGLE_SEARCH_ENGINE_ID = os.environ.get('GOOGLE_SEARCH_ENGINE_ID', '')
    
    # Create WebScraper with progress tracking
    scraper = WebScraper(config)
    scraper.set_progress_tracker(progress_monitor)
    
    # Start web search stage
    progress_monitor.start_stage("Web Search")
    progress_monitor.add_activity("Beginning Search", "Starting web search operations")
    
    # Perform async web search
    print("Starting web search for 'artificial intelligence trends 2023'...")
    articles = await scraper.gather_articles_async(
        "artificial intelligence trends 2023", 
        limit=5
    )
    
    # Process results
    progress_monitor.start_stage("Data Processing")
    
    processing_task_id = progress_monitor.start_async_task(
        "Processing Articles",
        f"Processing {len(articles)} articles"
    )
    
    # Simulate processing with progress updates
    total_articles = len(articles)
    for i, article in enumerate(articles):
        # Simulate some processing time
        await asyncio.sleep(1)
        
        # Report progress
        progress = ((i + 1) / total_articles) * 100
        progress_monitor.update_async_task(
            processing_task_id,
            progress=progress,
            message=f"Processed article {i+1}/{total_articles} ({len(article)} chars)"
        )
    
    # Complete the processing
    progress_monitor.complete_async_task(
        processing_task_id,
        message=f"Completed processing {total_articles} articles"
    )
    
    # Complete test
    progress_monitor.start_stage("Completion")
    progress_monitor.add_activity("Test Complete", "All async operations have finished")
    progress_monitor.complete_processing()
    
    # Save and print summary
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    subscriber.save_events(f"async_progress_log_{timestamp}.json")
    subscriber.print_summary()
    
    print(f"\nTest complete! Found and processed {len(articles)} articles.")
    print(f"Event log saved to: async_progress_log_{timestamp}.json")

if __name__ == "__main__":
    # Run the test
    asyncio.run(run_test()) 