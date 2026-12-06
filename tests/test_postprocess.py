"""Tests unitaires du pipeline de post-traitement HDR."""
import unittest

from engine.renderer.postprocess import PostProcessPipeline


class PostProcessPipelineTests(unittest.TestCase):
    def test_default_pipeline_is_not_allocated_before_gl_initialization(self):
        pipeline = PostProcessPipeline()
        self.assertFalse(pipeline.initialized)
        self.assertEqual(pipeline.width, 0)
        self.assertEqual(pipeline.height, 0)
        self.assertEqual(pipeline.scene_fbo, 0)
        self.assertEqual(pipeline.bloom_program, 0)

    def test_valid_bloom_and_volumetric_settings(self):
        self.assertEqual(PostProcessPipeline.validate_settings(0.85, 0.035), (0.85, 0.035))
        self.assertEqual(PostProcessPipeline.validate_settings(0.0, 0.0), (0.0, 0.0))
        self.assertEqual(PostProcessPipeline.validate_settings(5.0, 2.0), (5.0, 2.0))

    def test_invalid_bloom_and_density_are_rejected(self):
        for bloom, density in ((-0.1, 0.1), (5.1, 0.1), (float("nan"), 0.1),
                               (0.5, -0.1), (0.5, 2.1), (0.5, float("inf"))):
            with self.subTest(bloom=bloom, density=density), self.assertRaises(ValueError):
                PostProcessPipeline.validate_settings(bloom, density)


if __name__ == "__main__":
    unittest.main()
