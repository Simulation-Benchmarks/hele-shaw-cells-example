"""Register a local scaling plan without inventing a hosted service or a run."""
from rdflib import Literal, URIRef
import hashlib


def integrate(c, workflows):
    add, edge, stage, workflow = (c[k] for k in ('add', 'edge', 'stage', 'workflow'))
    HS, PROV, M4I, SCHEMA, CR, DCAT = (c[k] for k in ('HS', 'PROV', 'M4I', 'SCHEMA', 'CR', 'DCAT'))
    guide = 'guides/scaling.html'
    sources = [c['source']('docs/semantic/guides/scaling.html'), c['source']('openfoam/run_benchmark.py')]

    def entity(key, label, kind, description, types, **extra):
        return add(key, label, kind, description, types, sources,
                   'Documented plan; execution unverified', navigation='explore', **extra)

    method = entity('method/strong-scaling', 'Strong scaling', 'Method',
                    'Compare elapsed time for one fixed problem and simulation interval across process counts; speedup is serial elapsed time divided by parallel elapsed time.', [M4I.Method])
    tool = entity('software/scaling-runner', 'Scaling runner', 'Tool',
                  'run_benchmark.py orchestrates case preparation, serial and MPI solver invocations, reconstruction and timing summaries via Docker, Apptainer or a configured native environment.', [M4I.Tool, SCHEMA.SoftwareApplication])
    quantities = []
    for slug, label, description, unit in [
        ('process-count', 'Process count', 'Number of MPI processes; the example compares 1, 2 and 4 while keeping the physical problem fixed.', 'dimensionless count'),
        ('end-time', 'Simulation end time', 'Fixed physical simulation interval ending at 0.2 s in the example; not a fixed number of timesteps.', 's'),
        ('elapsed-time', 'Invocation elapsed time', 'Elapsed duration of Allrun, including initialization, decomposition and reconstruction, excluding subsequent Python post-processing.', 's'),
        ('speedup', 'Speedup versus serial', 'Ratio of the serial invocation elapsed time to the elapsed time at a selected process count, on the same hardware allocation.', 'dimensionless ratio'),
    ]:
        key = entity('variable/scaling/' + slug, label, 'Variable', description, [M4I.NumericalVariable], unit=unit)
        c['g'].add((c['uri'](key), HS.unitLabel, Literal(unit)))
        edge(method, HS.hasParameter, key, 'describes scaling quantity', 'Documented plan')
        quantities.append(key)
    decomposition = entity('method/scotch-decomposition', 'Scotch decomposition', 'Method',
                           'Partition the mesh using the scotch method configured in decomposeParDict before MPI execution.', [M4I.Method])
    decomposition_source = c['source']('openfoam/case_template/system/decomposeParDict.template')
    c['entities'][decomposition]['sources'].append(decomposition_source)
    c['g'].add((c['uri'](decomposition), c['DCT'].source, URIRef(decomposition_source['url'])))
    definitions = [
        ('setup', 'Prepare the runtime', 'Install dependencies and build the selected container image; record software and image identity.'),
        ('configure', 'Select fixed inputs', 'Select one configuration, process counts and a fixed end time; hold the physical problem and CPU allocation constant.'),
        ('execute', 'Run serial and parallel cases', 'Generate a missing mesh, render dictionaries, initialize fields, run the solver and reconstruct parallel fields.'),
        ('check', 'Check execution evidence', 'Inspect logs and reconstructed fields; verify completion and compare serial/parallel results with stated tolerances.'),
        ('summarize', 'Compare and retain timings', 'Write JSON/CSV summaries and retain parameters, runtime identity and logs; repeat runs to assess variability.'),
    ]
    steps = []
    for slug, label, description in definitions:
        key = entity('step/scaling/' + slug, label, 'Process', description, [HS.ProcessConcept], previewUrl=guide + '#' + ('run' if slug == 'execute' else 'outputs' if slug == 'summarize' else slug))
        steps.append(key)
    for before, after in zip(steps, steps[1:]):
        edge(before, HS.precedes, after, 'next planned step', 'Documented plan')
    edge(steps[2], HS.realizesMethod, method, 'planned method', 'Documented plan')
    edge(steps[2], HS.usesTool, tool, 'planned tool', 'Documented plan')
    edge(steps[2], HS.realizesMethod, decomposition, 'planned decomposition', 'Documented plan')
    edge(steps[1], HS.hasInput, 'configuration/1', 'example configuration', 'Documented plan')
    for key in quantities[:2]:
        edge(steps[1], HS.hasParameter, key, 'configures', 'Documented plan')
    for key in quantities[2:]:
        edge(steps[4], HS.hasOutput, key, 'expected quantity', 'Documented plan')
    artifact = entity('artifact/scaling-summary', 'Scaling summary (JSON and CSV)', 'Dataset',
                      'Expected JSON/CSV summary of process counts, durations and speedup. Linked files are empty templates, not measured results; no completed scaling run is asserted.', [DCAT.Dataset])
    edge(steps[4], HS.hasOutput, artifact, 'expected summary', 'Documented plan')
    item = workflow('scaling-simulation', 'Measure simulation scaling',
                    'Compare one fixed Hele-Shaw configuration with 1, 2 and 4 processes over the same simulation interval.',
                    'Executable procedure; parallel solver execution remains unverified. Historical notebook results are not evidence of this scaling sweep.',
                    [stage(slug, label, description, [key]) for (slug, label, description), key in zip(definitions, steps)], '',
                    [{'label': 'Read executable scaling guide', 'url': guide},
                     {'label': 'View runner source', 'url': c['source_url']('openfoam/run_benchmark.py')}], preview=guide)
    item.update(persona='Benchmark developer', question='How does the same simulation scale with the number of processes?',
                start='A Linux environment with a configured runtime, one parameter configuration and at least four allocated CPU cores.',
                outcome='Per-process result packages, logs and a timing summary with serial-relative speedup.',
                handover='Retain the software commit, image identity, parameters, hardware allocation, logs and summaries.',
                useCaseAction='measure strong scaling for one fixed simulation configuration')
    plan = entity('workflow/scaling-simulation', item['title'], 'Plan', item['summary'], [HS.WorkflowPlan, PROV.Plan])
    usecase = entity('use-case/scaling-simulation', item['question'], 'Task', item['outcome'], [HS.UseCase])
    edge(usecase, HS.hasPlan, plan, 'addressed by workflow', 'Documented plan')
    edge(usecase, HS.hasPersona, 'persona/benchmark-developer', 'intended role', 'Documented plan')
    for key in steps:
        edge(plan, HS.hasPart, key, 'includes planned stage', 'Documented plan')
    c['g'].add((c['uri'](plan), HS.expectedOutcome, Literal(item['outcome'])))
    edge(plan, HS.hasOutput, artifact, 'expected deliverable', 'Documented plan')
    item['semanticId'] = plan
    item['artifacts'] = []
    item['stages'][-1]['entities'].append(artifact)
    file_specs = [
        (0, 'runtime.yml', 'Runtime environment', 'Record the actual OS, Python, container, OpenFOAM, MPI and CPU environment.'),
        (1, 'scaling_config.yml', 'Scaling configuration', 'Draft CLI settings for a fixed configuration and 1/2/4-process sweep; not read automatically by the runner.'),
        (2, 'run_metadata.json', 'Run provenance', 'Record the software commit, image identity, host allocation, command and individual runs.'),
        (2, 'run_logs.txt', 'Solver logs', 'Replace the placeholder with actual serial/parallel solver log references and exit codes.'),
        (3, 'validation_report.md', 'Validation report', 'Record completion, reconstruction and serial/parallel numerical agreement with justified tolerances.'),
        (4, 'scaling_summary.json', 'Scaling summary · JSON', 'Empty JSON template; replace with the generated summary after verified execution.'),
        (4, 'scaling_summary.csv', 'Scaling summary · CSV', 'Header-only CSV template; no measurements are present.'),
    ]
    for index, filename, label, description in file_specs:
        url = 'data/scaling/' + filename
        data = (c['OUT'] / url).read_bytes()
        key = 'artifact/scaling/' + filename
        state = 'Placeholder; execution unverified'
        c['add'](key, label, 'Artifact', description, [CR.FileObject],
                 [{'url': url, 'label': filename + ' (placeholder)'}], state,
                 previewUrl=url, sourceAction='open placeholder file',
                 evidenceScope='current-workflow-draft', path='docs/semantic/' + url,
                 sha256=hashlib.sha256(data).hexdigest(), revision=None)
        c['g'].add((c['uri'](key), HS.sha256, Literal(hashlib.sha256(data).hexdigest())))
        c['g'].add((c['uri'](key), HS.path, Literal('docs/semantic/' + url)))
        c['g'].add((c['uri'](key), SCHEMA.url, URIRef(c['BASE'] + url)))
        edge(steps[index], HS.hasInput if index < 2 else HS.hasOutput, key,
             'template input' if index < 2 else 'expected file', 'Documented plan')
        if index == 4:
            edge(artifact, HS.hasPart, key, 'summary format', 'Documented plan')
        c['entities'][steps[index]].setdefault('primaryFileUrl', url)
        c['entities'][steps[index]]['sourceAction'] = 'open step file (placeholder)'
        c['entities'][steps[index]]['sources'].append({'url': url, 'label': filename + ' (placeholder)'})
        c['g'].add((c['uri'](steps[index]), c['DCT'].source, URIRef(c['BASE'] + url)))
        item['stages'][index]['entities'].append(key)
        item['artifacts'].append(dict(id=key, label=label, url=url, type='cr:FileObject',
                                      status=state, stage=definitions[index][1]))
    item['entities'] = [key for row in item['stages'] for key in row['entities']]
    item['edges'] = c['curated_edges'](item['entities'])
    return [item, *workflows]
