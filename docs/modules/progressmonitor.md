# progressmonitor

**Path:** `services/utils/progressmonitor.py`

## Overview

This module provides functionality for monitoring and reporting on task progress.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: ProgressMonitor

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



## Functions

### Function: `__init__(self, stages: List[str] = None, process_name: str = "Analysis", event_system: EventSystem = None)`

Initializes the ProgressMonitor.

        :param stages: A list of strings defining the names of the stages in the process.  Defaults to a standard set of analysis stages if not provided.
        :param process_name: A descriptive name for the process being monitored (e.g., "Financial Analysis"). Defaults to "Analysis".
        :param event_system: The `EventSystem` instance to use for publishing progress events.  If None, events will not be published.

### Function: `update_async_task(self, task_id: str, progress: float = None, status: str = None, message: str = None)`

Updates the progress or status of an asynchronous task.
        
        :param task_id: The task_id returned from start_async_task
        :param progress: Optional progress value (0-100)
        :param status: Optional status update (running, completed, error)
        :param message: Optional message to log with this update

### Function: `complete_async_task(self, task_id: str, message: str = None, error: str = None)`

Marks an asynchronous task as completed or failed.
        
        :param task_id: The task_id returned from start_async_task
        :param message: Optional success message
        :param error: Optional error message if the task failed



## Dependencies

This module depends on the following:

- Core system modules
- External libraries

## Usage Examples

```python
# Example usage of this module
# (These examples can be manually added later)
```

---

Generated at: 2025-03-10 08:49:59
