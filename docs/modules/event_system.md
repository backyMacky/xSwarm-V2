# event_system

**Path:** `services/utils/event_system.py`

## Overview

This module provides functionality for managing system-wide events and notifications.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: EventType

Enumeration of all supported event types.  These types define the vocabulary for events
    within the system.

    :cvar INFO: Informational message (level=INFO).  General information about system operation.
    :cvar WARNING: Potential issue (level=WARNING).  Indicates a condition that might require attention but doesn't prevent continued operation.
    :cvar ERROR: Critical failure (level=ERROR).  Indicates a serious problem that likely prevents a component or operation from functioning correctly.
    :cvar DEBUG: Debugging information (level=DEBUG).  Detailed information useful for diagnosing problems.
    :cvar PROGRESS: Progress update notification.  Indicates the progress of a long-running operation.
    :cvar STATE_CHANGE: System state transition.  Indicates a change in the state of a component or the overall system.
    :cvar ANALYSIS_START: Analysis process started.  Signals the beginning of an analysis process.
    :cvar ANALYSIS_COMPLETE: Analysis process completed. Signals the completion of an analysis process.
    :cvar AGENT_MESSAGE: Inter-agent communication.  Used for messages exchanged between agents.
    :cvar CACHE_HIT: Cache system hit.  Indicates that requested data was found in the cache.
    :cvar CACHE_MISS: Cache system miss.  Indicates that requested data was not found in the cache.
    :cvar WEB_REQUEST: External web request.  Indicates that an external web request was made.
    :cvar DOCUMENT_PROCESSED: Document processing completed.  Indicates that a document has been processed.
    :cvar ASYNC_TASK: Asynchronous task event. Used for tracking the lifecycle of async operations.

**Inherits from:** Enum

### Class: Event

Represents a system event with metadata.  Each event is a record of a specific occurrence
    within the system.

    :ivar event_type: The type of the event (from the `EventType` enum).
    :ivar message: A human-readable message describing the event.
    :ivar source: The component that generated the event (optional).
    :ivar data: Arbitrary data associated with the event (optional).
    :ivar timestamp: The time the event occurred.
    :ivar event_id: A unique identifier for the event.

### Class: EventSystem

Central event system that manages event publication and subscription.  It acts as a
    message bus for the entire system.

    Implements the Singleton pattern to ensure a single instance throughout the application.  This
    is important to avoid multiple, uncoordinated event systems.

    :ivar subscribers: A dictionary mapping `EventType` enums to dictionaries of subscription IDs and callback functions.
    :ivar event_history: A list of recent `Event` objects.
    :ivar max_history: The maximum number of events to keep in the in-memory history.
    :ivar logger: A logger for recording events and errors.
    :ivar log_file_path: The path to the log file.
    :ivar session_id: A unique identifier for the current session.
    :ivar session_start_time: The time the session started.

### Class: ProgressTracker

Tracks progress of multi-stage processes, integrated with the event system.  This class
    provides a way to monitor the progress of long-running operations and report updates
    through the `EventSystem`.

    :ivar event_system: The `EventSystem` instance to use for publishing progress updates.
    :ivar process_name: The name of the process being tracked.
    :ivar stages: A list of stage names for the process.
    :ivar current_stage: The index of the current stage (0-based).
    :ivar stage_progress: A dictionary mapping stage names to their completion percentage (0-100).
    :ivar activities: A list of activity records (dictionaries) for the process.
    :ivar analysis_complete: A boolean indicating whether the analysis phase is complete.
    :ivar post_processing: A boolean indicating whether post-processing is in progress.



## Functions

### Function: `__init__(self,
                 event_type: EventType,
                 message: str,
                 source: str = None,
                 data: Any = None,
                 timestamp: datetime = None)`

Initialize a new event.

        Args:
            event_type (EventType): The type of event.
            message (str): The event message.
            source (str, optional): Component that generated the event. Defaults to None.
            data (Any, optional): Additional event data. Defaults to None.
            timestamp (datetime, optional): Event timestamp (defaults to now). Defaults to None.

### Function: `__new__(cls)`

The __new__ function provides specific functionality.

### Function: `_initialize(self)`

Initialize event system components.

### Function: `publish(self, event: Event)`

Publish an event to all subscribers.  This triggers the callback functions of all
        subscribers registered for the event's type.  The event is also added to the
        event history and logged to a file.

        Args:
            event (Event): The event to publish.

### Function: `emit(self, event_type: EventType, message: str, source: str = None, data: Any = None)`

Create and publish an event.  This is a convenience method that combines the creation
        of an `Event` object with its publication.

        Args:
            event_type (EventType): The type of event.
            message (str): The event message.
            source (str, optional): Component that generated the event. Defaults to None.
            data (Any, optional): Additional event data. Defaults to None.

### Function: `__init__(self,
                stages: List[str] = None,
                process_name: str = "Analysis",
                event_system: Optional[EventSystem] = None)`

Initialize progress tracker.

        Args:
            stages (List[str], optional): List of stage names. Defaults to ["Initializing", "Processing", "Finalizing"].
            process_name (str, optional): Name of the process being tracked. Defaults to "Analysis".
            event_system (EventSystem, optional): Event system to use. Defaults to the global `EventSystem` instance.

### Function: `update_stage_progress(self, percentage: float)`

Update progress for the current stage.  Ensures that the percentage is within the
        valid range (0-100) and emits a `PROGRESS` event.

        Args:
            percentage (float): Percentage complete (0-100).

### Function: `complete_all_stages(self)`

Mark all stages as complete.  Sets the progress of all stages to 100%, updates
        `current_stage` to the final value, sets `analysis_complete` to True, and emits
        an `ANALYSIS_COMPLETE` event.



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

Generated at: 2025-03-11 06:26:32
