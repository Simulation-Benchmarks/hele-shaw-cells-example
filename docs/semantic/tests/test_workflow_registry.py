"""Registry changes propagate without editing catalog or archetype renderers."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

SITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SITE / 'tools'))
from workflow_registry import WorkflowRegistry, TEXT_FIELDS


class WorkflowRegistryTest(unittest.TestCase):
    def test_published_metadata_membership_and_rdf_match_registry(self):
        from rdflib import Graph, Namespace, URIRef
        registry = WorkflowRegistry()
        model = json.loads((SITE / 'data/model.json').read_text(encoding='utf-8'))
        graph = Graph().parse(SITE / 'model.ttl')
        dct = Namespace('http://purl.org/dc/terms/')
        base = model['meta']['namespace']
        hs = Namespace(base + 'vocabulary.ttl#')
        self.assertEqual([w['slug'] for w in model['workflows']], list(registry.entries))
        self.assertEqual(model['archetypes'], registry.data['archetypes'])
        entities = {e['id']: e for e in model['entities']}
        for w in model['workflows']:
            spec = registry.entries[w['slug']]
            for key in TEXT_FIELDS:
                self.assertEqual(w[key], spec[key])
            self.assertEqual(w['archetype']['id'], spec['archetype'])
            self.assertEqual(entities[w['semanticId']]['label'], spec['title'])
            self.assertEqual(entities[w['semanticId']]['definition'], spec['summary'])
            self.assertIn((URIRef(entities[w['semanticId']]['uri']), dct.subject,
                           URIRef(base + '#archetype/' + spec['archetype'])), graph)
            service_links = list(graph.objects(URIRef(entities[w['semanticId']]['uri']), hs.usesService))
            self.assertEqual(service_links, [URIRef(base + '#service/' + spec['serviceId'])]
                             if spec['serviceId'] else [])
        for service in model['services']:
            self.assertEqual(service['workflowSlugs'], [w['slug'] for w in registry.entries.values()
                                                      if w['serviceId'] == service['id']])

    def load_modified(self, change):
        data = copy.deepcopy(WorkflowRegistry().data)
        change(data)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'registry.json'
            path.write_text(json.dumps(data), encoding='utf-8')
            return WorkflowRegistry(path)

    def test_invalid_assignments_and_duplicates_fail_early(self):
        for change in [lambda d: d['workflows'].append(d['workflows'][0]),
                       lambda d: d['archetypes'].append(d['archetypes'][0]),
                       lambda d: d['workflows'][0].update(archetype='missing'),
                       lambda d: d['workflows'][0].update(summary=''),
                       lambda d: d['archetypes'][0].update(url='javascript:alert(1)')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.load_modified(change)

    def test_reorder_and_reassignment_need_only_registry_change(self):
        def change(data):
            data['workflows'].reverse()
            data['workflows'][0].update(archetype='alex', title='Updated workflow title', serviceId=None)
        registry = self.load_modified(change)
        generated = [registry.metadata(slug) for slug in reversed(registry.entries)]
        services = [{'id': key} for key in ['jupyter', 'coscine', 'radar']]
        ordered = registry.assemble(generated, services)
        self.assertEqual([w['slug'] for w in ordered], list(registry.entries))
        self.assertEqual(ordered[0]['archetype'], 'alex')
        self.assertEqual(ordered[0]['title'], 'Updated workflow title')
        self.assertFalse(any(ordered[0]['slug'] in s['workflowSlugs'] for s in services))

    def test_missing_extra_builders_unknown_services_and_overrides_fail(self):
        registry = WorkflowRegistry()
        generated = [registry.metadata(slug) for slug in registry.entries]
        services = [{'id': key} for key in ['jupyter', 'coscine', 'radar']]
        for broken in [generated[:-1], generated + [generated[0]],
                       generated + [dict(generated[0], slug='extra')],
                       [dict(generated[0], title='Stale title'), *generated[1:]]]:
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                registry.assemble(broken, services)
        with self.assertRaisesRegex(ValueError, 'Unknown service'):
            registry.assemble(generated, [])
