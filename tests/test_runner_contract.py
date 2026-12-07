"""Runner contract checks; subprocesses are mocked, no solver execution claimed."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('runner', ROOT / 'openfoam/run_benchmark.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_default_preserves_all_configurations(tmp_path):
    with patch.object(runner.sys, 'argv', ['runner', '--skip-extract']), \
         patch.object(runner, 'discover_configurations', return_value=['1', '2', '3']), \
         patch.object(runner, 'REPO_ROOT', tmp_path), \
         patch.object(runner, 'run_one', return_value=0) as run:
        assert runner.main() == 0
        assert [c.args[0] for c in run.call_args_list] == ['1', '2', '3']
        assert not run.call_args.args[1].scaling


def test_snakemake_forwards_separate_config_arguments_and_checks_outputs(tmp_path):
    (tmp_path / 'parameters_1.json').write_text('{}')
    (tmp_path / 'mesh_1.tar.gz').touch()
    args = SimpleNamespace(scaling=True, no_snakemake=False, runtime='apptainer',
                           docker_image='/tmp/image with spaces.sif', endtime=0.2,
                           snakemake_args='')
    with patch.object(runner, 'REPO_ROOT', tmp_path), \
         patch.object(runner.subprocess, 'call', return_value=0) as call:
        # A subprocess returning zero without producing artifacts is a failure.
        assert runner.run_one('1', args, None, 4, tmp_path / 'results') == 1
        cmd = call.call_args.args[0]
        assert 'configuration=1' in cmd and 'nProcs=4' in cmd
        assert 'runtime=apptainer' in cmd and 'image=/tmp/image with spaces.sif' in cmd
        assert 'endTime=0.2' in cmd
        assert f'runDir={tmp_path}/results/1/scale_p4' in cmd
        assert cmd.count('--config') == 1


def test_scaling_requires_serial_baseline(tmp_path):
    with patch.object(runner.sys, 'argv', ['runner', '--skip-extract', '--scaling', '--n-processes', '2', '4']), \
         patch.object(runner, 'REPO_ROOT', tmp_path), \
         patch.object(runner, 'discover_configurations', return_value=['1']), \
         patch.object(runner, 'run_one') as run:
        assert runner.main() != 0
        run.assert_not_called()
