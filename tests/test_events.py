"""Tests unitaires du bus d'événements."""

import unittest

from engine.core.events import EventBus


class EventBusTests(unittest.TestCase):
    def test_subscribe_and_emit(self):
        bus = EventBus()
        received = []
        bus.subscribe("scene.loaded", received.append)
        self.assertEqual(bus.emit("scene.loaded", {"name": "test"}), 1)
        self.assertEqual(received, [{"name": "test"}])

    def test_duplicate_subscription_is_ignored(self):
        bus = EventBus()
        received = []
        bus.subscribe("tick", received.append)
        bus.subscribe("tick", received.append)
        bus.emit("tick", 1)
        self.assertEqual(received, [1])

    def test_unsubscribe(self):
        bus = EventBus()
        callback = lambda value: None
        bus.subscribe("tick", callback)
        self.assertTrue(bus.unsubscribe("tick", callback))
        self.assertFalse(bus.unsubscribe("tick", callback))

    def test_invalid_event_name_is_rejected(self):
        with self.assertRaises(ValueError):
            EventBus().subscribe("", lambda value: None)


if __name__ == "__main__":
    unittest.main()
