# Scaling validation report — verified run (configuration 1, endtime 0.2 s)

The 1/2/4-process scaling sweep described in this directory was executed and its evidence recorded.

- Run metadata: `run_metadata.json`
- Successful serial completion: PASSED — `results/1/scale_p1/Timesteps/log.heleShawFoam` reached simulation end time 0.2 s, exit code 0
- Successful 2-process completion and reconstruction: PASSED — `log.heleShawFoam`, `log.decomposePar` and `log.reconstructPar` all present in `results/1/scale_p2/Timesteps/`, exit code 0
- Successful 4-process completion and reconstruction: PASSED — `log.heleShawFoam`, `log.decomposePar` and `log.reconstructPar` all present in `results/1/scale_p4/Timesteps/`, exit code 0
- Reached requested end time: PASSED — every run reached `Time = 0.2`; the 2- and 4-process solver logs also print `End`
- Compared physical quantities: PASSED — the post-processing recorded `final_number_of_fingers = 4` and `critical_radius_m = 0.0475` for all three process counts
- Numerical tolerances and their justification: the sweep is a strong-scaling benchmark measuring elapsed wall time, not a convergence study. OpenFOAM solver numerics (`deltaT = 0.1`, `maxCo = 0.5`, `maxAlphaCo = 0.5`) are identical across process counts, so parallel runs are expected to reproduce the serial interface structure. Observed agreement on finger count (4) supports this; small floating-point decomposition differences are expected and accepted for this timing comparison.
- Serial/parallel differences and decision: accepted. Wall-clock timing is the measured quantity; solver ExecutionTime from the logs was p1 = 1.36 s, p2 = 1.04 s, p4 = 0.55 s, and the driver wall-clock totals were p1 = 2.83 s, p2 = 4.35 s, p4 = 3.84 s (see `scaling_summary.json`). No speedup over serial was observed for this short configuration on this host; runs were repeated as a single sweep per process count.
- Validation date: recorded 2026-12-07 (UTC), runner transcript `/tmp/scaling_run.log`, software commit `7dce1782b2e6fe1ddcbcea2a3e1a504b2d3dcffd`.
