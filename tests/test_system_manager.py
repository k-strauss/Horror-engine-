"""Tests unitaires du gestionnaire de systèmes."""

import unittest

from engine.core.system import EngineSystem
from engine.core.system_manager import SystemManager


class RecordingSystem(EngineSystem):
    def __init__(self, name, priority, log):
        self.name = name
        self.priority = priority
        self.log = log

    def initialize(self, engine): self.log.append(f"init:{self.name}")
    def handle_event(self, event): self.log.append(f"event:{self.name}")
    def update(self, delta_time): self.log.append(f"update:{self.name}")
    def render(self): self.log.append(f"render:{self.name}")
    def shutdown(self): self.log.append(f"stop:{self.name}")


class SystemManagerTests(unittest.TestCase):
    def test_systems_follow_priority_and_reverse_shutdown(self):
        log = []
        manager = SystemManager()
        manager.register(RecordingSystem("second", 20, log))
        manager.register(RecordingSystem("first", 10, log))
        manager.initialize(object())
        manager.update(0.016)
        manager.shutdown()
        self.assertEqual(log, [
            "init:first", "init:second", "update:first", "update:second",
            "stop:second", "stop:first",
        ])

    def test_event_and_render_are_dispatched(self):
        log = []
        manager = SystemManager()
        manager.register(RecordingSystem("render-test", 0, log))
        manager.initialize(object())
        manager.dispatch_event("click")
        manager.render()
        self.assertEqual(log, ["init:render-test", "event:render-test", "render:render-test"])

    def test_duplicate_names_are_rejected(self):
        manager = SystemManager()
        manager.register(RecordingSystem("same", 0, []))
        with self.assertRaises(ValueError):
            manager.register(RecordingSystem("same", 1, []))

    def test_cannot_register_after_start(self):
        manager = SystemManager()
        manager.initialize(object())
        with self.assertRaises(RuntimeError):
            manager.register(RecordingSystem("late", 0, []))
        manager.shutdown()

    def test_cannot_register_during_initialization(self):
        manager = SystemManager()

        class RegisteringSystem(RecordingSystem):
            def initialize(self, engine):
                super().initialize(engine)
                manager.register(RecordingSystem("late", 10, []))

        manager.register(RegisteringSystem("registering", 0, []))
        with self.assertRaises(RuntimeError):
            manager.initialize(object())
        self.assertFalse(manager.started)

    def test_failed_initialization_rolls_back_previous_systems(self):
        log = []
        manager = SystemManager()
        manager.register(RecordingSystem("first", 0, log))

        class BrokenSystem(RecordingSystem):
            def initialize(self, engine):
                raise RuntimeError("test failure")

        manager.register(BrokenSystem("broken", 1, log))
        with self.assertRaises(RuntimeError):
            manager.initialize(object())
        self.assertEqual(log, ["init:first", "stop:first"])
        self.assertFalse(manager.started)


if __name__ == "__main__":
    unittest.main()
