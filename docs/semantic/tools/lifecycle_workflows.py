"""Betty service workflows and RDF plans; never claim unperformed deposits."""
import hashlib
import json
from rdflib import Literal, RDF, RDFS, OWL, URIRef


def integrate(c, inspection, jupyter):
    add, edge, stage, workflow = (c[k] for k in ('add', 'edge', 'stage', 'workflow'))
    HS, PROV, SCHEMA, DCT, M4I = (c[k] for k in ('HS', 'PROV', 'SCHEMA', 'DCT', 'M4I'))
    CR, DCAT, OBO = (c[k] for k in ('CR', 'DCAT', 'OBO'))
    g, vocab, uri = (c[k] for k in ('g', 'vocab', 'uri'))
    radar_deposit = json.loads((c['OUT'] / 'data/lifecycle/radar-deposit-status.json').read_text(encoding='utf-8'))
    radar_url = radar_deposit['datasetUrl']
    local = [{'url': 'data/lifecycle/guide.html', 'label': 'Betty workflow implementation and service guidance'}]
    classes = {
        'WorkflowPlan': (PROV.Plan, 'A reusable workflow specification, distinct from any execution.'),
        'UseCase': (SCHEMA.CreativeWork, 'A persona, objective and expected outcome for a workflow.'),
        'DatasetSnapshot': (SCHEMA.Dataset, 'A selected immutable set of files identified by checksums.'),
        'StorageResource': (SCHEMA.CreativeWork, 'A planned or actual storage resource; evidence status distinguishes them.'),
        'Deposit': (SCHEMA.CreativeWork, 'A dataset deposit description; lifecycle state records whether submission occurred.'),
    }
    for name, (parent, definition) in classes.items():
        for triple in [(HS[name], RDF.type, OWL.Class), (HS[name], RDFS.subClassOf, parent),
                       (HS[name], RDFS.label, Literal(name)), (HS[name], RDFS.comment, Literal(definition))]:
            vocab.add(triple); g.add(triple)
    for name, definition, kind in [
        ('usesService', 'A workflow plan uses this service.', OWL.ObjectProperty),
        ('hasPersona', 'The intended role of a use case, not an actual run attribution.', OWL.ObjectProperty),
        ('hasPlan', 'A use case is addressed by this workflow plan.', OWL.ObjectProperty),
        ('lifecycleState', 'Dataset or deposit lifecycle; independent of evidence availability.', OWL.DatatypeProperty),
        ('expectedOutcome', 'The intended outcome; not a statement of completed execution.', OWL.DatatypeProperty),
    ]:
        for triple in [(HS[name], RDF.type, kind), (HS[name], RDFS.label, Literal(name)),
                       (HS[name], RDFS.comment, Literal(definition))]:
            vocab.add(triple); g.add(triple)

    def entity(key, label, kind, definition, types, status='Documented plan', sources=None, **extra):
        return add(key, label, kind, definition, types, sources or local, status, **extra)

    for key, label in [('vv-engineer', 'V&V engineer'), ('software-user', 'Software user'),
                       ('benchmark-developer', 'Benchmark developer')]:
        entity('persona/' + key, label, 'Concept', 'Betty workflow persona; no individual identity or attribution is implied.', [PROV.Role])
    for key, label, url in [('jupyter', 'NFDI4Ing Jupyter Service', 'https://jupyter.nfdi4ing.de/'),
                            ('coscine', 'Coscine', 'https://nfdi4ing.de/coscine/'),
                            ('radar', 'RADAR4ING', 'https://nfdi4ing.de/radar/')]:
        entity('service/' + key, label, 'Tool', 'Research service used by the corresponding workflow plan.',
               [SCHEMA.Service], 'Service documented', [{'url': url, 'label': label}], navigation='explore')
        g.add((uri('service/' + key), SCHEMA.url, URIRef(url)))

    entity('dataset/recorded-snapshot', 'Recorded results snapshot', 'Dataset',
           'Three configurations, recorded metrics and figures, baseline criteria and provenance. Nine missing measurements remain missing; no fresh solver execution.',
           [DCAT.Dataset, HS.DatasetSnapshot, PROV.Entity], 'Prepared locally',
           [{'url': 'data/lifecycle/manifest.json', 'label': 'File inventory and SHA-256 checksums'}], navigation='explore')
    entity('artifact/evaluation-report', 'Evaluation report', 'Artifact',
           'Portable report over the committed inspection tables. Baseline regression is distinct from experimental validation.',
           [CR.FileObject, PROV.Entity], 'Prepared locally',
           [{'url': 'data/lifecycle/evaluation-report.html', 'label': 'Read the evaluation report'}],
           displayType='Research artifact · cr:FileObject')
    g.add((uri('dataset/recorded-snapshot'), HS.sha256,
           Literal(hashlib.sha256((c['OUT'] / 'data/lifecycle/manifest.json').read_bytes()).hexdigest())))
    entity('artifact/publication-package', 'Publication package', 'Dataset',
           'Deterministic ZIP with the recorded snapshot, notebook, evaluation report, provenance and draft deposit metadata.',
           [CR.FileObject, PROV.Entity], 'Prepared locally',
           [{'url': 'data/lifecycle/hele-shaw-recorded-results.zip', 'label': 'Download the dataset package'}],
           displayType='Research artifact · cr:FileObject')
    entity('profile/coscine', 'Hele-Shaw metadata profile', 'Artifact',
           'Local SHACL profile and example metadata, ready for review/adaptation in Coscine. Not installed in a Coscine resource.',
           [CR.FileObject, PROV.Entity], 'Prepared locally',
           [{'url': 'data/lifecycle/coscine-profile.ttl', 'label': 'Download the proposed SHACL profile'}])
    edge('dataset/recorded-snapshot', HS.hasPart, 'artifact/recorded-metrics', 'includes recorded metrics', 'Source')
    edge('dataset/recorded-snapshot', HS.hasPart, 'artifact/evaluation-report', 'includes evaluation', 'Source')
    edge('artifact/evaluation-report', PROV.wasDerivedFrom, 'artifact/recorded-metrics', 'derived from saved metrics', 'Source')
    edge('artifact/publication-package', PROV.wasDerivedFrom, 'dataset/recorded-snapshot', 'packages snapshot', 'Source')
    edge('dataset/recorded-snapshot', PROV.wasDerivedFrom, 'notebook/walkthrough', 'extracted from saved outputs', 'Source')
    edge('dataset/recorded-snapshot', HS.documents, 'artifact/saved-run', 'documents saved run', 'Source')
    entity('run/verified-inspection', 'Recorded Jupyter analysis run', 'Run',
           'The repository records an authenticated five-cell analysis on 2026-10-25. This activity is separate from the original solver run; no new execution is claimed.',
           [M4I.ProcessingStep, PROV.Activity], 'Recorded verification',
           [{'url': 'jupyter-validation.json', 'label': 'Recorded execution evidence'}], navigation='explore')
    edge('run/verified-inspection', PROV.used, 'artifact/recorded-metrics', 'used saved metrics', 'Recorded verification')
    edge('run/verified-inspection', PROV.used, 'notebook/inspection', 'used notebook', 'Recorded verification')
    edge('artifact/inspection-regression', PROV.wasGeneratedBy, 'run/verified-inspection', 'recorded analysis output', 'Recorded verification')
    edge('run/verified-inspection', OBO.RO_0002233, 'artifact/recorded-metrics', 'has input', 'Recorded verification')
    edge('run/verified-inspection', OBO.RO_0002234, 'artifact/inspection-regression', 'has output', 'Recorded verification')
    entity('method/recorded-analysis', 'Compare recorded benchmark metrics', 'Method',
           'Read saved values, preserve missing measurements, apply the recorded baseline criteria and inspect sensitivity cases.',
           [M4I.Method], 'Implemented')
    entity('software/inspection-environment', 'Verified Python analysis environment', 'Tool',
           'Recorded Hub execution: Python 3.13.11, NumPy 2.3.5, pandas 2.3.3 and Matplotlib 3.10.8. Separate from the OpenFOAM solver environment.',
           [M4I.Tool, SCHEMA.SoftwareApplication], 'Recorded verification',
           [{'url': 'jupyter-validation.json', 'label': 'Runtime versions and execution evidence'}])
    edge('run/verified-inspection', M4I.realizesMethod, 'method/recorded-analysis', 'realizes analysis method', 'Recorded verification')
    edge('run/verified-inspection', M4I.hasEmployedTool, 'software/inspection-environment', 'employed Python environment', 'Recorded verification')

    # All storage/publication steps below are plans, never prov:Activity instances.
    definitions = [
        ('coscine/project', 'Set up collaboration', 'Create a project, obtain storage quota and check access before adding a resource.'),
        ('coscine/describe', 'Choose a metadata profile', 'Review the supplied profile; describe configuration, software revision, file role and units.'),
        ('coscine/upload', 'Upload files and metadata', 'Upload the snapshot to an authorised resource and attach matching metadata.'),
        ('coscine/check', 'Verify the handover', 'Download a sample, verify checksums and check collaborator access.'),
        ('coscine/reuse', 'Reuse the stored snapshot', 'Record the actual resource PID and snapshot manifest, then open Jupyter or prepare publication.'),
        ('radar/select', 'Select a dataset snapshot', 'Select the recorded results package and review its scope and missing measurements.'),
        ('radar/describe', 'Review publication metadata', 'Confirm creators, dataset licence, title, related software and scientific description.'),
        ('radar/upload', 'Create and upload a dataset', 'Sign in with NFDI4ING AAI; a curator must assign a workspace and suitable role.'),
        ('radar/review', 'Submit for curator review', 'Submit the prepared deposit and address feedback from RADAR4ING curators.'),
        ('radar/publish', 'Link the published dataset', 'After approval, record the actual DOI and landing page in the atlas and cite the dataset.'),
    ]
    for key, label, definition in definitions:
        entity('step/' + key, label, 'Process', definition, [HS.ProcessConcept], navigation='explore',
               displayType='Planned action · hs:ProcessConcept')
    for prefix in ('coscine', 'radar'):
        selected = [key for key, _, _ in definitions if key.startswith(prefix)]
        for before, after in zip(selected, selected[1:]):
            edge('step/' + before, HS.precedes, 'step/' + after, 'next planned step', 'Documented plan')

    entity('coscine/resource', 'Coscine resource (planned)', 'Dataset',
           'Project creation succeeded on 29 November 2026, but Web storage has 0 GB allocated. The JARDS application is an unsubmitted draft pending PI qualification, institute and NFDI4ING participation details. No storage resource or upload exists yet.',
           [DCAT.Dataset, HS.StorageResource, PROV.Entity], 'Blocked by storage allocation', navigation='explore',
           displayType='Expected dataset · dcat:Dataset')
    entity('radar/deposit', 'Hele-Shaw dataset in RADAR4ING', 'Dataset',
           'On 29 November 2026 the user reported importing the prepared XML and supplied this dataset URL. Tracked as a draft pending confirmation of review and publication. File upload and a publication DOI remain unverified; access may require RADAR login and workspace permissions.',
           [DCAT.Dataset, HS.Deposit, PROV.Entity], 'Dataset link and XML import reported by user',
           [{'url': radar_url, 'label': 'Open our RADAR dataset'},
            {'url': 'data/lifecycle/radar-deposit-status.json', 'label': 'Recorded deposit status'}],
           displayType='Research artifact · dcat:Dataset',
           sourceAction='open the Hele-Shaw dataset in RADAR4ING')
    g.add((uri('radar/deposit'), SCHEMA.url, URIRef(radar_url)))
    g.add((uri('radar/deposit'), DCAT.landingPage, URIRef(radar_url)))
    entity('artifact/radar-metadata', 'RADAR metadata XML', 'Artifact',
           'The separate metadata import file; the user reports importing it. This does not establish file upload or publication.',
           [CR.FileObject, PROV.Entity], 'XML import reported by user',
           [{'url': 'data/lifecycle/radar-metadata.xml', 'label': 'Download RADAR XML metadata'}],
           displayType='Research artifact · cr:FileObject')
    for key, path in [('artifact/evaluation-report', 'evaluation-report.html'),
                      ('artifact/publication-package', 'hele-shaw-recorded-results.zip'),
                      ('artifact/radar-metadata', 'radar-metadata.xml'),
                      ('profile/coscine', 'coscine-profile.ttl')]:
        g.add((uri(key), SCHEMA.contentUrl, URIRef(c['BASE'] + 'data/lifecycle/' + path)))
        g.add((uri(key), SCHEMA.sha256, Literal(hashlib.sha256((c['OUT'] / 'data/lifecycle' / path).read_bytes()).hexdigest())))
    entity('radar/published-dataset', 'Published dataset (planned)', 'Dataset',
           'Expected citable outcome after curator approval. No DOI or publication is asserted.',
           [SCHEMA.Dataset], 'Not published', navigation='explore')
    for key, state in [('dataset/recorded-snapshot', 'prepared'), ('artifact/publication-package', 'prepared'),
                       ('coscine/resource', 'planned'), ('radar/deposit', radar_deposit['lifecycleState']),
                       ('radar/published-dataset', 'not-published')]:
        g.add((uri(key), HS.lifecycleState, Literal(state)))
        c['entities'][key]['lifecycleState'] = state
    for a, pred, b, label in [
        ('step/coscine/describe', HS.hasInput, 'profile/coscine', 'uses proposed profile'),
        ('step/coscine/upload', HS.hasInput, 'dataset/recorded-snapshot', 'expected input'),
        ('step/coscine/upload', HS.hasOutput, 'coscine/resource', 'expected storage destination'),
        ('step/coscine/reuse', HS.hasOutput, 'dataset/recorded-snapshot', 'identifies selected snapshot'),
        ('step/radar/select', HS.hasInput, 'artifact/publication-package', 'reviews package'),
        ('step/radar/describe', HS.hasInput, 'artifact/radar-metadata', 'uses metadata XML'),
        ('step/radar/upload', HS.hasInput, 'artifact/publication-package', 'expected input'),
        ('step/radar/upload', HS.hasOutput, 'radar/deposit', 'expected deposit'),
        ('step/radar/review', HS.hasInput, 'radar/deposit', 'reviews deposit'),
        ('step/radar/publish', HS.hasOutput, 'radar/published-dataset', 'expected publication'),
        ('step/radar/publish', HS.hasOutput, 'radar/deposit', 'dataset record'),
        ('step/coscine/reuse', HS.hasOutput, 'coscine/resource', 'expected dataset'),
    ]:
        edge(a, pred, b, label, 'Documented plan')

    inspection.update(title='Evaluate benchmark results in Jupyter',
                      persona='V&V engineer or software user',
                      start='Committed results for the reference, refined-mesh and doubled-flow configurations.',
                      outcome='An evaluation with traceable metrics, missing values and comparison decisions.',
                      betty='Prepare & Execute; Visualize & Compare (slide 6, stations 4–5).',
                      question='How do mesh refinement and doubled flow rate change the recorded Hele-Shaw results?',
                      handover='Download the evaluation report and dataset package, then use Coscine for collaboration or RADAR4ING for publication.')
    inspection['actions'].append({'label': 'Read or save evaluation report', 'url': 'data/lifecycle/evaluation-report.html'})
    inspection['note'] += ' The report packages saved evidence; a fresh notebook execution remains separate from the original simulation run.'
    workflows = [inspection]
    for slug, prefix, title, summary, caveat, action, persona, start, outcome, question, betty in [
        ('manage-data', 'coscine', 'Manage and hand over data in Coscine',
         'Describe a benchmark snapshot, store it with its metadata and hand it over to a collaborator.',
         'Upload blocked (29 November 2026): Coscine login and project creation succeeded, but the project has 0 GB of Web storage allocated. JARDS requires a PI with a PhD or equivalent qualification. The PI qualification/title, institute and NFDI4ING participation details remain unconfirmed, so the storage application is saved as a draft and has not been submitted. No dataset was uploaded and no storage resource PID is available.',
         'manage and hand over a documented Hele-Shaw dataset', 'Benchmark developer',
         'A selected snapshot of benchmark inputs, results and provenance.',
         'A verified storage resource, recorded PID and checksum manifest for reuse.',
         'Can a colleague identify the exact configuration and files needed to continue the analysis?',
         'Store & Document (slide 6, station 6).'),
        ('publish-radar', 'radar', 'Publish a benchmark dataset in RADAR4ING',
         'Turn the selected results and evaluation into a reviewed, citable data publication.',
         'Dataset record available (29 November 2026): the user reports importing the prepared XML and supplied the linked RADAR record. Open our RADAR dataset below; login and workspace permissions may be required. File upload, curator approval and publication remain unverified. No dataset DOI has been recorded.',
         'publish a citable dataset of recorded Hele-Shaw benchmark results', 'Benchmark developer',
         'A reviewed dataset snapshot and its evaluation report.',
         'A curator-approved dataset with a real DOI linked to the software and analysis.',
         'Can another researcher cite the evidence and reproduce the recorded comparisons?',
         'Store & Document; Publish & Link (slide 6, stations 6–7). RADAR4ING extends the deck’s publication route.'),
    ]:
        rows = [(key, label, description) for key, label, description in definitions if key.startswith(prefix)]
        stages = [stage(key, label, description, ['step/' + key]) for key, label, description in rows]
        item = workflow(slug, title, summary, caveat, stages, '', [
            {'label': 'Read ' + ('Coscine handover' if prefix == 'coscine' else 'RADAR4ING upload') + ' guide', 'url': 'data/lifecycle/guide.html#' + prefix},
            {'label': 'Download dataset package', 'url': 'data/lifecycle/hele-shaw-recorded-results.zip'},
        ], preview='data/lifecycle/guide.html#' + prefix)
        item.update(useCaseAction=action, persona=persona, start=start, outcome=outcome, question=question,
                    betty=betty, handover='Keep the resource PID, snapshot checksums and publication DOI as distinct identifiers.')
        if prefix == 'coscine':
            item['evidenceState'] = 'blocked'
        else:
            item['actions'].insert(0, {'label': 'Open our RADAR dataset', 'url': radar_url})
        workflows.append(item)
    services = [jupyter,
        dict(id='coscine', name='Coscine', serviceName='Coscine', url='https://coscine.rwth-aachen.de/',
             workflowSlugs=['manage-data'], status='Project created; upload blocked by 0 GB storage allocation',
             summary='Login and project creation were verified on 29 November 2026. The storage application remains an unsubmitted draft pending PI qualification and affiliation details. See the workflow for the recorded blocker.'),
        dict(id='radar', name='RADAR4ING', serviceName='RADAR4ING', url=radar_url,
             workflowSlugs=['publish-radar'], status='Dataset link available; XML import reported by user',
             summary='Open the Hele-Shaw dataset record in RADAR4ING. Login and workspace permissions may be required. File upload, review and publication are not yet verified; no dataset DOI is recorded.'),
    ]
    for item, service in zip(workflows, services):
        slug = item['slug']
        plan = entity('workflow/' + slug, item['title'], 'Plan', item['summary'], [HS.WorkflowPlan, PROV.Plan], navigation='explore', displayType='Workflow plan · prov:Plan')
        usecase = entity('use-case/' + slug, item['question'], 'Task', item['outcome'], [HS.UseCase], navigation='explore')
        edge(plan, HS.usesService, 'service/' + service['id'], 'uses service', 'Documented plan')
        edge(usecase, HS.hasPlan, plan, 'addressed by workflow', 'Documented plan')
        personas = ['vv-engineer', 'software-user'] if slug == 'inspect-results' else ['benchmark-developer']
        for persona in personas:
            edge(usecase, HS.hasPersona, 'persona/' + persona, 'intended role', 'Documented plan')
        for identifier in item['entities']:
            edge(plan, HS.hasPart, identifier, 'includes planned stage', 'Documented plan')
        g.add((uri(plan), HS.expectedOutcome, Literal(item['outcome'])))
        item['semanticId'] = plan
    edge('workflow/inspect-results', HS.hasOutput, 'artifact/evaluation-report', 'evaluation deliverable', 'Documented plan')
    edge('workflow/manage-data', HS.hasInput, 'dataset/recorded-snapshot', 'selected snapshot', 'Documented plan')
    edge('workflow/publish-radar', HS.hasInput, 'artifact/publication-package', 'publication input', 'Documented plan')
    edge('workflow/publish-radar', HS.hasOutput, 'radar/deposit', 'dataset deliverable', 'Documented plan')
    edge('workflow/manage-data', HS.hasOutput, 'coscine/resource', 'expected deliverable', 'Documented plan')
    edge('notebook-section/inspection/stage-5', HS.documents, 'artifact/evaluation-report', 'documented in report', 'Implemented')
    # Artifact nodes are displayed alongside the five stages, not as extra actions.
    # Plans retain their five members; output entities are connected separately.
    artifact_specs = {
        'inspect-results': ('artifact/evaluation-report', 'data/lifecycle/evaluation-report.html', 'Prepared report over recorded results'),
        'manage-data': ('coscine/resource', 'data/lifecycle/guide.html#coscine', 'Expected artifact; storage allocation blocked'),
        'publish-radar': ('radar/deposit', radar_url, 'Dataset record available; publication unverified'),
    }
    for item in workflows:
        key, url, status = artifact_specs[item['slug']]
        artifact = c['entities'][key]
        item['artifacts'] = [dict(id=key, label=artifact['label'], url=url,
                                 type='cr:FileObject' if item['slug'] == 'inspect-results' else 'dcat:Dataset', status=status)]
        item['stages'][-1]['entities'].append(key)
        if item['slug'] == 'publish-radar':
            item['stages'][0]['entities'].append('artifact/publication-package')
            item['stages'][1]['entities'].append('artifact/radar-metadata')
        if item['slug'] == 'manage-data':
            item['stages'][1]['entities'].append('profile/coscine')
        item['entities'] = [key for stage in item['stages'] for key in stage['entities']]
        item['edges'] = c['curated_edges'](item['entities'])
    return workflows, services
