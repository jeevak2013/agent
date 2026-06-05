"""Unit tests for EventBus implementation."""

import pytest
import uuid
from datetime import datetime
from unittest.mock import Mock, patch

from infrastructure.event_bus import EventBus, Event, create_task_created_event


class TestEventBus:
    """Test cases for EventBus."""

    def setup_method(self):
        """Set up test fixtures."""
        self.event_bus = EventBus()
        self.handler = Mock()
        self.event = create_task_created_event("task-1", "exec-1")

    def test_subscribe(self):
        """Test subscribing a handler to an event type."""
        self.event_bus.subscribe("TestEvent", self.handler)

        assert "TestEvent" in self.event_bus._subscribers
        assert self.handler in self.event_bus._subscribers["TestEvent"]
        assert self.event_bus.get_subscribers_count("TestEvent") == 1

    def test_subscribe_duplicate(self):
        """Test subscribing the same handler twice."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.subscribe("TestEvent", self.handler)

        assert self.event_bus.get_subscribers_count("TestEvent") == 1

    def test_unsubscribe(self):
        """Test unsubscribing a handler."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.unsubscribe("TestEvent", self.handler)

        assert self.event_bus.get_subscribers_count("TestEvent") == 0

    def test_unsubscribe_nonexistent(self):
        """Test unsubscribing a non-existent handler."""
        self.event_bus.unsubscribe("TestEvent", self.handler)
        assert self.event_bus.get_subscribers_count("TestEvent") == 0

    def test_publish(self):
        """Test publishing an event."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.publish(self.event)

        self.handler.assert_called_once_with(self.event)
        assert self.event_bus.get_total_events() == 1
        assert self.event_bus.get_event_counts()["TestEvent"] == 1

    def test_publish_no_subscribers(self):
        """Test publishing an event with no subscribers."""
        self.event_bus.publish(self.event)

        assert self.event_bus.get_total_events() == 1
        assert self.event_bus.get_event_counts()["TestEvent"] == 1

    def test_publish_many(self):
        """Test publishing multiple events."""
        self.event_bus.subscribe("TestEvent", self.handler)
        events = [self.event, self.event]

        self.event_bus.publish_many(events)

        assert self.handler.call_count == 2
        assert self.event_bus.get_total_events() == 2
        assert self.event_bus.get_event_counts()["TestEvent"] == 2

    def test_handler_failure_isolation(self):
        """Test that handler failures don't break other handlers."""
        failing_handler = Mock(side_effect=Exception("Handler failed"))
        self.event_bus.subscribe("TestEvent", failing_handler)
        self.event_bus.subscribe("TestEvent", self.handler)

        self.event_bus.publish(self.event)

        # Failing handler should not prevent other handlers from running
        self.handler.assert_called_once_with(self.event)

    def test_get_event_counts(self):
        """Test getting event counts."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.publish(self.event)
        self.event_bus.publish(self.event)

        counts = self.event_bus.get_event_counts()
        assert counts["TestEvent"] == 2
        assert counts.get("OtherEvent") is None

    def test_clear_subscribers(self):
        """Test clearing subscribers."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.subscribe("OtherEvent", Mock())

        self.event_bus.clear_subscribers("TestEvent")

        assert self.event_bus.get_subscribers_count("TestEvent") == 0
        assert self.event_bus.get_subscribers_count("OtherEvent") == 1

    def test_clear_all_subscribers(self):
        """Test clearing all subscribers."""
        self.event_bus.subscribe("TestEvent", self.handler)
        self.event_bus.subscribe("OtherEvent", Mock())

        self.event_bus.clear_subscribers()

        assert self.event_bus.get_subscribers_count("TestEvent") == 0
        assert self.event_bus.get_subscribers_count("OtherEvent") == 0

    def test_event_factory_functions(self):
        """Test event factory functions."""
        task_id = str(uuid.uuid4())
        execution_id = str(uuid.uuid4())

        created_event = create_task_created_event(task_id, execution_id)

        assert created_event.event_type == "TaskCreatedEvent"
        assert created_event.task_id == task_id
        assert created_event.execution_id == execution_id
        assert created_event.event_id is not None
        assert created_event.timestamp is not None

    def test_event_timestamps(self):
        """Test that event timestamps are set correctly."""
        before_publish = datetime.utcnow()
        self.event_bus.publish(self.event)
        after_publish = datetime.utcnow()

        assert before_publish <= self.event.timestamp <= after_publish

    def test_event_payload(self):
        """Test event payload structure."""
        custom_payload = {"key": "value", "number": 42}
        custom_event = Event(
            event_id=str(uuid.uuid4()),
            event_type="CustomEvent",
            timestamp=datetime.utcnow(),
            task_id="task-1",
            execution_id="exec-1",
            payload=custom_payload,
        )

        assert custom_event.payload == custom_payload

    def test_event_metadata(self):
        """Test event metadata structure."""
        custom_metadata = {"source": "test", "version": "1.0"}
        custom_event = Event(
            event_id=str(uuid.uuid4()),
            event_type="CustomEvent",
            timestamp=datetime.utcnow(),
            task_id="task-1",
            execution_id="exec-1",
            metadata=custom_metadata,
        )

        assert custom_event.metadata == custom_metadata

    def test_event_bus_initialization(self):
        """Test EventBus initialization."""
        assert self.event_bus._subscribers == {}
        assert self.event_bus._event_counts == {}
        assert self.event_bus._total_events == 0

    def test_event_counts_persistence(self):
        """Test that event counts persist across multiple publishes."""
        self.event_bus.subscribe("TestEvent", self.handler)

        for _ in range(3):
            self.event_bus.publish(self.event)

        assert self.event_bus.get_event_counts()["TestEvent"] == 3
        assert self.event_bus.get_total_events() == 3
