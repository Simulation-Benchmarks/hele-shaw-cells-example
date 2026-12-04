"""Guard metadata import identity and prevent stale validation evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

SITE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_radar_xml', SITE / 'tools/build_radar_xml.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
NS = {'r': builder.ELEMENTS}


class RadarXmlTest(unittest.TestCase):
    def test_import_preserves_agreed_metadata_without_claiming_a_dataset_doi(self):
        source = json.loads((SITE / 'radar-publication.json').read_text(encoding='utf-8'))
        raw = (SITE / 'data/lifecycle/radar-metadata.xml').read_bytes()
        self.assertEqual(raw, builder.render(source))
        root = ET.fromstring(raw)
        self.assertIsNone(root.find('r:identifier', NS))
        self.assertIsNone(root.find('r:publicationYear', NS))
        self.assertEqual(root.findtext('r:rights/r:controlledRights', namespaces=NS), 'CC BY 4.0 Attribution')
        self.assertEqual([e.text for e in root.findall('r:creators/r:creator/r:creatorName', NS)],
                         ['Zhang, Yao', 'Seibert, Vasiliy'])
        self.assertEqual(root.findtext('r:publishers/r:publisher', namespaces=NS), 'TU Clausthal')
        doi = root.find('r:relatedIdentifiers/r:relatedIdentifier[@relatedIdentifierType="DOI"]', NS)
        self.assertEqual(doi.text, '10.5281/zenodo.20728190')
        self.assertEqual(doi.get('relationType'), 'IsSupplementTo')
        report = json.loads((SITE / 'data/lifecycle/radar-xml-validation.json').read_text())
        self.assertEqual(report['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertFalse(report['fullRadarSchemaValid'])
        self.assertFalse(report['serviceAcceptanceVerified'])
        self.assertTrue(report['draftCheckValid'])

    def test_free_text_is_escaped_and_assigned_identifier_requires_review(self):
        source = json.loads((SITE / 'radar-publication.json').read_text(encoding='utf-8'))
        source['title'] = 'Comparison: A & B < C'
        self.assertEqual(ET.fromstring(builder.render(source)).findtext('r:title', namespaces=NS), source['title'])
        source['identifier'] = '10.0000/not-a-real-doi'
        with self.assertRaises(ValueError):
            builder.render(source)
