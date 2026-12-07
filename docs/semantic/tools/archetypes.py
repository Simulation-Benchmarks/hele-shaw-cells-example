"""Explicit project workflow assignments and official NFDI4ING references."""
from rdflib import URIRef

def annotate(c, workflows):
    for slug, info in c['registry'].archetypes.items():
        key = 'archetype/' + slug
        c['add'](key, 'NFDI4ING archetype ' + info['name'], 'Concept',
                 info['focus'] + '. Workflow assignment is the project maintainers\' classification.',
                 [c['SCHEMA'].DefinedTerm], [{'url': info['url'], 'label': 'Official NFDI4ING archetype'}],
                 'Project classification', previewUrl=info['url'])
        c['g'].add((c['uri'](key), c['SCHEMA'].url, URIRef(info['url'])))
    for workflow in workflows:
        slug = workflow['archetype']
        workflow['archetype'] = dict(c['registry'].archetypes[slug])
        c['edge'](workflow['semanticId'], c['DCT'].subject, 'archetype/' + slug,
                  'assigned archetype', 'Project classification')
