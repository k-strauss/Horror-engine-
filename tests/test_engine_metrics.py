"""Tests du collecteur de métriques moteur."""
import unittest

from engine.core.metrics import EngineMetrics


class EngineMetricsTests(unittest.TestCase):
    def test_records_bounded_samples_and_percentiles(self):
        metrics = EngineMetrics(capacity=3)
        for value in (1, 2, 3, 4):
            metrics.record("frame_ms", value)
        frame = metrics.snapshot()["frame_ms"]
        self.assertEqual(frame["samples"], 3)
        self.assertEqual(frame["average"], 3.0)
        self.assertEqual(frame["max"], 4.0)

    def test_counters_and_gauges(self):
        metrics = EngineMetrics()
        metrics.increment("draw_calls", 4)
        metrics.increment("draw_calls")
        metrics.set_gauge("entities", 12)
        snapshot = metrics.snapshot()
        self.assertEqual(snapshot["counters"]["draw_calls"], 5)
        self.assertEqual(snapshot["gauges"]["entities"], 12.0)

    def test_invalid_measurements_are_rejected(self):
        metrics = EngineMetrics()
        with self.assertRaises(ValueError):
            metrics.record("frame_ms", float("nan"))
        with self.assertRaises(ValueError):
            metrics.set_gauge("entities", -1)
        with self.assertRaises(KeyError):
            metrics.record("unknown", 1)


if __name__ == "__main__":
    unittest.main()
