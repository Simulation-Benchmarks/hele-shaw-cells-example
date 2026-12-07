"""Service workflow semantics, pilot-package integrity and publication gates."""
import hashlib
import json
from pathlib import Path
import unittest
import zipfile

from bs4 import BeautifulSoup
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, URIRef

SITE = Path(__file__).resolve().parents[1]
DATA = SITE / 'data/lifecycle'
BASE = 'https://simulation-benchmarks.github.io/hele-shaw-cells-example/'
HS = Namespace(BASE + 'vocabulary.ttl#')
PROV = Namespace('http://www.w3.org/ns/prov#')


class LifecycleTest(unittest.TestCase):
    def test_archetype_assignments_and_scaling_step_files(self):
        model = json.loads((SITE / 'data/model.json').read_text())
        registry = json.loads((SITE / 'workflow-registry.json').read_text())
        assignments = {w['slug']: w['archetype'] for w in registry['workflows']}
        entities = {e['id']: e for e in model['entities']}
        for workflow in model['workflows']:
            expected = assignments[workflow['slug']]
            self.assertEqual(workflow['archetype']['id'], expected)
            self.assertTrue((SITE / workflow['archetype']['image']).is_file())
            self.assertTrue(workflow['archetype']['url'].startswith('https://nfdi4ing.de/'))
        scaling = next(w for w in model['workflows'] if w['slug'] == 'scaling-simulation')
        self.assertEqual(len(scaling['artifacts']), 7)
        for stage in scaling['stages']:
            step = entities[stage['entities'][0]]
            self.assertTrue((SITE / step['primaryFileUrl']).is_file())
            files = [entities[key] for key in stage['entities']
                     if entities[key].get('evidenceScope') == 'current-workflow-draft']
            self.assertTrue(files, stage['id'])
            for entry in files:
                self.assertEqual(entry['status'], 'Placeholder; execution unverified')
                self.assertIsNone(entry['revision'])
                data = (SITE / entry['previewUrl']).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), entry['sha256'])
                self.assertTrue(any(e['source'] == step['id'] and e['target'] == entry['id']
                                    for e in scaling['edges']))
        summary = json.loads((SITE / 'data/scaling/scaling_summary.json').read_text())
        self.assertTrue(summary['execution_verified'])
        self.assertEqual([r['n_processes'] for r in summary['rows']], [1, 2, 4])
        self.assertEqual(len(summary['rows']), len((SITE / 'data/scaling/scaling_summary.csv').read_text().splitlines()) - 1)

    def test_local_and_service_workflows_are_rdf_plans(self):
        model = json.loads((SITE / 'data/model.json').read_text())
        graph = Graph().parse(SITE / 'model.ttl')
        registry = json.loads((SITE / 'workflow-registry.json').read_text())
        self.assertEqual([w['slug'] for w in model['workflows']],
                         [w['slug'] for w in registry['workflows']])
        self.assertEqual({s['id'] for s in model['services']},
                         {w['serviceId'] for w in registry['workflows'] if w['serviceId']})
        for workflow in model['workflows']:
            plan = URIRef(BASE + '#' + workflow['semanticId'])
            self.assertIn((plan, RDF.type, PROV.Plan), graph)
            self.assertNotIn((plan, RDF.type, PROV.Activity), graph)
            for field in ('persona', 'question', 'start', 'outcome', 'archetype', 'archetypeMapping'):
                self.assertTrue(workflow[field])
        actual = URIRef(BASE + '#run/verified-inspection')
        self.assertIn((actual, RDF.type, PROV.Activity), graph)
        self.assertTrue(list(graph.objects(actual, PROV.used)))

    def test_scaling_sources_and_expected_outputs_are_not_historic_run_evidence(self):
        model = json.loads((SITE / 'data/model.json').read_text())
        manifest = json.loads((SITE / 'source/source-manifest.json').read_text())
        files = {f['path']: f for f in manifest['files']}
        self.assertNotEqual(manifest['revision'], manifest['implementationRevision'])
        for path in ('openfoam/run_simulation.py', 'openfoam/run_benchmark.py',
                     'openfoam/case_template/system/decomposeParDict.template'):
            self.assertEqual(files[path]['revision'], manifest['implementationRevision'])
            self.assertIn(manifest['implementationRevision'], files[path]['url'])
        self.assertEqual(files['notebooks/Simulation_Walkthrough.ipynb']['revision'], manifest['revision'])
        graph = Graph().parse(SITE / 'model.ttl')
        plan = URIRef(BASE + '#workflow/scaling-simulation')
        self.assertFalse(list(graph.objects(plan, HS.usesService)))
        scaling = next(w for w in model['workflows'] if w['slug'] == 'scaling-simulation')
        self.assertNotIn('artifact/saved-run', scaling['entities'])
        for entity in model['entities']:
            if entity['id'].startswith(('step/scaling/', 'variable/scaling/')):
                self.assertTrue(entity['sources'] and entity['uri'] and entity['definition'])
                self.assertNotIn('prov:Activity', entity['types'])

    def test_unperformed_remote_operations_do_not_claim_execution_or_identifiers(self):
        graph = Graph().parse(SITE / 'model.ttl')
        schema = Namespace('https://schema.org/')
        for name in ('coscine/resource', 'radar/deposit', 'radar/published-dataset'):
            node = URIRef(BASE + '#' + name)
            self.assertFalse(list(graph.objects(node, PROV.wasGeneratedBy)))
            self.assertFalse(list(graph.objects(node, schema.identifier)))
            self.assertTrue(list(graph.objects(node, HS.lifecycleState)))
        status = json.loads((DATA / 'package-status.json').read_text())
        self.assertFalse(status['uploadExecuted'])
        self.assertIsNone(status['radarDoi'])
        self.assertIsNone(status['coscineResourcePid'])
        deposit = json.loads((DATA / 'radar-deposit-status.json').read_text())
        self.assertEqual(status['radarDepositUrl'], deposit['datasetUrl'])
        self.assertIn((URIRef(BASE + '#radar/deposit'), schema.url, URIRef(deposit['datasetUrl'])), graph)
        self.assertIn((URIRef(BASE + '#radar/deposit'), HS.lifecycleState, Literal('draft')), graph)

    def test_publication_state_without_remote_evidence_fails_shacl(self):
        graph = Graph().parse(SITE / 'model.ttl')
        graph.remove((URIRef(BASE + '#radar/deposit'), Namespace('https://schema.org/').url, None))
        graph.set((URIRef(BASE + '#radar/deposit'), HS.lifecycleState, Literal('published')))
        conforms, _, _ = validate(graph, shacl_graph=str(SITE / 'shapes.ttl'), inference='rdfs')
        self.assertFalse(conforms)

    def test_package_bytes_match_inventory_and_preserve_notebook(self):
        status = json.loads((DATA / 'package-status.json').read_text())
        path = DATA / status['archive']
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), status['sha256'])
        self.assertEqual(path.stat().st_size, status['bytes'])
        manifest = json.loads((DATA / 'manifest.json').read_text())
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()), {f['path'] for f in manifest['files']} | {'manifest.json'})
            self.assertEqual(archive.read('manifest.json'), (DATA / 'manifest.json').read_bytes())
            for record in manifest['files']:
                raw = archive.read(record['path'])
                self.assertEqual(len(raw), record['bytes'])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), record['sha256'])
            self.assertEqual(archive.read('analysis/inspect_results.ipynb'),
                             (SITE / 'notebooks/inspect_results.ipynb').read_bytes())
        report = json.loads((DATA / 'evaluation-report.json').read_text())
        self.assertEqual(report['missingMetricEntries'], 9)
        self.assertFalse(report['simulationExecuted'])
        self.assertEqual([(r['PASS'], r['FAIL'], r['SKIP']) for r in report['comparisonSummary']],
                         [('4', '0', '3'), ('2', '2', '3'), ('3', '1', '3')])

    def test_coscine_profile_validates_example_and_rejects_missing_checksum(self):
        graph = Graph().parse(DATA / 'coscine-example.ttl')
        shapes = str(DATA / 'coscine-profile.ttl')
        self.assertTrue(validate(graph, shacl_graph=shapes)[0])
        graph.remove((None, HS.sha256, None))
        self.assertFalse(validate(graph, shacl_graph=shapes)[0])

    def test_package_report_links_resolve_inside_archive(self):
        from urllib.parse import urlsplit
        with zipfile.ZipFile(DATA / 'hele-shaw-recorded-results.zip') as archive:
            doc = BeautifulSoup(archive.read('evaluation-report.html'), 'html.parser')
            for tag in doc.select('[href]'):
                url = urlsplit(tag['href'])
                if not url.scheme and url.path:
                    self.assertIn(url.path, archive.namelist())

    def test_guide_and_report_local_links_and_headings_exist(self):
        from urllib.parse import urlsplit, unquote
        for page in DATA.glob('*.html'):
            doc = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
            self.assertEqual(len(doc.find_all('h1')), 1)
            for tag in doc.select('[href]'):
                url = urlsplit(tag['href'])
                if url.scheme or not url.path:
                    continue
                target = (page.parent / unquote(url.path)).resolve()
                self.assertTrue(target.is_relative_to(SITE))
                self.assertTrue(target.is_file(), tag['href'])
                if url.fragment and target.suffix == '.html' and target.name != 'index.html':
                    linked = BeautifulSoup(target.read_text(encoding='utf-8'), 'html.parser')
                    self.assertIsNotNone(linked.find(id=unquote(url.fragment)), tag['href'])


if __name__ == '__main__':
    unittest.main()
