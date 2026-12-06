#!/usr/bin/env python3
"""Reproducible A* benchmark; reports measurements without enforcing machine-specific limits."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.gameplay.navigation import NavigationGrid
from engine.gameplay.native_navigation import available
from engine.math import Vector3


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round((len(ordered) - 1) * fraction))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=128)
    parser.add_argument("--density", type=float, default=0.16)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=25)
    args = parser.parse_args()
    if args.size < 8 or args.size > 512:
        parser.error("--size doit être compris entre 8 et 512")
    if not 0 <= args.density < 0.4:
        parser.error("--density doit être compris entre 0 et 0,4")
    if args.warmup < 0 or args.iterations < 1:
        parser.error("warmup doit être positif ou nul et iterations >= 1")

    rng = random.Random(args.seed)
    blocked = {
        (x, z)
        for z in range(args.size)
        for x in range(args.size)
        if (x, z) not in {(0, 0), (args.size - 1, args.size - 1)}
        and rng.random() < args.density
    }
    grid = NavigationGrid(width=args.size, depth=args.size, blocked_cells=blocked)
    start = Vector3(0.5, 0, 0.5)
    goal = Vector3(args.size - 0.5, 0, args.size - 0.5)
    durations = []
    path = []
    for index in range(args.warmup + args.iterations):
        before = time.perf_counter()
        path = grid.find_path(start, goal)
        elapsed = (time.perf_counter() - before) * 1000.0
        if index >= args.warmup:
            durations.append(elapsed)
    report = {
        "backend": "cpp" if available() else "python",
        "size": args.size,
        "density": args.density,
        "seed": args.seed,
        "warmup": args.warmup,
        "iterations": args.iterations,
        "path_cells": len(path),
        "reachable": bool(path),
        "median_ms": statistics.median(durations),
        "p95_ms": percentile(durations, 0.95),
        "min_ms": min(durations),
        "max_ms": max(durations),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    if not path:
        raise SystemExit("Benchmark scenario unexpectedly has no path")


if __name__ == "__main__":
    main()
