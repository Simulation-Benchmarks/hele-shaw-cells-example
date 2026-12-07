"""Exercise the real Snakemake CLI with a stub solver entry point, not OpenFOAM."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which('snakemake') is None, reason='Snakemake not installed')
def test_snakemake_paths_process_count_runtime_and_image(tmp_path):
    tool = tmp_path / 'openfoam'
    tool.mkdir()
    shutil.copyfile(ROOT / 'openfoam/Snakefile', tool / 'Snakefile')
    (tmp_path / 'parameters_1.json').write_text('{}')
    (tmp_path / 'mesh_1.tar.gz').touch()
    (tool / 'run_simulation.py').write_text('''
import json, sys
from pathlib import Path
args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
assert Path(args['--input-parameter-file']).exists()
assert Path(args['--input-mesh-file']).exists()
for key in ('--output-metrics-file', '--output-solution-file-zip'):
    path = Path(args[key]); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(args))
''')
    run_dir = tmp_path / 'results/1/scale_p4'
    proc = subprocess.run(['snakemake', '--snakefile', str(tool / 'Snakefile'),
                           '--directory', str(tmp_path), '--cores', '4', '--config',
                           'configuration=1', 'nProcs=4', 'runtime=apptainer',
                           'image=/tmp/test image.sif', f'runDir={run_dir}', 'endTime=0.2'],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    args = json.loads((run_dir / 'solution_metrics.json').read_text())
    assert args['--n-processes'] == '4'
    assert args['--runtime'] == 'apptainer'
    assert args['--docker-image'] == '/tmp/test image.sif'
    assert args['--endtime'] == '0.2'
    assert args['--workdir'] == str(run_dir)
