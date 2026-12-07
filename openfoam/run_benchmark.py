#!/usr/bin/env python3
"""openfoam/run_benchmark.py — direct runner for the hele-shaw-cells-example.

Mirrors the plate benchmark's fenics/run_benchmark.py:

  1. Extract benchmark/hele-shaw-cells-example.zip into a per-run work
     area (or skip if --skip-extract).
  2. Iterate parameters_<id>.json at the repo root.
  3. For each, run Snakemake (or invoke run_simulation.py directly with
     --no-snakemake).

The scaling-simulation workflow sweeps a single reference configuration
across several solver process counts (e.g. 1, 2 and 4) for a short
fixed-duration solve, times each process count, and writes a scaling summary.
Run it with, e.g.:

  python openfoam/run_benchmark.py --no-snakemake \\
      --configurations 1 --n-processes 1 2 4 --endtime 0.2

CLI:
  python openfoam/run_benchmark.py [--skip-extract] [--no-snakemake]
       [--snakemake-args "..."] [--docker-image hele-shaw:latest]
       [--configurations 1 2 3] [--n-processes 1 2 4] [--endtime SECONDS]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import shlex
import subprocess
import sys
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
DEFAULT_BENCHMARK_ZIP = REPO_ROOT / "benchmark" / "hele-shaw-cells-example.zip"
DEFAULT_DOCKER_IMAGE = "hele-shaw:latest"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--benchmark-zip", type=Path, default=DEFAULT_BENCHMARK_ZIP,
                    help="Path to benchmark/<id>.zip")
    ap.add_argument("--skip-extract", action="store_true",
                    help="Don't extract the benchmark zip; assume files are already in place")
    ap.add_argument("--no-snakemake", action="store_true",
                    help="Invoke run_simulation.py directly (skip Snakemake)")
    ap.add_argument("--scaling", action="store_true",
                    help="Sweep one configuration over process counts; otherwise run all selected configurations")
    ap.add_argument("--snakemake-args", default="",
                    help="Extra Snakemake arguments (cores default to the requested process count)")
    ap.add_argument("--docker-image", default=DEFAULT_DOCKER_IMAGE)
    ap.add_argument("--runtime", default="auto",
                    choices=["auto", "docker", "apptainer", "singularity", "native"],
                    help="Container runtime. auto detects apptainer/singularity "
                         "when docker is unavailable (default: auto)")
    ap.add_argument("--configurations", nargs="*", default=None,
                    help="Subset of configurations to run (default: all)")
    ap.add_argument("--workdir", type=Path, default=None,
                    help="Where to extract the benchmark zip (default: a temp dir)")
    ap.add_argument("--n-processes", nargs="*", type=int, default=None,
                    help="Solver process counts for the scaling-simulation "
                         "workflow. May be repeated (e.g. '--n-processes 1 2 4'); "
                         "each process count is run independently and timed. "
                         "Defaults to [1] (serial).")
    ap.add_argument("--endtime", type=float, default=None,
                    help="Run a short solve and stop at this simulation end "
                         "time in seconds (forwarded to run_simulation.py). "
                         "Use a small value (e.g. 0.2) for a quick scaling "
                         "run. Defaults to the full duration from the "
                         "parameter JSON.")
    ap.add_argument("--scaling-config", type=str, default=None,
                    help="Reference configuration used for the scaling-simulation "
                         "sweep (defaults to the first configuration, typically "
                         "'1' — the reference).")
    return ap.parse_args()


def extract_zip(zip_path: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target)
    print(f"[run_benchmark] extracted {zip_path} -> {target}")


def discover_configurations(filter_ids: list[str] | None) -> list[str]:
    ids: list[str] = []
    for f in sorted(REPO_ROOT.glob("parameters_*.json")):
        cfg = f.stem.split("_", 1)[1]
        if filter_ids is not None and cfg not in filter_ids:
            continue
        ids.append(cfg)
    return ids


def run_one(
    config: str,
    args: argparse.Namespace,
    extracted_dir: Path | None,
    n_processes: int,
    results_root: Path,
) -> int:
    """Run the solver for one (configuration, process-count) pair.

    Each pair writes into its own subdirectory under ``results_root``
    (e.g. results/<config>/scale/p4/) so the serial, 2-proc and 4-proc
    runs keep independent artifacts, logs and metrics. The metrics of
    each run are returned via the written solution_metrics.json file.
    """
    params_file = REPO_ROOT / f"parameters_{config}.json"
    mesh_file = REPO_ROOT / f"mesh_{config}.tar.gz"
    run_dir = results_root / config
    if args.scaling:
        run_dir = run_dir / f"scale_p{n_processes}"
    if (run_dir / "Timesteps").exists():
        print(f"ERROR: archive or remove the previous case before rerunning: {run_dir}", file=sys.stderr)
        return 1
    run_dir.mkdir(parents=True, exist_ok=True)
    metrics_file = run_dir / "solution_metrics.json"
    zip_file = run_dir / "solution_field_data.zip"

    if not params_file.exists():
        print(f"ERROR: {params_file} not found", file=sys.stderr)
        return 1
    if not mesh_file.exists():
        print(f"[run_benchmark] generating mesh for configuration {config}...")
        rc = subprocess.call(
            [sys.executable, str(REPO_ROOT / "create_mesh.py"), config,
             "--docker-image", args.docker_image,
             "--runtime", args.runtime],
            cwd=str(REPO_ROOT),
        )
        if rc != 0:
            return rc

    if args.no_snakemake:
        cmd = [
            sys.executable, str(HERE / "run_simulation.py"),
            "--input-parameter-file", str(params_file),
            "--input-mesh-file", str(mesh_file),
            "--output-solution-file-zip", str(zip_file),
            "--output-metrics-file", str(metrics_file),
            "--workdir", str(run_dir),
            "--docker-image", args.docker_image,
            "--runtime", args.runtime,
            "--n-processes", str(n_processes),
        ]
        if args.endtime is not None:
            cmd += ["--endtime", str(args.endtime)]
    else:
        # Use the openfoam sub-Snakefile with --config configuration=<id>
        cmd = [
            "snakemake",
            "--snakefile", str(HERE / "Snakefile"),
            "--directory", str(REPO_ROOT),
            "--cores", str(n_processes),
            "--forceall",
            "--config", f"configuration={config}", f"nProcs={n_processes}",
            f"runtime={args.runtime}", f"image={args.docker_image}",
            f"runDir={run_dir}",
        ]
        if args.endtime is not None:
            cmd += [f"endTime={args.endtime}"]
        cmd += shlex.split(args.snakemake_args)

    print(f"[run_benchmark] config {config} p{n_processes}: {' '.join(cmd)}")
    rc = subprocess.call(cmd, cwd=str(REPO_ROOT))
    if rc != 0:
        return rc

    doc = _read_metrics(metrics_file)
    duration = (doc or {}).get("wall_time_seconds_total")
    if (not doc or not zip_file.is_file() or zip_file.stat().st_size == 0
            or not isinstance(duration, (int, float)) or not math.isfinite(duration)
            or duration <= 0 or doc.get("n_processes") != n_processes
            or str(doc.get("configuration")) != config
            or doc.get("endtime") != args.endtime):
        print(f"ERROR: missing or inconsistent outputs in {run_dir}", file=sys.stderr)
        return 1

    # Render cartesian.png (if missing) and then fingers.png (if
    # cartesian.png is on disk after the above step). Best-effort: a
    # failure in either step prints a warning and the runner
    # continues.
    cartesian_png = run_dir / "cartesian.png"
    if not cartesian_png.exists():
        print(
            f"[run_benchmark] rendering cartesian.png for configuration {config}..."
        )
        cartesian_rc = subprocess.call(
            [
                sys.executable, str(HERE / "plot_fingers.py"),
                "--results-dir", str(run_dir),
                "--times", "0.05", "1", "5", "10", "15",
                "--output", str(cartesian_png),
                "--cartesian",
            ],
            cwd=str(REPO_ROOT),
        )
        if cartesian_rc != 0:
            print(
                f"[run_benchmark] WARN: cartesian.png render failed "
                f"(rc={cartesian_rc}); fingers.png will be skipped",
                file=sys.stderr,
            )

    # Build fingers.png from cartesian.png (binarised panel + tip
    # markers + critical-radius circle). Best-effort.
    if cartesian_png.exists():
        try:
            from finger_pipeline import BinariseParams, render_fingers_png
            fingers_png = run_dir / "fingers.png"
            render_fingers_png(
                case_dir=run_dir,
                cartesian_png=cartesian_png,
                output_png=fingers_png,
                params=BinariseParams(),
            )
        except Exception as exc:
            print(
                f"[run_benchmark] WARN: could not render fingers.png: {exc}",
                file=sys.stderr,
            )

    return rc


def _read_metrics(path: Path) -> dict | None:
    """Return the parsed solution_metrics.json, or None if unreadable."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _summarize_scaling(
    config: str,
    n_processes: int,
    metrics_doc: dict | None,
) -> dict:
    """Build one row of the scaling summary for a (config, nProc) run.

    Timing sources:
      - the OF solver's own ExecutionTime parsed from the log
        (metrics_doc['metrics']['wall_time_seconds']), and
      - the wall-clock time of the whole run_simulation invocation
        (metrics_doc['wall_time_seconds_total']).
    Both are recorded so a user can compare solver CPU time vs wall time.
    """
    solver_time = None
    wall_time = None
    if metrics_doc:
        solver_time = metrics_doc.get("metrics", {}).get("wall_time_seconds")
        wall_time = metrics_doc.get("wall_time_seconds_total")
    return {
        "configuration": config,
        "n_processes": n_processes,
        "endtime": (metrics_doc or {}).get("endtime"),
        "wall_time_seconds_total": wall_time,
        "solver_execution_time_seconds": solver_time,
        "metrics_file": f"results/{config}/scale_p{n_processes}/solution_metrics.json",
    }


def _write_scaling_summary(rows: list[dict], results_root: Path) -> None:
    """Write results/scaling_summary.{json,csv} and print a timing table."""
    results_root.mkdir(parents=True, exist_ok=True)

    # Speedup relative to the serial baseline (n_processes == 1).
    serial_wall = next((r["wall_time_seconds_total"] for r in rows
                        if r["n_processes"] == 1), None)
    for row in rows:
        wall = row["wall_time_seconds_total"]
        row["speedup_vs_serial"] = round(serial_wall / wall, 3) if (serial_wall and wall) else None

    summary_file = results_root / "scaling_summary.json"
    summary_file.write_text(json.dumps(
        {"configurations": [r["configuration"] for r in rows],
         "processes": sorted({r["n_processes"] for r in rows}),
         "rows": rows}, indent=2) + "\n")
    print(f"[run_benchmark] wrote {summary_file}")

    csv_file = results_root / "scaling_summary.csv"
    fields = ["configuration", "n_processes", "endtime",
              "wall_time_seconds_total", "solver_execution_time_seconds",
              "speedup_vs_serial"]
    with csv_file.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"[run_benchmark] wrote {csv_file}")

    # Human-readable timing table.
    print("\n[run_benchmark] scaling summary (configuration %s):"
          % (rows[0]["configuration"] if rows else "?"))
    print("  n_procs | endtime_s | wall_time_s | solver_time_s | speedup")
    print("  --------|-----------|-------------|---------------|--------")
    for r in sorted(rows, key=lambda x: x["n_processes"]):
        wall = r["wall_time_seconds_total"]
        sol = r["solver_execution_time_seconds"]
        print("  %7d | %9s | %11s | %13s | %s"
              % (r["n_processes"],
                 r["endtime"] if r["endtime"] is not None else "full",
                 f"{wall:.2f}" if wall is not None else "n/a",
                 f"{sol:.2f}" if sol is not None else "n/a",
                 f"{r['speedup_vs_serial']:.2f}" if r.get("speedup_vs_serial") else "-"))



def main() -> int:
    args = parse_args()
    # Resolve local image paths before subprocesses change working directory.
    if args.runtime in ("apptainer", "singularity") or Path(args.docker_image).is_file():
        args.docker_image = str(Path(args.docker_image).resolve())
    if args.endtime is not None and (not math.isfinite(args.endtime) or args.endtime <= 0):
        print("ERROR: --endtime must be finite and positive", file=sys.stderr)
        return 2

    extracted_dir: Path | None = None
    if not args.skip_extract:
        if not args.benchmark_zip.exists():
            print(f"WARNING: benchmark zip not found at {args.benchmark_zip}; "
                  f"skipping extract (use --skip-extract to silence this)")
        else:
            extracted_dir = args.workdir or (REPO_ROOT / "results" / ".extracted")
            if extracted_dir.exists():
                shutil.rmtree(extracted_dir, ignore_errors=True)
            extract_zip(args.benchmark_zip, extracted_dir)

    results_root = REPO_ROOT / "results"
    configs = discover_configurations(args.configurations)
    if not configs:
        print("ERROR: no configurations found", file=sys.stderr)
        return 1

    # Resolve the solver process-count sweep for the scaling-simulation workflow.
    # An explicit --n-processes list wins; otherwise read parallel.nProcs from
    # workflow_config.json (default [1] = serial).
    if args.n_processes:
        n_processes_list: list[int] = list(dict.fromkeys(args.n_processes))  # de-dup, order
    else:
        try:
            wf_nprocs = int(json.loads((REPO_ROOT / "workflow_config.json").read_text())
                            .get("parallel", {}).get("nProcs", 1))
        except (OSError, ValueError):
            wf_nprocs = 1
        n_processes_list = [wf_nprocs]
    if not n_processes_list or any(p < 1 for p in n_processes_list):
        print("ERROR: --n-processes must contain at least one value >= 1",
              file=sys.stderr)
        return 1
    if not args.scaling and (len(n_processes_list) > 1 or args.scaling_config):
        print("ERROR: use --scaling for a process-count sweep or --scaling-config", file=sys.stderr)
        return 2
    if args.scaling and 1 not in n_processes_list:
        print("ERROR: scaling requires process count 1 as the serial baseline", file=sys.stderr)
        return 2

    # The scaling sweep targets a single reference configuration (the classic
    # pure-scaling comparison). Default to the first discovered configuration.
    scaling_config = args.scaling_config or configs[0]
    if scaling_config not in configs:
        print("ERROR: --scaling-config must be a selected configuration", file=sys.stderr)
        return 2

    print(f"[run_benchmark] configs={configs}  "
          f"scaling_config={scaling_config}  n_processes={n_processes_list}  "
          f"endtime={args.endtime}")

    failed = []
    scaling_rows: list[dict] = []
    if args.scaling:
        for suffix in ('json', 'csv'):
            (results_root / f'scaling_summary.{suffix}').unlink(missing_ok=True)
    pairs = ([(scaling_config, n) for n in n_processes_list] if args.scaling
             else [(cfg, n_processes_list[0]) for cfg in configs])
    for cfg, n_procs in pairs:
        rc = run_one(cfg, args, extracted_dir, n_procs, results_root)
        if rc != 0:
            print(f"[run_benchmark] config {scaling_config} p{n_procs} FAILED "
                  f"(rc={rc})", file=sys.stderr)
            failed.append((cfg, n_procs, rc))
            continue
        if args.scaling:
            metrics_file = results_root / cfg / f"scale_p{n_procs}" / "solution_metrics.json"
            scaling_rows.append(_summarize_scaling(cfg, n_procs, _read_metrics(metrics_file)))

    if scaling_rows and not failed:
        _write_scaling_summary(scaling_rows, results_root)

    if failed:
        print(f"[run_benchmark] {len(failed)} run(s) failed: {failed}",
              file=sys.stderr)
        return 1
    print(f"[run_benchmark] {'scaling sweep' if args.scaling else 'benchmark'} OK: {len(pairs)} run(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
