"""Optional adapter for the C++ navigation extension.

The Python engine remains fully functional when the extension is not compiled.
The native implementation is selected automatically when _horror_native exists.
"""
from __future__ import annotations

try:
    import _horror_native as _native
except ImportError:  # Native acceleration is deliberately optional.
    _native = None


def available() -> bool:
    """Return whether the compiled C++ acceleration module is importable."""
    return _native is not None


def find_path(width, depth, blocked, start, goal):
    """Return a path as (x, z) cells, or None when native code is unavailable."""
    if _native is None:
        return None
    return _native.find_path(
        int(width), int(depth), list(blocked), tuple(start), tuple(goal),
        allow_diagonal=False, prevent_corner_cutting=True,
    )
