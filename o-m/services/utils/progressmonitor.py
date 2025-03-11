from core import *  # Import the Config class from core.py

class ProgressMonitor:
    """Handles progress tracking and activity logging during analysis"""
    
    def __init__(self):
        self.activities = []
        self.current_stage = 0
        self.stages = [
            "Initializing Analysis",
            "Processing Data",
            "Generating Insights", 
            "Finalizing Results"
        ]
        self.logger = logging.getLogger(__name__)
        self.stage_progress = {
            stage: 0 for stage in self.stages
        }
        
    def add_activity(self, title: str, description: str):
        """Add a new activity to the log with timestamp"""
        timestamp = datetime.now().isoformat()
        activity = {
            "timestamp": timestamp,
            "title": title,
            "description": description,
            "stage": self.current_stage
        }
        self.activities.append(activity)
        return activity
        
    def advance_stage(self):
        """Advance to the next stage with completion tracking"""
        if self.current_stage < len(self.stages):
            # Mark previous stage as complete
            if self.current_stage > 0:
                self.stage_progress[self.stages[self.current_stage - 1]] = 100
            
            self.current_stage += 1
            self.add_activity(
                f"Stage {self.current_stage} Started",
                f"Beginning {self.stages[self.current_stage - 1]}"
            )
            
            return {
                "stage": self.current_stage,
                "title": self.stages[self.current_stage - 1]
            }
        return None

    def update_stage_progress(self, percentage: float):
        """Update progress for current stage"""
        if 0 <= self.current_stage < len(self.stages):
            self.stage_progress[self.stages[self.current_stage]] = min(percentage, 100)
        
    def start_post_processing(self):
        """Indicate that main analysis is complete but post-processing continues"""
        self.analysis_complete = True
        self.post_processing = True
        self.add_activity(
            "Post-Processing",
            "Preparing final results and formatting output..."
        )
        
    def complete_processing(self):
        """Mark all processing as complete"""
        self.post_processing = False
        self.add_activity(
            "Processing Complete",
            "Analysis and formatting finished"
        )
        
    def get_status(self):
        """Get comprehensive current status"""
        return {
            "current_stage": self.current_stage,
            "total_stages": len(self.stages),
            "activities": self.activities[-5:],  # Return last 5 activities
            "current_stage_name": self.stages[self.current_stage - 1] if self.current_stage > 0 else "",
            "stage_progress": self.stage_progress,
            "analysis_complete": self.analysis_complete,
            "post_processing": self.post_processing
        }
 