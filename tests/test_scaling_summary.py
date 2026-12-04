#!/usr/bin/env python3
"""tests/test_scaling_summary.py — unit tests for the scaling-simulation timing.

The scaling-simulation workflow runs configuration 1 across 1, 2 and 4
solver processes for a short 2-timestep solve and times each process
count. These tests validate the pure-computation helpers in
openfoam/run_benchmark.py that turn each run's solution_metrics.json into
a scaling row (with the solver's own ExecutionTime and the wall-clock
time), and the speedup-vs-serial math used for the scaling summary.

They deliberately do NOT launch the OpenFOAM solver; that is exercised by
the integration runner (run_benchmark.py) in the real environment.

Exit codes:
  0  PASS
  1  FAIL (one or more checks failed)
  2  ERROR (import failure)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
OPENFOAM_DIR = REPO_ROOT / "openfoam"

sys.path.insert(0, str(OPENFOAM_DIR))

from run_benchmark import (  # noqa: E402
    _read_metrics,
    _summarize_scaling,
    _write_scaling_summary,
)


def test_summarize_scaling_row() -> list[str]:
    """A metrics doc yields a row with both timing sources recorded."""
    failures: list[str] = []
    metrics = {
        "n_processes": 4,
        "endtime": 0.2,
        "wall_time_seconds_total": 8.0,
        "metrics": {"wall_time_seconds": 6.5},
    }
    row = _summarize_scaling("1", 4, metrics)
    if row["configuration"] != "1":
        failures.append(f"row.configuration = {row['configuration']}")
    if row["n_processes"] != 4:
        failures.append(f"row.n_processes = {row['n_processes']}")
    if abs(row["endtime"] - 0.2) > 1e-9:
        failures.append(f"row.endtime = {row['endtime']}")
    if row["wall_time_seconds_total"] != 8.0:
        failures.append(f"wall_time_seconds_total = {row['wall_time_seconds_total']}")
    if row["solver_execution_time_seconds"] != 6.5:
        failures.append(f"solver_execution_time_seconds = {row['solver_execution_time_seconds']}")
    return failures


def test_summarize_scaling_row_missing_metrics() -> list[str]:
    """A missing/unreadable metrics doc yields a row with None timings."""
    failures: list[str] = []
    row = _summarize_scaling("1", 2, None)
    if row["wall_time_seconds_total"] is not None:
        failures.append(f"wall_time_seconds_total should be None, got {row['wall_time_seconds_total']}")
    if row["solver_execution_time_seconds"] is not None:
        failures.append(f"solver_execution_time_seconds should be None, got {row['solver_execution_time_seconds']}")
    return failures


def test_speedup_vs_serial() -> list[str]:
    """Speedup is computed relative to the n_processes==1 baseline.

    Given serial wall time 12 s, 2 procs -> 8 s, 4 procs -> 4 s, speedups
    should be 1.0, 1.5 and 3.0 respectively.
    """
    failures: list[str] = []
    rows = [
        _summarize_scaling("1", 1, {"wall_time_seconds_total": 12.0, "metrics": {"wall_time_seconds": 11.0}}),
        _summarize_scaling("1", 2, {"wall_time_seconds_total": 8.0, "metrics": {"wall_time_seconds": 7.0}}),
        _summarize_scaling("1", 4, {"wall_time_seconds_total": 4.0, "metrics": {"wall_time_seconds": 3.0}}),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        results_root = Path(tmp)
        _write_scaling_summary(rows, results_root)
        summary = json.loads((results_root / "scaling_summary.json").read_text())
        by_proc = {r["n_processes"]: r for r in summary["rows"]}
        for proc, expected in ((1, 1.0), (2, 1.5), (4, 3.0)):
            got = by_proc[proc]["speedup_vs_serial"]
            if abs(got - expected) > 0.01:
                failures.append(f"p{proc}: expected speedup {expected}, got {got}")
        csv_text = (results_root / "scaling_summary.csv").read_text()
        for hdr in ("n_processes", "wall_time_seconds_total",
                    "solver_execution_time_seconds", "speedup_vs_serial"):
            if hdr not in csv_text:
                failures.append(f"csv missing header {hdr}")
    return failures


def test_read_metrics() -> list[str]:
    """_read_metrics returns None for a missing file, dict for a valid one."""
    failures: list[str] = []
    if _read_metrics(Path("/does/not/exist.json")) is not None:
        failures.append("_read_metrics should return None for missing file")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "metrics.json"
        p.write_text(json.dumps({"n_processes": 1}))
        if _read_metrics(p) != {"n_processes": 1}:
            failures.append("_read_metrics did not parse a valid JSON file")
    return failures


def main() -> int:
    all_failures: list[str] = []
    tests = [
        ("summarize_scaling_row", test_summarize_scaling_row),
        ("summarize_scaling_row_missing_metrics", test_summarize_scaling_row_missing_metrics),
        ("speedup_vs_serial", test_speedup_vs_serial),
        ("read_metrics", test_read_metrics),
    ]
    for name, fn in tests:
        print(f"=== {name} ===")
        try:
            failures = fn()
        except Exception as exc:
            failures = [f"{name}: exception: {exc}"]
        all_failures.extend(failures)

    print()
    if not all_failures:
        print("test_scaling_summary: PASS (all checks within tolerance)")
        return 0
    print(f"test_scaling_summary: FAIL  ({len(all_failures)} failures)")
    for f in all_failures:
        print(f"  - {f}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
