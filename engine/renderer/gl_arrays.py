"""Permet à PyOpenGL d'accepter directement les array.array de la bibliothèque standard.

PyOpenGL ne fournit aucun gestionnaire pour array.array : chaque tableau est
converti en tableau ctypes partageant la même mémoire, puis délégué au
gestionnaire ctypes intégré.
"""

from __future__ import annotations

import ctypes
from array import array

from OpenGL.arrays.ctypesarrays import CtypesArrayHandler

_CTYPES = {
    "b": ctypes.c_byte, "B": ctypes.c_ubyte, "h": ctypes.c_short, "H": ctypes.c_ushort,
    "i": ctypes.c_int, "I": ctypes.c_uint, "l": ctypes.c_long, "L": ctypes.c_ulong,
    "q": ctypes.c_longlong, "Q": ctypes.c_ulonglong, "f": ctypes.c_float, "d": ctypes.c_double,
}


def as_ctypes(value: array):
    """Vue ctypes (sans copie) d'un array.array ; les tableaux vides sont copiés."""
    ctype = _CTYPES[value.typecode]
    if not len(value):
        return (ctype * 0)()
    return (ctype * len(value)).from_buffer(value)


class StdArrayHandler(CtypesArrayHandler):
    """Gestionnaire PyOpenGL pour array.array basé sur les tableaux ctypes."""

    HANDLED_TYPES = (array,)
    isOutput = False

    @classmethod
    def from_param(cls, value, typeCode=None):
        return super().from_param(as_ctypes(value), typeCode)

    @classmethod
    def voidDataPointer(cls, value):
        return super().voidDataPointer(as_ctypes(value))

    @classmethod
    def arrayToGLType(cls, value):
        return super().arrayToGLType(as_ctypes(value))

    @classmethod
    def arraySize(cls, value, typeCode=None):
        return len(value)

    @classmethod
    def arrayByteCount(cls, value, typeCode=None):
        return len(value) * value.itemsize

    @classmethod
    def asArray(cls, value, typeCode=None):
        return as_ctypes(value)

    @classmethod
    def unitSize(cls, value, typeCode=None):
        return 1

    @classmethod
    def dimensions(cls, value, typeCode=None):
        return (len(value),)


def register_array_handler() -> None:
    StdArrayHandler().register([array])


register_array_handler()
