"""Tests du traitement d'écho PCM 16 bits."""
from array import array
import unittest

from engine.audio.dsp import apply_echo_pcm16


class AudioDspTests(unittest.TestCase):
    def test_echo_extends_audio_and_adds_delayed_repetitions(self):
        source = array("h", [10000] + [0] * 99).tobytes()
        result = array("h")
        result.frombytes(apply_echo_pcm16(source, 1, 1000, 40, 0.5, repeats=2))
        self.assertEqual(len(result), 180)
        self.assertEqual(result[0], 10000)
        self.assertEqual(result[40], 5000)
        self.assertEqual(result[80], 2500)

    def test_stereo_channels_remain_interleaved(self):
        source = array("h", [1000, -1000] * 50).tobytes()
        result = apply_echo_pcm16(source, 2, 1000, 50, 0.25, repeats=1)
        self.assertEqual(len(result) % 4, 0)
        self.assertGreater(len(result), len(source))

    def test_invalid_pcm_settings_are_rejected(self):
        for args in ((b"abc", 1, 1000, 100, 0.5, 2),
                     (b"\x00\x00", 3, 1000, 100, 0.5, 2),
                     (b"\x00\x00", 1, 1000, 10, 0.5, 2),
                     (b"\x00\x00", 1, 1000, 100, 0.9, 2)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                apply_echo_pcm16(*args)


if __name__ == "__main__":
    unittest.main()
