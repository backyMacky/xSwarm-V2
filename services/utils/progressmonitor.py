from core import *  # Import the Config class from core.py
from typing import List
from services.utils.event_system import EventType, EventSystem  # Add this import
import time
import uuid

class ProgressMonitor:
    """
    Manages and tracks the progress of multi-stage processes, providing detailed activity logging
    and integration with the EventSystem for real-time updates.  This class is crucial for
    monitoring the execution of complex analyses and providing transparency to users and other
    system components.

    **Business Logic:**

    The `ProgressMonitor` plays a vital role in:

    1.  **Process Transparency:**  Provides a clear view of the current stage and progress of an analysis.
        This is essential for user interfaces and for automated monitoring systems.
    2.  **Real-time Updates:**  Leverages the `EventSystem` to broadcast progress updates, allowing other
        parts of the system to react to changes in the analysis state.
    3.  **Activity Auditing:**  Records a detailed log of activities within each stage, facilitating
        debugging, performance analysis, and compliance reporting.
    4.  **Stage Management:**  Defines and manages the different stages of a process, allowing for
        structured execution and clear progress reporting.
    5. **Post-processing Control**: Allows for a clear distinction between the main processing and any follow-up tasks.

    **Ontology:**

    *   **Activity:** A specific action or task performed within a stage (e.g., "Loading Data," "Calculating Metrics").
    *   **Stage:** A discrete phase within a larger process (e.g., "Data Acquisition," "Analysis," "Report Generation").
    *   **Process:** The overall operation being monitored (e.g., "Market Analysis," "Customer Segmentation").
    *   **Progress:** The degree of completion of a stage or the overall process, expressed as a percentage.
    *   **Event System:** The mechanism for broadcasting progress updates and other events to subscribed components.
    * **Post-Processing**: Activities that occur after the main processing stages.

    :param stages: A list of strings defining the names of the stages in the process.
    :type stages: List[str], optional
    :param process_name: A descriptive name for the process being monitored (e.g., "Financial Analysis").
    :type process_name: str, optional
    :param event_system: The `EventSystem` instance to use for publishing progress events.
    :type event_system: EventSystem, optional
    """
    
    def __init__(self, stages: List[str] = None, process_name: str = "Analysis", event_system: EventSystem = None):
        """
        Initializes the ProgressMonitor.

        :param stages: A list of strings defining the names of the stages in the process.  Defaults to a standard set of analysis stages if not provided.
        :param process_name: A descriptive name for the process being monitored (e.g., "Financial Analysis"). Defaults to "Analysis".
        :param event_system: The `EventSystem` instance to use for publishing progress events.  If None, events will not be published.
        """
        self.activities: List[Dict[str, Any]] = []  #: List to store activity log entries.
        self.current_stage: int = 0  #: Index of the currently active stage (0 indicates no stage is active).
        self.stages: List[str] = stages or [  #: List of stage names.
            "Initializing Analysis",
            "Processing Data",
            "Generating Insights", 
            "Finalizing Results"
        ]
        self.process_name: str = process_name  #: Name of the process being tracked.
        self.event_system: EventSystem = event_system  #: Event system instance for emitting events.
        self.logger = logging.getLogger(__name__)  #: Logger instance for recording warnings and errors.
        self.stage_progress: Dict[str, float] = {  #: Dictionary tracking progress percentage for each stage.
            stage: 0 for stage in self.stages
        }
        self.analysis_complete: bool = False  #: Flag indicating whether the main analysis is complete.
        self.post_processing: bool = False  #: Flag indicating whether post-processing is in progress.
        
    def add_activity(self, title: str, description: str) -> Dict[str, Any]:
        """
        Adds a new activity to the activity log, records the timestamp, and emits a PROGRESS event.

        :param title: A short title for the activity (e.g., "Loading Data").
        :param description: A more detailed description of the activity.
        :return: The newly created activity log entry.
        """
        timestamp = datetime.now().isoformat()
        activity = {
            "timestamp": timestamp,
            "title": title,
            "description": description,
            "stage": self.current_stage
        }
        self.activities.append(activity)
        
        # Emit event if event system is available
        if self.event_system:
            self.event_system.emit(
                EventType.PROGRESS,
                f"{title}: {description}",
                source=self.process_name
            )
            
        return activity
        
    def start_stage(self, stage_name: str) -> Optional[Dict[str, Any]]:
        """
        Starts a specific stage of processing, identified by its name.  If the stage name is not
        found in the defined list of stages, a warning is logged, and the function returns None.
        This method also emits a STATE_CHANGE event.

        :param stage_name: The name of the stage to start.
        :return: A dictionary containing the stage index and title, or None if the stage name is invalid.
        """
        # Find stage index
        try:
            stage_index = self.stages.index(stage_name)
        except ValueError:
            self.logger.warning(f"Unknown stage: {stage_name}")
            return None
            
        # Update current stage
        self.current_stage = stage_index + 1
        
        # Add activity
        self.add_activity(
            f"Stage {self.current_stage} Started",
            f"Beginning {stage_name}"
        )
        
        # Mark previous stage as complete if applicable
        if stage_index > 0:
            self.stage_progress[self.stages[stage_index - 1]] = 100
            
        # Emit event if event system is available
        if self.event_system:
            self.event_system.emit(
                EventType.STATE_CHANGE,
                f"Advanced to stage {self.current_stage}: {stage_name}",
                source=self.process_name,
                data={
                    "stage": self.current_stage,
                    "title": stage_name
                }
            )
            
        return {
            "stage": self.current_stage,
            "title": stage_name
        }

    def advance_stage(self) -> Optional[Dict[str, Any]]:
        """
        Advances to the next stage in the predefined sequence of stages.  If there are no more
        stages, the function returns None. This method also emits a STATE_CHANGE event.

        :return: A dictionary containing the stage index and title, or None if there are no more stages.
        """
        if self.current_stage < len(self.stages):
            # Mark previous stage as complete
            if self.current_stage > 0:
                self.stage_progress[self.stages[self.current_stage - 1]] = 100
            
            self.current_stage += 1
            stage_name = self.stages[self.current_stage - 1]
            
            self.add_activity(
                f"Stage {self.current_stage} Started",
                f"Beginning {stage_name}"
            )
            
            # Emit event if event system is available
            if self.event_system:
                self.event_system.emit(
                    EventType.STATE_CHANGE,
                    f"Advanced to stage {self.current_stage}: {stage_name}",
                    source=self.process_name,
                    data={
                        "stage": self.current_stage,
                        "title": stage_name
                    }
                )
            
            return {
                "stage": self.current_stage,
                "title": stage_name
            }
        return None

    def update_stage_progress(self, percentage: float) -> None:
        """
        Updates the progress percentage for the current stage and emits a PROGRESS event.

        :param percentage: The new progress percentage for the current stage (0-100).
        """
        if 0 <= self.current_stage < len(self.stages):
            stage_name = self.stages[self.current_stage - 1]
            self.stage_progress[stage_name] = min(percentage, 100)
            
            # Emit event if event system is available
            if self.event_system:
                self.event_system.emit(
                    EventType.PROGRESS,
                    f"Stage {self.current_stage} ({stage_name}) progress: {percentage:.1f}%",
                    source=self.process_name,
                    data={
                        "stage": self.current_stage,
                        "stage_name": stage_name,
                        "percentage": percentage
                    }
                )
        
    def start_post_processing(self) -> None:
        """
        Indicates the start of post-processing activities. Sets the `analysis_complete` flag to True
        and the `post_processing` flag to True.  Logs an activity indicating the start of post-processing.
        """
        self.analysis_complete = True
        self.post_processing = True
        self.add_activity(
            "Post-Processing",
            "Preparing final results and formatting output..."
        )
        
    def complete_processing(self) -> None:
        """
        Indicates the completion of all processing, including post-processing. Sets the
        `post_processing` flag to False and logs an activity indicating completion.
        """
        self.post_processing = False
        self.add_activity(
            "Processing Complete",
            "Analysis and formatting finished"
        )
        
    def get_status(self) -> Dict[str, Any]:
        """
        Retrieves the current status of the monitored process.

        :return: A dictionary containing the current stage, total number of stages, the last 5 activities,
                 the current stage name, progress per stage, analysis completion status, and post-processing status.
        """
        return {
            "current_stage": self.current_stage,
            "total_stages": len(self.stages),
            "activities": self.activities[-5:],  # Return last 5 activities
            "current_stage_name": self.stages[self.current_stage - 1] if self.current_stage > 0 else "",
            "stage_progress": self.stage_progress,
            "analysis_complete": self.analysis_complete,
            "post_processing": self.post_processing
        }

    def start_async_task(self, task_name: str, task_description: str) -> str:
        """
        Starts tracking an asynchronous task and returns a task_id to be used for updating progress.
        
        :param task_name: The name of the asynchronous task
        :param task_description: A description of the task
        :return: A unique task_id for updating this task's progress
        """
        task_id = f"{int(time.time())}-{uuid.uuid4().hex[:8]}"
        
        self.add_activity(
            f"Starting async task: {task_name}", 
            f"{task_description} (ID: {task_id})"
        )
        
        # Store task in the current stage
        if not hasattr(self, 'async_tasks'):
            self.async_tasks = {}
            
        self.async_tasks[task_id] = {
            "name": task_name,
            "description": task_description,
            "start_time": time.time(),
            "status": "running",
            "progress": 0,
            "stage": self.current_stage
        }
        
        # Emit detailed event if event system is available
        if self.event_system:
            self.event_system.emit(
                EventType.ASYNC_TASK,
                f"Async task started: {task_name}",
                source=self.process_name,
                data={
                    "task_id": task_id,
                    "task_name": task_name,
                    "status": "started",
                    "stage": self.current_stage
                }
            )
            
        return task_id
        
    def update_async_task(self, task_id: str, progress: float = None, status: str = None, message: str = None):
        """
        Updates the progress or status of an asynchronous task.
        
        :param task_id: The task_id returned from start_async_task
        :param progress: Optional progress value (0-100)
        :param status: Optional status update (running, completed, error)
        :param message: Optional message to log with this update
        """
        if not hasattr(self, 'async_tasks') or task_id not in self.async_tasks:
            return
            
        task = self.async_tasks[task_id]
        
        # Update task information
        if progress is not None:
            task["progress"] = min(100, max(0, progress))
            
        if status is not None:
            task["status"] = status
            if status == "completed":
                task["end_time"] = time.time()
                
        if message:
            self.add_activity(
                f"Async update: {task['name']}", 
                f"{message} ({task['progress']:.1f}%) (ID: {task_id})"
            )
        
        # Emit detailed event if event system is available
        if self.event_system:
            self.event_system.emit(
                EventType.ASYNC_TASK,
                message or f"Async task update: {task['name']} ({task['progress']:.1f}%)",
                source=self.process_name,
                data={
                    "task_id": task_id,
                    "task_name": task["name"],
                    "progress": task["progress"],
                    "status": task["status"],
                    "stage": task["stage"]
                }
            )
            
    def complete_async_task(self, task_id: str, message: str = None, error: str = None):
        """
        Marks an asynchronous task as completed or failed.
        
        :param task_id: The task_id returned from start_async_task
        :param message: Optional success message
        :param error: Optional error message if the task failed
        """
        if not hasattr(self, 'async_tasks') or task_id not in self.async_tasks:
            return
            
        task = self.async_tasks[task_id]
        
        # Set status and end time
        task["end_time"] = time.time()
        duration = task["end_time"] - task["start_time"]
        
        if error:
            task["status"] = "error"
            task["error"] = error
            self.add_activity(
                f"Async task failed: {task['name']}", 
                f"Error: {error} (Duration: {duration:.2f}s) (ID: {task_id})"
            )
            
            # Emit error event
            if self.event_system:
                self.event_system.emit(
                    EventType.ERROR,
                    f"Async task failed: {task['name']} - {error}",
                    source=self.process_name,
                    data={
                        "task_id": task_id,
                        "task_name": task["name"],
                        "duration": duration,
                        "error": error
                    }
                )
        else:
            task["status"] = "completed"
            task["progress"] = 100
            self.add_activity(
                f"Async task completed: {task['name']}", 
                message or f"Task completed successfully (Duration: {duration:.2f}s) (ID: {task_id})"
            )
            
            # Emit completion event
            if self.event_system:
                self.event_system.emit(
                    EventType.ASYNC_TASK,
                    f"Async task completed: {task['name']}",
                    source=self.process_name,
                    data={
                        "task_id": task_id,
                        "task_name": task["name"],
                        "duration": duration,
                        "status": "completed"
                    }
                )
                
    def get_async_tasks_status(self) -> Dict[str, Dict]:
        """
        Returns the status of all tracked async tasks.
        
        :return: Dictionary of task_id -> task_status
        """
        if not hasattr(self, 'async_tasks'):
            return {}
            
        return self.async_tasks