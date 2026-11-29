"""Build a deterministic, inspectable pilot dataset from committed saved evidence.

No solver, notebook, login or upload is executed. The original inspection
notebook remains byte-identical so its verified service launch stays valid.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from html import escape
from pathlib import Path
import subprocess
import zipfile

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parents[1]
OUT = SITE / 'data/lifecycle'
REV = '8ec1b34f0a8fdbc103f35f88cba20e12b465800b'


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def page(title, body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)} | Hele-Shaw</title><link rel="stylesheet" href="../../tokens.css">'
            '<link rel="stylesheet" href="lifecycle.css"></head><body><main>'
            '<nav aria-label="Atlas"><a href="../../index.html#workflows">Workflows</a> · '
            '<a href="../../index.html#nfdi4ing">NFDI4Ing Use Cases</a></nav>'
            f'<h1>{escape(title)}</h1>{body}</main></body></html>')


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    payload = {}
    # Inputs come from the same immutable science revision as the atlas.
    for path in [*[f'parameters_{i}.json' for i in (1, 2, 3)],
                 'tests/baseline/metrics_baseline.json', 'tests/baseline/metrics_tolerances.json',
                 'tests/compare.py', 'notebooks/Simulation_Walkthrough.ipynb',
                 'LICENSE', 'CITATION.cff']:
        payload[path] = subprocess.check_output(['git', 'show', f'{REV}:{path}'], cwd=ROOT)
    for path in sorted((SITE / 'data/inspection').iterdir()):
        if path.is_file():
            payload['inspection/' + path.name] = path.read_bytes()
    for name in ('inspect_results.ipynb', 'requirements-jupyter.txt'):
        payload['analysis/' + name] = (SITE / 'notebooks' / name).read_bytes()
    rows = list(csv.DictReader(io.StringIO(payload['inspection/comparison-summary.csv'].decode())))
    table = '<table><caption>Recorded comparisons against configuration 1</caption><thead><tr><th>Configuration</th><th>Pass</th><th>Fail</th><th>Skip</th></tr></thead><tbody>'
    for row in rows:
        table += '<tr>' + ''.join('<td>' + escape(row[key]) + '</td>' for key in ('configuration', 'PASS', 'FAIL', 'SKIP')) + '</tr>'
    table += '</tbody></table>'
    report = page('Hele-Shaw recorded-results evaluation',
        '<p>Evidence: saved simulation results and the committed lightweight inspection. No fresh simulation was run for this report.</p>'
        + table + '<p>Configuration 1 is the regression reference. Configurations 2 and 3 change mesh resolution and flow rate respectively; differences are sensitivity results, not automatic software defects.</p>'
        '<p>Nine metric entries are missing. Skipped values are not passes. No experimental measurements are included, so this report does not establish experimental validation.</p>'
        '<h2>Reproduce the analysis</h2><p>Use the <a href="../../index.html#workflow-inspect-results">Jupyter workflow</a> and its first-time setup. '
        'The original notebook is supplied unchanged and expects the repository checkout at the documented revision. The ZIP is an evidence package, not a standalone solver environment.</p>'
        '<p><a href="evaluation-report.json">Download report data</a> · <a href="manifest.json">Inspect file checksums</a> · '
        '<a href="hele-shaw-recorded-results.zip" download>Download dataset package</a></p>'
        '<p>To save this report as PDF, use your browser’s Print command.</p>')
    (OUT / 'evaluation-report.html').write_text(report, encoding='utf-8', newline='\n')
    evaluation = dict(sourceRevision=REV, evidence='committed saved results', comparisonSummary=rows,
                      missingMetricEntries=9, simulationExecuted=False, experimentalValidation=False,
                      interpretation='Changed configurations are sensitivity cases. Missing values remain skipped.')
    (OUT / 'evaluation-report.json').write_bytes(json_bytes(evaluation))
    payload['evaluation-report.json'] = json_bytes(evaluation)
    payload['evaluation-report.html'] = report.replace('../../tokens.css', 'tokens.css').replace('href="lifecycle.css"', 'href="lifecycle.css"').replace('../../index.html', 'https://simulation-benchmarks.github.io/hele-shaw-cells-example/').replace('href="hele-shaw-recorded-results.zip"', 'href="https://simulation-benchmarks.github.io/hele-shaw-cells-example/data/lifecycle/hele-shaw-recorded-results.zip"').encode('utf-8')
    payload['tokens.css'] = (SITE / 'tokens.css').read_bytes().replace(b'\r\n', b'\n')
    payload['lifecycle.css'] = (OUT / 'lifecycle.css').read_bytes()
    metadata = json.loads((SITE / 'radar-publication.json').read_text(encoding='utf-8'))
    if metadata['scientificSourceRevision'] != REV:
        raise ValueError('Publication metadata and scientific payload revisions differ')
    licence = (
        'DATASET LICENCE\n\n'
        'Dataset rights holders: ' + '; '.join(metadata['rightsHolders']) + '.\n'
        'Dataset content is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).\n'
        'Licence: ' + metadata['rights']['url'] + '\n\n'
        'This covers the recorded tables, figures, configuration data, provenance and evaluation prose.\n'
        'Credit the dataset creators, link to the licence and indicate changes when reusing the content.\n'
        'Included software and accompanying software documentation retain their existing licences and notices.\n'
        'The original MIT software notice is preserved in LICENSE; no relicensing of OpenFOAM is implied.\n'
    ).encode('utf-8')
    (OUT / 'DATA-LICENSE.txt').write_bytes(licence)
    payload['DATA-LICENSE.txt'] = licence
    worksheet = ('RADAR DATASET METADATA WORKSHEET\n\n'
        + 'Title: ' + metadata['title'] + '\n'
        + 'Creators: ' + '; '.join(p['creatorName'] for p in metadata['creators']) + '\n'
        + 'Publisher: ' + '; '.join(metadata['publishers']) + '\n'
        + 'Production year: ' + metadata['productionYear'] + '\n'
        + metadata['productionYearNote'] + '\n'
        + 'Subject: Engineering / Computational fluid dynamics\n'
        + 'Resource type: Dataset\n'
        + 'Rights: ' + metadata['rights']['controlledRights'] + '\n'
        + 'Rights holders: ' + '; '.join(metadata['rightsHolders']) + '\n'
        + 'Identifier and publication year: assigned by RADAR, not invented locally.\n\n'
        + 'Description:\n' + metadata['description'] + '\n\n'
        + 'Processing:\n' + metadata['dataProcessing'] + '\n\n'
        + 'Related software: ' + metadata['relatedSoftware'] + '\n'
        + 'Source revision: ' + REV + '\n'
        + 'Full structured worksheet: radar-metadata-draft.json\n'
        + 'Schema guidance: ' + metadata['metadataDocumentation'] + '\n'
        + 'No XML import file is supplied before RADAR assigns an identifier.\n'
        + 'Live metadata acceptance and publication remain to be verified.\n').encode('utf-8')
    (OUT / 'radar-metadata.txt').write_bytes(worksheet)
    payload['radar-metadata.txt'] = worksheet
    (OUT / 'radar-metadata-draft.json').write_bytes(json_bytes(metadata))
    payload['radar-metadata-draft.json'] = json_bytes(metadata)
    payload['README.txt'] = (
        'Hele-Shaw recorded-results pilot dataset\n\n'
        'At packaging time: prepared locally; no RADAR submission or Coscine upload has occurred.\n'
        'Scientific source revision: ' + REV + '\n'
        'The inspection/ directory contains exported saved evidence, not raw field trajectories.\n'
        'Nine measurements are missing. Baseline comparisons of changed configurations are sensitivity checks.\n'
        'Reproduction: clone https://github.com/Simulation-Benchmarks/hele-shaw-cells-example and follow docs/semantic/JUPYTER.md.\n'
        'analysis/inspect_results.ipynb is byte-identical to the verified notebook and requires that checkout.\n'
        'Do not relabel this package as a complete raw simulation archive or experimental validation.\n'
        'Dataset creators, rights holders and CC BY 4.0 licence are recorded in radar-metadata-draft.json and DATA-LICENSE.txt.\n'
        'Enter the prepared metadata in RADAR and verify the service validation before submission.\n'
        'manifest.json identifies package members by checksum; the manifest excludes itself to avoid a circular hash.\n'
    ).encode()
    for name in ('coscine-profile.ttl', 'coscine-example.ttl'):
        payload[name] = (OUT / name).read_bytes()
    manifest = {'title': metadata['title'], 'scientificSourceRevision': REV,
                'state': 'prepared', 'uploadExecuted': False, 'files': [
                    {'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                    for name, data in sorted(payload.items())]}
    manifest_data = json_bytes(manifest)
    (OUT / 'manifest.json').write_bytes(manifest_data)
    payload['manifest.json'] = manifest_data
    with zipfile.ZipFile(OUT / 'hele-shaw-recorded-results.zip', 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(payload.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 29, 0, 0, 0))
            info.create_system = 3  # Stable Unix header on Windows and Linux.
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    archive = OUT / 'hele-shaw-recorded-results.zip'
    deposit = json.loads((OUT / 'radar-deposit-status.json').read_text(encoding='utf-8'))
    (OUT / 'package-status.json').write_bytes(json_bytes({
        'state': 'prepared', 'uploadExecuted': False, 'radarDepositUrl': deposit['datasetUrl'],
        'radarDepositState': deposit['lifecycleState'],
        'radarMetadataImport': deposit['metadataImport'],
        'fileUploadVerified': deposit['fileUploadVerified'],
        'depositEvidence': 'radar-deposit-status.json',
        'uploadExecutedNote': 'The build performs no upload. The user reported XML metadata import; dataset file upload has not been verified.',
        'radarDoi': None, 'coscineResourcePid': None,
        'archive': archive.name, 'bytes': archive.stat().st_size,
        'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
        'manifestSha256': hashlib.sha256(manifest_data).hexdigest()}))
    print(f'Prepared pilot dataset: {len(payload)} files, {archive.stat().st_size} bytes; no upload')


if __name__ == '__main__':
    build()
