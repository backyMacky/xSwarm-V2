"""
Unified Event System for xSwarm-V2

This module implements a publisher-subscriber event system with integrated logging and progress tracking.  It's
designed for use in distributed systems where components need to communicate asynchronously and track the
progress of long-running operations. The system is built around a central `EventSystem` that manages
the publication of and subscription to events.

**Key Features:**

*   **Publisher-Subscriber Model:**  Components can publish events to the system without needing to know
    which other components (if any) are interested in those events.  Components can subscribe to specific
    event types and receive notifications when those events occur. This decouples components and promotes
    loose coupling.
*   **Event History and Logging:** The system maintains a history of events, allowing for auditing and
    debugging.  Events are also logged to a file for persistent storage and later analysis.
*   **Progress Tracking:** The `ProgressTracker` class provides a way to monitor the progress of multi-stage
    processes. It integrates with the `EventSystem` to emit progress updates as events.
*   **Type Hinting and Documentation:**  The code is fully type-hinted and includes comprehensive docstrings
    for automatic documentation generation.
* **Singleton EventSystem:** The `EventSystem` uses the Singleton pattern to ensure that there is only one instance in an application.

**Business Logic:**

The event system facilitates several key business processes:

1.  **Asynchronous Communication:** Enables different parts of the system (e.g., agents, services) to
    communicate without direct dependencies.  For example, an agent can publish an `AGENT_MESSAGE` event
    when it needs assistance, and other agents can subscribe to this event type to offer help.
2.  **Process Monitoring:** Allows tracking the progress of complex, multi-stage operations.  This is
    crucial for providing feedback to users and for monitoring the health of the system. The
    `ProgressTracker` class is specifically designed for this purpose.
3.  **Auditing and Debugging:** The event history and log files provide a record of system activity,
    which can be used to diagnose problems, understand system behavior, and ensure compliance with
    auditing requirements.
4.  **State Management:** The `STATE_CHANGE` event type can be used to track and react to changes in
    the state of the system or its components.
5.  **Cache Management:** `CACHE_HIT` and `CACHE_MISS` events provide insights into cache performance and
    can be used to optimize caching strategies.
6.  **Resource Monitoring:** Events like `WEB_REQUEST` can be used to track external resource usage.

**Ontology:**

*   **Event:** A discrete occurrence within the system.  Events are typed (see `EventType`) and contain
    a message, a source, optional data, and a timestamp.
*   **EventType:** An enumeration of all possible event types.  This provides a controlled vocabulary for
    events, making it easier to manage subscriptions and filter events.
*   **Subscriber:** A component that registers interest in a particular `EventType`. Subscribers provide
    a callback function that is executed when an event of the subscribed type is published.
*   **Publisher:** A component that generates and publishes events to the `EventSystem`.
*   **Event History:** A record of past events, stored in memory (up to a configurable limit) and in a log file.
*   **ProgressTracker:** A component that monitors the progress of a multi-stage process and publishes
    progress updates as events.
*   **Stage:** A discrete step within a multi-stage process.
*   **Activity:** A specific action or task performed within a stage.
*   **Session:** A period of activity, identified by a unique session ID.

.. note:: All public classes and methods include Sphinx-compatible docstrings for API documentation.

Example documentation structure:

    >>> import event_system
    >>> help(event_system.EventSystem)
    >>> help(event_system.ProgressTracker)
"""

import logging
import os
import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable, Set
from enum import Enum
import sys


class EventType(Enum):
    """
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
    """
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    DEBUG = "debug"
    PROGRESS = "progress"
    STATE_CHANGE = "state_change"
    ANALYSIS_START = "analysis_start"
    ANALYSIS_COMPLETE = "analysis_complete"
    AGENT_MESSAGE = "agent_message"
    CACHE_HIT = "cache_hit"
    CACHE_MISS = "cache_miss"
    WEB_REQUEST = "web_request"
    DOCUMENT_PROCESSED = "document_processed"
    ASYNC_TASK = "async_task"


class Event:
    """
    Represents a system event with metadata.  Each event is a record of a specific occurrence
    within the system.

    :ivar event_type: The type of the event (from the `EventType` enum).
    :ivar message: A human-readable message describing the event.
    :ivar source: The component that generated the event (optional).
    :ivar data: Arbitrary data associated with the event (optional).
    :ivar timestamp: The time the event occurred.
    :ivar event_id: A unique identifier for the event.
    """

    def __init__(self,
                 event_type: EventType,
                 message: str,
                 source: str = None,
                 data: Any = None,
                 timestamp: datetime = None):
        """
        Initialize a new event.

        Args:
            event_type (EventType): The type of event.
            message (str): The event message.
            source (str, optional): Component that generated the event. Defaults to None.
            data (Any, optional): Additional event data. Defaults to None.
            timestamp (datetime, optional): Event timestamp (defaults to now). Defaults to None.
        """
        self.event_type = event_type
        self.message = message
        self.source = source
        self.data = data
        self.timestamp = timestamp or datetime.now()
        self.event_id = f"{int(time.time())}-{os.urandom(4).hex()}"

    def to_dict(self) -> Dict:
        """
        Convert event to dictionary for serialization.  This is used for saving events to
        JSON and for potentially transmitting events over a network.

        Returns:
            Dict: A dictionary representation of the event.
        """
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "message": self.message,
            "source": self.source,
            "data": self.data,
            "timestamp": self.timestamp.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Event':
        """
        Create an event from a dictionary. This is the inverse of `to_dict`, used for
        loading events from JSON or other serialized formats.

        Args:
            data (Dict): A dictionary representation of an event.

        Returns:
            Event: The reconstructed `Event` object.
        """
        return cls(
            event_type=EventType(data.get("event_type")),
            message=data.get("message"),
            source=data.get("source"),
            data=data.get("data"),
            timestamp=datetime.fromisoformat(data.get("timestamp"))
        )


class EventSystem:
    """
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
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EventSystem, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize event system components."""
        self.subscribers: Dict[EventType, Dict[str, Callable[[Event], None]]] = {}
        self.event_history: List[Event] = []
        self.max_history = 10000  # Maximum number of events to keep in memory
        self.logger = logging.getLogger(__name__)
        
        # Prevent propagation to root logger to avoid duplicate logs
        self.logger.propagate = False

        # Configure file logging
        self.log_file_path = self._generate_log_filename()
        file_handler = logging.FileHandler(self.log_file_path, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(file_handler)

        # Configure console logging with UTF-8 encoding
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(console_handler)

        # Track session metadata
        self.session_id = os.urandom(8).hex()
        self.session_start_time = datetime.now()

    def _generate_log_filename(self) -> str:
        """Generate a unique log filename based on the current timestamp.  Log files are
        stored in a "logs" directory relative to the project root.

        Returns:
            str: The full path to the log file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                              "logs")

        # Create logs directory if it doesn't exist
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

        return os.path.join(log_dir, f"xswarm_{timestamp}.log")

    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> str:
        """
        Subscribe to events of a specific type.  When an event of the specified type is
        published, the provided callback function will be executed.

        Args:
            event_type (EventType): The event type to subscribe to.
            callback (Callable[[Event], None]): Function to call when event occurs.  The
                function should accept a single argument: the `Event` object.

        Returns:
            str: Subscription ID.  This ID can be used to unsubscribe later.
        """
        if event_type not in self.subscribers:
            self.subscribers[event_type] = {}

        subscription_id = os.urandom(8).hex()
        self.subscribers[event_type][subscription_id] = callback
        return subscription_id

    def unsubscribe(self, event_type: EventType, subscription_id: str) -> bool:
        """
        Unsubscribe from events.  This removes the subscription identified by the given
        `subscription_id`.

        Args:
            event_type (EventType): The event type to unsubscribe from.
            subscription_id (str): The subscription ID to remove.

        Returns:
            bool: True if unsubscription was successful, False otherwise.
        """
        if event_type in self.subscribers and subscription_id in self.subscribers[event_type]:
            del self.subscribers[event_type][subscription_id]
            return True
        return False

    def publish(self, event: Event):
        """
        Publish an event to all subscribers.  This triggers the callback functions of all
        subscribers registered for the event's type.  The event is also added to the
        event history and logged to a file.

        Args:
            event (Event): The event to publish.
        """
        # Add a small delay to ensure all responses are processed before logging
        time.sleep(0.1)
        
        # Add to history
        self.event_history.append(event)
        if len(self.event_history) > self.max_history:
            self.event_history = self.event_history[-self.max_history:]

        # Log to file
        log_method = getattr(self.logger, event.event_type.value, self.logger.info)
        log_method(f"{event.source or 'system'}: {event.message}")

        # Call subscribers
        if event.event_type in self.subscribers:
            for callback in self.subscribers[event.event_type].values():
                try:
                    callback(event)
                except Exception as e:
                    self.logger.error(f"Error in event subscriber: {str(e)}")

    def emit(self, event_type: EventType, message: str, source: str = None, data: Any = None):
        """
        Create and publish an event.  This is a convenience method that combines the creation
        of an `Event` object with its publication.

        Args:
            event_type (EventType): The type of event.
            message (str): The event message.
            source (str, optional): Component that generated the event. Defaults to None.
            data (Any, optional): Additional event data. Defaults to None.
        """
        event = Event(event_type, message, source, data)
        self.publish(event)

    def get_events(self,
                  event_types: List[EventType] = None,
                  source: str = None,
                  limit: int = 100) -> List[Event]:
        """
        Get filtered events from history.  This allows retrieval of events based on type,
        source, and a limit on the number of events returned.

        Args:
            event_types (List[EventType], optional): Types of events to filter by. Defaults to None (all types).
            source (str, optional): Source of events to filter by. Defaults to None (all sources).
            limit (int, optional): Maximum number of events to return. Defaults to 100.

        Returns:
            List[Event]: Filtered events.
        """
        filtered = self.event_history

        if event_types:
            filtered = [e for e in filtered if e.event_type in event_types]

        if source:
            filtered = [e for e in filtered if e.source == source]

        return filtered[-limit:]

    def save_events(self, file_path: str = None) -> str:
        """
        Save events to a JSON file.  This provides a way to persist the event history for
        later analysis or auditing.

        Args:
            file_path (str, optional): Path to save the events.  If None, a default path
                in the "logs" directory will be used. Defaults to None.

        Returns:
            str: Path to the saved file.
        """
        if not file_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                  "logs")
            file_path = os.path.join(log_dir, f"events_{timestamp}.json")

        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump([e.to_dict() for e in self.event_history], f, indent=2)

        return file_path


class ProgressTracker:
    """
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
    """

    def __init__(self,
                stages: List[str] = None,
                process_name: str = "Analysis",
                event_system: Optional[EventSystem] = None):
        """
        Initialize progress tracker.

        Args:
            stages (List[str], optional): List of stage names. Defaults to ["Initializing", "Processing", "Finalizing"].
            process_name (str, optional): Name of the process being tracked. Defaults to "Analysis".
            event_system (EventSystem, optional): Event system to use. Defaults to the global `EventSystem` instance.
        """
        self.event_system = event_system or EventSystem()
        self.process_name = process_name
        self.stages = stages or ["Initializing", "Processing", "Finalizing"]
        self.current_stage = 0
        self.stage_progress: Dict[str, float] = {stage: 0 for stage in self.stages}
        self.activities: List[Dict] = []
        self.analysis_complete = False
        self.post_processing = False

    def add_activity(self, title: str, description: str) -> Dict:
        """
        Add a new activity to the log.  Activities are specific actions or tasks performed
        within a stage.  An activity record is created and an event is emitted.

        Args:
            title (str): Activity title.
            description (str): Activity description.

        Returns:
            dict: The created activity record.
        """
        timestamp = datetime.now().isoformat()
        activity = {
            "timestamp": timestamp,
            "title": title,
            "description": description,
            "stage": self.current_stage
        }
        self.activities.append(activity)

        # Emit event
        self.event_system.emit(
            EventType.PROGRESS,
            f"{title}: {description}",
            source=self.process_name,
            data={"activity": activity}
        )

        return activity

    def advance_stage(self) -> Optional[Dict]:
        """
        Advance to the next stage.  Marks the previous stage as complete (100% progress),
        updates the `current_stage`, and emits a `STATE_CHANGE` event.

        Returns:
            dict: Current stage information (stage number and title) or None if all stages are complete.
        """
        if self.current_stage < len(self.stages):
            # Mark previous stage as complete
            if self.current_stage > 0:
                self.stage_progress[self.stages[self.current_stage - 1]] = 100

            self.current_stage += 1
            stage_info = {
                "stage": self.current_stage,
                "title": self.stages[self.current_stage - 1]
            }

            # Add activity and emit event
            self.add_activity(
                f"Stage {self.current_stage} Started",
                f"Beginning {self.stages[self.current_stage - 1]}"
            )

            self.event_system.emit(
                EventType.STATE_CHANGE,
                f"Advanced to stage {self.current_stage}: {self.stages[self.current_stage - 1]}",
                source=self.process_name,
                data=stage_info
            )

            return stage_info
        return None

    def update_stage_progress(self, percentage: float):
        """
        Update progress for the current stage.  Ensures that the percentage is within the
        valid range (0-100) and emits a `PROGRESS` event.

        Args:
            percentage (float): Percentage complete (0-100).
        """
        if 0 <= self.current_stage < len(self.stages):
            stage_name = self.stages[self.current_stage]
            self.stage_progress[stage_name] = min(percentage, 100)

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

    def complete_all_stages(self):
        """
        Mark all stages as complete.  Sets the progress of all stages to 100%, updates
        `current_stage` to the final value, sets `analysis_complete` to True, and emits
        an `ANALYSIS_COMPLETE` event.
        """
        for stage in self.stages:
            self.stage_progress[stage] = 100

        self.current_stage = len(self.stages)
        self.analysis_complete = True

        self.event_system.emit(
            EventType.ANALYSIS_COMPLETE,
            f"All stages of {self.process_name} completed",
            source=self.process_name
        )

    def get_status(self) -> Dict:
        """
        Get comprehensive current status.  Returns a dictionary containing information about
        the current stage, total stages, recent activities, stage progress, overall progress,
        and flags for analysis completion and post-processing status.

        Returns:
            dict: Current progress status.
        """
        return {
            "current_stage": self.current_stage,
            "total_stages": len(self.stages),
            "activities": self.activities[-5:],  # Return last 5 activities
            "current_stage_name": self.stages[self.current_stage - 1] if self.current_stage > 0 else "",
            "stage_progress": self.stage_progress,
            "analysis_complete": self.analysis_complete,
            "post_processing": self.post_processing,
            "overall_progress": sum(self.stage_progress.values()) / len(self.stages)
        }