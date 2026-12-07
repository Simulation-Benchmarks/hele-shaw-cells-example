# Scaling workflow files

These are editable placeholders, not measured results. The CSV deliberately
contains only a header; the JSON contains no timing rows. YAML files describe
the intended environment and inputs; they are not consumed by the runner.

| Step | File to complete |
| --- | --- |
| Prepare the runtime | `runtime.yml` |
| Select fixed inputs | `scaling_config.yml` |
| Run serial and parallel cases | `run_metadata.json`, `run_logs.txt` |
| Check execution evidence | `validation_report.md` |
| Compare and retain timings | `scaling_summary.json`, `scaling_summary.csv` |

The executable implementation is `openfoam/run_benchmark.py`; follow
`../../guides/scaling.html` and run it on the target Linux environment.
After executing and checking the 1/2/4-process runs, copy the real summary
files from `results/` into this directory. Complete the environment, input,
provenance and validation records and retain the original logs. Then update
the file statuses in `tools/scaling_workflow.py` only for verified artifacts
and rebuild the site. Until then all files remain labelled as placeholders.
