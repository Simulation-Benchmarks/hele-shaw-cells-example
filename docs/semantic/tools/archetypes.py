"""Explicit project workflow assignments and official NFDI4ING references."""
from rdflib import Literal, URIRef

ARCHETYPES = {
    'betty': dict(name='Betty', focus='Research software engineering',
                  url='https://nfdi4ing.de/home/25_services/25_researchsoftwareengineering/',
                  image='assets/archetypes/betty.jpg',
                  imageSource='https://nfdi4ing.de/wp-content/uploads/2024/09/Betty_mitHintergrund-300x300.jpg'),
    'doris': dict(name='Doris', focus='High-performance measurement & computation',
                  url='https://nfdi4ing.de/home/25_services/25_highperformancecomputing/',
                  image='assets/archetypes/doris.jpg',
                  imageSource='https://nfdi4ing.de/wp-content/uploads/2024/09/Doris_mitHintergrund-300x300.jpg'),
}


def annotate(c, workflows):
    for slug, info in ARCHETYPES.items():
        key = 'archetype/' + slug
        c['add'](key, 'NFDI4ING archetype ' + info['name'], 'Concept',
                 info['focus'] + '. Workflow assignment is the project maintainers\' classification.',
                 [c['SCHEMA'].DefinedTerm], [{'url': info['url'], 'label': 'Official NFDI4ING archetype'}],
                 'Project classification', previewUrl=info['url'])
        c['g'].add((c['uri'](key), c['SCHEMA'].url, URIRef(info['url'])))
    for workflow in workflows:
        slug = 'doris' if workflow['slug'] == 'scaling-simulation' else 'betty'
        workflow['archetype'] = dict(id=slug, **ARCHETYPES[slug])
        workflow['archetypeMapping'] = (workflow.pop('betty', '') if slug == 'betty'
                                         else 'Prepare the HPC runtime; execute and compare parallel simulations.')
        c['edge'](workflow['semanticId'], c['DCT'].subject, 'archetype/' + slug,
                  'assigned archetype', 'Project classification')
