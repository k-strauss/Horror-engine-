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


def find_path(width, depth, blocked, start, goal, costs=None,
              allow_diagonal=False, prevent_corner_cutting=True,
              diagonal_cost=1.41421356237):
    """Return native cell coordinates, or None when the extension is unavailable."""
    if _native is None:
        return None
    return _native.find_path(
        int(width), int(depth), list(blocked),
        [(x, z, float(cost)) for (x, z), cost in (costs or {}).items()],
        tuple(start), tuple(goal), bool(allow_diagonal),
        bool(prevent_corner_cutting), float(diagonal_cost),
    )
