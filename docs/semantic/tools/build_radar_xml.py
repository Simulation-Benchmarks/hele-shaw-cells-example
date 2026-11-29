"""Build a separate RADAR metadata import; never change the scientific ZIP.

SPDX-FileCopyrightText: 2026 Vasiliy Seibert
SPDX-License-Identifier: MIT

The primary identifier and publication year belong to RADAR. An import before
identifier assignment is not a complete, XSD-valid published dataset record.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

SITE = Path(__file__).resolve().parents[1]
ELEMENTS = 'http://radar-service.eu/schemas/descriptive/radar/v09/radar-elements'
DATASET = 'http://radar-service.eu/schemas/descriptive/radar/v09/radar-dataset'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
SCHEMA = 'https://www.radar-service.eu/schemas/descriptive/radar/v9.3/'


def render(metadata):
    ET.register_namespace('', ELEMENTS)
    ET.register_namespace('radar', DATASET)
    ET.register_namespace('xsi', XSI)
    root = ET.Element(f'{{{DATASET}}}radarDataset', {
        f'{{{XSI}}}schemaLocation':
        f'{DATASET} {SCHEMA}RadarDataset.xsd {ELEMENTS} {SCHEMA}RadarElements.xsd'})

    def add(parent, name, text=None, **attributes):
        element = ET.SubElement(parent, f'{{{ELEMENTS}}}{name}', attributes)
        element.text = text
        return element

    # Do not invent a DOI, copy the example DOI, or turn a UI ID into a PID.
    if metadata.get('identifier') or metadata.get('publicationYear'):
        raise ValueError('Assigned identifiers require a reviewed export from RADAR')
    root.append(ET.Comment(' Draft import: RADAR assigns the primary identifier and publication year. '))
    related = add(root, 'relatedIdentifiers')
    for item in metadata['relatedIdentifiers']:
        add(related, 'relatedIdentifier', item['relatedIdentifier'],
            relatedIdentifierType=item['relatedIdentifierType'], relationType=item['relationType'])
    creators = add(root, 'creators')
    for person in metadata['creators']:
        creator = add(creators, 'creator')
        for field in ('creatorName', 'givenName', 'familyName'):
            if person.get(field):
                add(creator, field, person[field])
        if person.get('orcid'):
            add(creator, 'nameIdentifier', person['orcid'],
                nameIdentifierScheme='ORCID', schemeURI='https://orcid.org/')
        if person.get('creatorAffiliation'):
            add(creator, 'creatorAffiliation', person['creatorAffiliation'])
    add(root, 'title', metadata['title'])
    descriptions = add(root, 'descriptions')
    add(descriptions, 'description', metadata['description'], descriptionType='Abstract')
    add(descriptions, 'description', metadata['productionYearNote'], descriptionType='Other')
    keywords = add(root, 'keywords')
    for keyword in metadata['keywords']:
        add(keywords, 'keyword', keyword, keywordScheme='Other')
    publishers = add(root, 'publishers')
    for publisher in metadata['publishers']:
        add(publishers, 'publisher', publisher)
    add(root, 'productionYear', metadata['productionYear'])
    add(root, 'language', metadata['language'])
    areas = add(root, 'subjectAreas')
    for item in metadata['subjectAreas']:
        area = add(areas, 'subjectArea')
        for field in ('controlledSubjectAreaName', 'additionalSubjectAreaName'):
            if item.get(field):
                add(area, field, item[field])
    add(root, 'resource', metadata['resource'], resourceType=metadata['resourceType'])
    software = add(root, 'software')
    for item in metadata['software']:
        group = add(software, 'softwareType', type=(
            'Resource Production' if item['softwareName'] == 'OpenFOAM' else 'Resource Processing'))
        add(group, 'softwareName', item['softwareName'], softwareVersion=item['softwareVersion'])
    processing = add(root, 'processing')
    add(processing, 'dataProcessing', metadata['dataProcessing'])
    rights = add(root, 'rights')
    for field in ('controlledRights', 'additionalRights'):
        add(rights, field, metadata['rights'][field])
    holders = add(root, 'rightsHolders')
    for holder in metadata['rightsHolders']:
        add(holders, 'rightsHolder', holder)
    add(root, 'version', metadata['version'])
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'


def build():
    metadata = json.loads((SITE / 'radar-publication.json').read_text(encoding='utf-8'))
    target = SITE / 'data/lifecycle/radar-metadata.xml'
    target.write_bytes(render(metadata))
    print(f'Prepared RADAR XML import: {target.name}; service acceptance unverified')


if __name__ == '__main__':
    build()
