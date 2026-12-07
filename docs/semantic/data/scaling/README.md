# Scaling workflow files

These files record a verified 1/2/4-process scaling sweep for configuration 1
(strong scaling, endtime 0.2 s) run with the apptainer runtime on the local
Linux host. The CSV contains the measured timing rows and the JSON contains the
matching summary; YAML files document the actual environment and inputs used.

| Step | File | Status |
| --- | --- | --- |
| Prepare the runtime | `runtime.yml` | verified (apptainer image, OS, CPU) |
| Select fixed inputs | `scaling_config.yml` | verified (configuration 1, 1/2/4 procs, 0.2 s) |
| Run serial and parallel cases | `run_metadata.json`, `run_logs.txt` | verified (exit codes 0, logs present) |
| Check execution evidence | `validation_report.md` | verified (completion + finger-count agreement) |
| Compare and retain timings | `scaling_summary.json`, `scaling_summary.csv` | verified (wall-clock rows + speedup) |

To reproduce:

```bash
cd $REPO_ROOT
.venv/bin/python3 openfoam/run_benchmark.py --skip-extract --no-snakemake \
    --scaling --configurations 1 --n-processes 1 2 4 --endtime 0.2 \
    --runtime apptainer --docker-image openfoam/hele-shaw.sif
```

This writes `results/scaling_summary.json` and `results/scaling_summary.csv`
plus per-process artifacts under `results/1/scale_p{1,2,4}/`. After re-running,
copy the fresh summary files from `results/` back into this directory and update
the provenance and validation records above.

The executable implementation is `openfoam/run_benchmark.py`; follow
`../../guides/scaling.html` for the full walkthrough. To reflect these verified
artifacts in the semantic catalog, update the file statuses in
`tools/scaling_workflow.py` for the verified files and rebuild the site.
