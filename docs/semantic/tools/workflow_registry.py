"""The editable registry owns workflow metadata, order and assignments.

Semantic builders own stages, evidence and artifacts. They must match this
registry exactly; generated model.json and RDF are never edited by hand.
"""
import copy
import json
import re
from pathlib import Path
from urllib.parse import urlparse

REGISTRY_PATH = Path(__file__).resolve().parents[1] / 'workflow-registry.json'
TEXT_FIELDS = ('title', 'summary', 'caveat', 'persona', 'question', 'start',
               'outcome', 'handover', 'useCaseAction', 'archetypeMapping')


class WorkflowRegistry:
    def __init__(self, path=REGISTRY_PATH):
        self.data = json.loads(Path(path).read_text(encoding='utf-8'))
        self.validate()
        self.archetypes = {a['id']: a for a in self.data['archetypes']}
        self.entries = {w['slug']: w for w in self.data['workflows']}

    def validate(self):
        def require(condition, message):
            if not condition:
                raise ValueError('Workflow registry: ' + message)

        require(self.data.get('version') == 1, 'unsupported version')
        for collection, key in [('archetypes', 'id'), ('workflows', 'slug')]:
            rows = self.data.get(collection)
            require(isinstance(rows, list) and bool(rows), 'missing ' + collection)
            ids = [row.get(key) for row in rows]
            require(all(isinstance(i, str) and re.fullmatch(r'[a-z][a-z0-9-]*', i) for i in ids),
                    'invalid identifier in ' + collection)
            require(len(ids) == len(set(ids)), 'duplicate identifier in ' + collection)
        archetypes = {a['id'] for a in self.data['archetypes']}
        for archetype in self.data['archetypes']:
            for key in ('name', 'focus', 'description', 'url', 'image', 'imageSource'):
                require(isinstance(archetype.get(key), str) and bool(archetype[key].strip()),
                        archetype['id'] + ': missing ' + key)
            for key in ('url', 'imageSource'):
                require(urlparse(archetype[key]).scheme == 'https' and
                        urlparse(archetype[key]).hostname == 'nfdi4ing.de',
                        archetype['id'] + ': expected official HTTPS ' + key)
            require(bool(re.fullmatch(r'assets/archetypes/[a-z0-9.-]+', archetype['image'])),
                    archetype['id'] + ': invalid local image path')
        for workflow in self.data['workflows']:
            require(workflow.get('archetype') in archetypes,
                    workflow['slug'] + ': unknown archetype')
            require('serviceId' in workflow and (workflow['serviceId'] is None or
                    isinstance(workflow['serviceId'], str) and bool(workflow['serviceId'])),
                    workflow['slug'] + ': provide serviceId or null for local workflows')
            for key in TEXT_FIELDS:
                require(isinstance(workflow.get(key), str) and bool(workflow[key].strip()),
                        workflow['slug'] + ': missing ' + key)

    def metadata(self, slug):
        return copy.deepcopy(self.entries[slug])

    def assemble(self, workflows, services):
        """Reject missing/extra builders; derive every service's membership."""
        generated = {w['slug']: w for w in workflows}
        if len(generated) != len(workflows) or generated.keys() != self.entries.keys():
            raise ValueError('Workflow registry and generated plans differ: ' +
                             str(set(generated) ^ set(self.entries)))
        service_ids = {s['id'] for s in services}
        for spec in self.entries.values():
            if spec['serviceId'] is not None and spec['serviceId'] not in service_ids:
                raise ValueError('Unknown service in workflow registry: ' + spec['serviceId'])
            if any(generated[spec['slug']].get(key) != value for key, value in spec.items()):
                raise ValueError('Builder overrides registry metadata: ' + spec['slug'])
        for service in services:
            service['workflowSlugs'] = [w['slug'] for w in self.entries.values()
                                        if w['serviceId'] == service['id']]
        return [generated[slug] for slug in self.entries]
