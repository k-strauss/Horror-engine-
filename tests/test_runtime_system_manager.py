"""Tests du gestionnaire de systèmes Runtime."""
import unittest

from engine.runtime.system import RuntimeSystem
from engine.runtime.system_manager import RuntimeSystemManager


class RecordingSystem(RuntimeSystem):
    def __init__(self, name, priority, events, fail=None):
        self.name = name
        self.priority = priority
        self.events = events
        self.fail = fail

    def initialize(self, runtime):
        self.events.append(f"init:{self.name}")
        if self.fail in ("initialize", "initialize_and_shutdown"):
            raise RuntimeError(self.name)

    def start(self):
        self.events.append(f"start:{self.name}")
        if self.fail == "start":
            raise RuntimeError(self.name)

    def fixed_update(self, delta_time):
        self.events.append(f"fixed:{self.name}")

    def update(self, frame_delta):
        self.events.append(f"update:{self.name}")

    def stop(self):
        self.events.append(f"stop:{self.name}")

    def shutdown(self):
        self.events.append(f"shutdown:{self.name}")
        if self.fail in ("shutdown", "initialize_and_shutdown"):
            raise RuntimeError(f"cleanup:{self.name}")


class RuntimeSystemManagerTests(unittest.TestCase):
    def test_priority_order_and_reverse_cleanup(self):
        manager = RuntimeSystemManager()
        events = []
        manager.register(RecordingSystem("late", 20, events))
        manager.register(RecordingSystem("early", 0, events))
        manager.initialize(object())
        manager.start()
        manager.fixed_update(1 / 60)
        manager.update(1 / 60)
        manager.shutdown()
        self.assertEqual(events, [
            "init:early", "init:late", "start:early", "start:late",
            "fixed:early", "fixed:late", "update:early", "update:late",
            "stop:late", "stop:early", "shutdown:late", "shutdown:early",
        ])

    def test_initialize_failure_rolls_back_initialized_systems(self):
        manager = RuntimeSystemManager()
        events = []
        manager.register(RecordingSystem("ok", 0, events))
        manager.register(RecordingSystem("bad", 1, events, fail="initialize"))
        with self.assertRaises(RuntimeError):
            manager.initialize(object())
        self.assertEqual(events, ["init:ok", "init:bad", "shutdown:bad", "shutdown:ok"])
        self.assertFalse(manager.initialized)

    def test_start_failure_stops_started_systems_and_releases_all(self):
        manager = RuntimeSystemManager()
        events = []
        manager.register(RecordingSystem("ok", 0, events))
        manager.register(RecordingSystem("bad", 1, events, fail="start"))
        manager.initialize(object())
        with self.assertRaises(RuntimeError):
            manager.start()
        self.assertEqual(events[-4:], ["stop:bad", "stop:ok", "shutdown:bad", "shutdown:ok"])
        self.assertFalse(manager.initialized)
        self.assertFalse(manager.started)

    def test_rollback_cleanup_error_does_not_mask_initialization_error(self):
        manager = RuntimeSystemManager()
        events = []
        manager.register(RecordingSystem("broken", 0, events, fail="initialize_and_shutdown"))
        with self.assertRaisesRegex(RuntimeError, "broken"):
            manager.initialize(object())
        self.assertIn("shutdown:broken", events)
        self.assertFalse(manager.initialized)

    def test_registration_is_locked_before_first_initialize_callback(self):
        manager = RuntimeSystemManager()
        events = []
        class ReentrantSystem(RecordingSystem):
            def initialize(self, runtime):
                super().initialize(runtime)
                manager.register(RecordingSystem("late", 5, events))
        manager.register(ReentrantSystem("reentrant", 0, events))
        with self.assertRaises(RuntimeError):
            manager.initialize(object())
        self.assertEqual([item.name for item in manager.systems], ["reentrant"])
        self.assertIn("shutdown:reentrant", events)

    def test_empty_manager_locks_registration_after_initialize(self):
        manager = RuntimeSystemManager()
        manager.initialize(object())
        with self.assertRaises(RuntimeError):
            manager.register(RecordingSystem("late", 0, []))
        manager.start()
        self.assertTrue(manager.started)
        manager.shutdown()

    def test_duplicate_names_and_late_registration_are_rejected(self):
        manager = RuntimeSystemManager()
        manager.register(RecordingSystem("same", 0, []))
        with self.assertRaises(ValueError):
            manager.register(RecordingSystem("same", 1, []))
        manager.initialize(object())
        with self.assertRaises(RuntimeError):
            manager.register(RecordingSystem("late", 2, []))
        manager.shutdown()


if __name__ == "__main__":
    unittest.main()
