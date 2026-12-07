"""Check the actual Metadata4Ing release and the process/artifact boundary."""
import hashlib
import json
from pathlib import Path
import unittest
from pyshacl import validate
from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef

SITE = Path(__file__).resolve().parents[1]
BASE = 'https://simulation-benchmarks.github.io/hele-shaw-cells-example/'
HS = Namespace(BASE + 'vocabulary.ttl#')
M4I = Namespace('http://w3id.org/nfdi4ing/metadata4ing#')
PROV = Namespace('http://www.w3.org/ns/prov#')
CR = Namespace('http://mlcommons.org/croissant/')
DCAT = Namespace('http://www.w3.org/ns/dcat#')
OBO = Namespace('http://purl.obolibrary.org/obo/')


class Metadata4IngArtifactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(SITE / 'model.ttl')
        cls.ontology = Graph().parse(SITE / 'source/metadata4ing-1.5.0.ttl')
        cls.model = json.loads((SITE / 'data/model.json').read_text())

    def test_used_m4i_terms_exist_in_pinned_release(self):
        used = {term for triple in self.graph for term in triple
                if isinstance(term, URIRef) and str(term).startswith(str(M4I))}
        for term in used:
            self.assertTrue(list(self.ontology.predicate_objects(term)), str(term))
        for term in (CR.FileObject, DCAT.Dataset, M4I.ProcessingStep):
            self.assertIn((term, RDF.type, OWL.Class), self.ontology)
        self.assertIn((M4I.ProcessingStep, RDFS.subClassOf, PROV.Activity), self.ontology)
        self.assertFalse(list(self.ontology.predicate_objects(M4I.ResearchArtifact)))
        audit = json.loads((SITE / 'source/ontology-term-audit.json').read_text())
        self.assertEqual(audit['metadata4ing']['version'], '1.5.0')
        self.assertEqual(audit['metadata4ing']['sha256'], hashlib.sha256(
            (SITE / 'source/metadata4ing-1.5.0.ttl').read_bytes()).hexdigest())

    def test_every_workflow_ends_with_an_artifact_not_an_activity(self):
        raw = (SITE / 'data/graphs.js').read_text(encoding='utf-8')
        graphs = json.loads(raw.removeprefix('window.HELE_SHAW_GRAPHS = ').strip().removesuffix(';'))
        for workflow in self.model['workflows']:
            plan = URIRef(BASE + '#' + workflow['semanticId'])
            self.assertIn((plan, RDF.type, PROV.Plan), self.graph)
            self.assertTrue(any(a['id'] in workflow['stages'][-1]['entities']
                                for a in workflow['artifacts']))
            for artifact in workflow['artifacts']:
                node = URIRef(BASE + '#' + artifact['id'])
                stages = [s for s in workflow['stages'] if artifact['id'] in s['entities']]
                self.assertEqual(len(stages), 1)
                self.assertIn(f'data-entity="{artifact["id"]}"', graphs[workflow['graphKey']]['svg'])
                self.assertTrue((node, RDF.type, CR.FileObject) in self.graph or
                                (node, RDF.type, DCAT.Dataset) in self.graph)
                self.assertNotIn((node, RDF.type, M4I.ProcessingStep), self.graph)
                self.assertNotIn((node, RDF.type, PROV.Activity), self.graph)
                if workflow['slug'] == 'scaling-simulation':
                    step = URIRef(BASE + '#' + stages[0]['entities'][0])
                    predicate = HS.hasInput if stages[0]['id'] in ('setup', 'configure') else HS.hasOutput
                    self.assertIn((step, predicate, node), self.graph)
                else:
                    self.assertIn((plan, HS.hasOutput, node), self.graph)
                self.assertTrue(any(e['target'] == artifact['id'] for e in workflow['edges']))

    def test_dataset_artifact_opens_the_radar_record(self):
        url = URIRef('https://radar4ing.scc.kit.edu/radar/de/dataset/rn142j3zkrm11gm6')
        node = URIRef(BASE + '#radar/deposit')
        self.assertIn((node, DCAT.landingPage, url), self.graph)
        entity = next(e for e in self.model['entities'] if e['id'] == 'radar/deposit')
        self.assertNotEqual(entity.get('navigation'), 'explore')
        self.assertEqual(entity['sources'][0]['url'], str(url))

    def test_actual_outputs_use_m4i_reused_relation_only_for_executions(self):
        for subject in self.graph.subjects(OBO.RO_0002234, None):
            self.assertIn((subject, RDF.type, M4I.ProcessingStep), self.graph)
            self.assertNotIn((subject, RDF.type, PROV.Plan), self.graph)
            self.assertNotIn((subject, RDF.type, HS.ProcessConcept), self.graph)

    def test_mistyping_an_artifact_as_processing_step_fails_profile(self):
        graph = Graph() + self.graph
        graph.add((URIRef(BASE + '#radar/deposit'), RDF.type, M4I.ProcessingStep))
        self.assertFalse(validate(graph, shacl_graph=str(SITE / 'shapes.ttl'), inference='rdfs')[0])
