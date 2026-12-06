"""PyOpenGL doit accepter les array.array utilisés par le renderer."""
import unittest
from array import array

import engine.renderer  # noqa: F401
from OpenGL.arrays import ArrayDatatype


class GLArrayHandlerTests(unittest.TestCase):
    def test_float_and_index_arrays_are_accepted(self):
        floats = ArrayDatatype.asArray(array("f", [1.0, 2.0, 3.0]))
        self.assertEqual(ArrayDatatype.arrayByteCount(floats), 12)
        indices = ArrayDatatype.asArray(array("I", [0, 1, 2, 3]))
        self.assertEqual(ArrayDatatype.arraySize(indices), 4)


if __name__ == "__main__":
    unittest.main()
