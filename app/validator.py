"""The gates a generated workspace must pass before it is reported as written.

`Test-Alp` from `scripts/AlpEdit.ps1` had seven gates. The same seven are here, plus three
that only a byte-preserving writer can offer:

    well-formed            the saved bytes parse and the root is <AnyLogicWorkspace>
    unique ids             no duplicated <Id> anywhere
    unique block names     no duplicated <Name> inside a class
    references resolve     every connector names a block that exists in its class
    ports legal            every port occurs in the harvested port vocabulary
    block classes known    every block class is in the catalog or is a model-local agent
    experiment target      every experiment points at a class of this workspace
    parameters preserved   a cloned block still declares exactly the parameters its donor did
    templates untouched    every template still has the sha256 recorded in catalog/index.json
    donor fidelity         no line of the donor changed outside a block, a connector or the
                           model identity / experiment elements

A failing gate is data, not an exception: `validate()` returns a list the documents print,
and the CLI turns any failure into exit code 1.
"""

from __future__ import annotations

import difflib

from . import jsonio
from .alpdoc import AlpDoc, AlpError


def gate(name, ok, detail):
    return {'gate': name, 'ok': bool(ok), 'detail': detail}


def validate(doc, catalog, donor=None):
    """Run every gate over an open, edited document."""
    try:
        reparsed = AlpDoc(doc.to_bytes(), path=doc.path)
    except AlpError as exc:
        return [gate('well-formed', False, str(exc))]
    results = [gate('well-formed', True, 'serialized workspace parses as XML')]
    results.append(_unique_ids(reparsed))
    results.append(_unique_block_names(reparsed))
    results.append(_references(reparsed))
    results.append(_ports(reparsed, catalog))
    results.append(_classes_known(reparsed, catalog))
    results.append(_experiment_target(reparsed))
    if donor is not None:
        results.append(_parameters_preserved(reparsed, donor))
    results.append(_templates_untouched(catalog))
    if donor is not None:
        results.append(_fidelity(reparsed, donor))
    return results


def class_nodes(doc):
    """Every `<ActiveObjectClass>` of the workspace."""
    return doc.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass')


def _block_types(doc, agent_class):
    types = {}
    for block in doc.blocks(agent_class):
        holder = block.child('ActiveObjectClass')
        types[block.child_text('Name')] = holder.child_text('ClassName') if holder else None
    return types


def _reference(node, tag):
    child = node.child(tag)
    return None if child is None else child.child_text('ItemName')


def _unique_ids(doc):
    seen = set()
    duplicates = []
    for node in doc.find_all('Id'):
        text = (node.text() or '').strip()
        if not text:
            continue
        if text in seen:
            duplicates.append(text)
        else:
            seen.add(text)
    detail = (f'{len(seen)} ids, all unique' if not duplicates
              else 'duplicates: ' + ', '.join(sorted(set(duplicates))))
    return gate('unique ids', not duplicates, detail)


def _unique_block_names(doc):
    issues = []
    for agent_class in class_nodes(doc):
        class_name = agent_class.child_text('Name')
        names = []
        for block in doc.blocks(agent_class):
            name = block.child_text('Name')
            if name in names:
                issues.append(f'{class_name}/{name}')
            names.append(name)
    detail = ('unique inside every class' if not issues
              else 'duplicates: ' + ', '.join(issues))
    return gate('unique block names', not issues, detail)


def _references(doc):
    issues = []
    for agent_class in class_nodes(doc):
        class_name = agent_class.child_text('Name')
        names = set(_block_types(doc, agent_class))
        for connector in doc.connectors(agent_class):
            connector_id = connector.child_text('Id')
            for side in ('Source', 'Target'):
                found = _reference(connector, f'{side}EmbeddedObjectReference')
                if found not in names:
                    issues.append(f'connector {connector_id} {side} -> {found!r} '
                                  f'(not a block of {class_name})')
    detail = ('every connector names an existing block' if not issues
              else '; '.join(issues))
    return gate('references resolve', not issues, detail)


def _ports(doc, catalog):
    issues = []
    for agent_class in class_nodes(doc):
        types = _block_types(doc, agent_class)
        for connector in doc.connectors(agent_class):
            connector_id = connector.child_text('Id')
            for side in ('Source', 'Target'):
                block_ref = _reference(connector, f'{side}EmbeddedObjectReference')
                port_ref = _reference(connector, f'{side}ConnectableItemReference')
                legal = catalog.all_ports(types.get(block_ref)) if types.get(block_ref) else []
                if legal and port_ref not in legal:
                    issues.append(f'connector {connector_id} {side} port {port_ref!r} on '
                                  f'{types.get(block_ref)}/{block_ref}')
    detail = ('every port is in the harvested vocabulary' if not issues
              else '; '.join(issues))
    return gate('ports legal', not issues, detail)


def _classes_known(doc, catalog):
    known = set(catalog.classes())
    local = set(catalog.model_local_classes())
    local.update({node.child_text('Name') for node in class_nodes(doc)})
    issues = []
    for agent_class in class_nodes(doc):
        class_name = agent_class.child_text('Name')
        for name, block_type in _block_types(doc, agent_class).items():
            if block_type and block_type not in known and block_type not in local:
                issues.append(f'{class_name}/{name} -> {block_type}')
    detail = ('every block class is in the catalog' if not issues
              else '; '.join(issues))
    return gate('block classes known', not issues, detail)


def _experiment_target(doc):
    ids = {node.child_text('Id') for node in class_nodes(doc)}
    issues = []
    for experiment in doc.select('/AnyLogicWorkspace/Model/Experiments/*'):
        target = experiment.get('ActiveObjectClassId')
        if target and target not in ids:
            issues.append(f'experiment <{experiment.tag}> -> {target}')
    detail = ('experiments point at an existing class' if not issues
              else '; '.join(issues))
    return gate('experiment target', not issues, detail)


def _parameters_preserved(doc, donor):
    """A clone may lose a value, never a parameter declaration."""
    issues = []
    for agent_class in class_nodes(doc):
        for block in doc.blocks(agent_class):
            name = block.child_text('Name')
            if name not in donor['blocks']:
                continue
            donor_names = donor['blocks'][name]
            parameters = block.child('Parameters')
            names = ([node.child_text('Name') for node in
                      parameters.children_tagged('Parameter')] if parameters else [])
            if names != donor_names:
                missing = [item for item in donor_names if item not in names]
                extra = [item for item in names if item not in donor_names]
                issues.append(f'{name}: missing {missing or "none"}, added {extra or "none"}')
    detail = ('every cloned block declares the donor parameter set' if not issues
              else '; '.join(issues))
    return gate('parameters preserved', not issues, detail)


def _templates_untouched(catalog):
    issues = []
    for template in catalog.templates:
        path = catalog.template_path(template)
        actual = jsonio.sha256_file(path)
        expected = str(template.get('sha256', '')).upper()
        if expected and actual != expected:
            issues.append(f'{template.get("file")} ({actual[:12]}... != {expected[:12]}...)')
    detail = (f'{len(catalog.templates)} templates match catalog/index.json' if not issues
              else 'changed on disk: ' + '; '.join(issues))
    return gate('templates untouched', not issues, detail)


def owner_lines(doc):
    """Line numbers of everything the generator is allowed to touch in a donor."""
    allowed = set()
    for node in doc.nodes:
        if node.tag not in ('EmbeddedObject', 'Connector', 'Name', 'JavaPackageName',
                            'PackageName', 'SeedValue', 'FinalTime'):
            continue
        if node.tag == 'Name' and (node.parent is None
                                   or node.parent.tag not in ('Model', 'EmbeddedObject')):
            continue
        allowed.update(range(doc.line_of(node.start), doc.line_of(node.end) + 1))
    return allowed


def _fidelity(doc, donor):
    """Compare line by line with the donor; nothing outside the allowed spans may move."""
    before = donor['text'].split(b'\r\n')
    after = doc.to_bytes().split(b'\r\n')
    allowed = donor['lines']
    offenders = []
    matcher = difflib.SequenceMatcher(None, before, after, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ('equal', 'insert'):
            continue
        for position in range(i1, i2):
            if position not in allowed:
                offenders.append(f'line {position + 1}: {before[position][:60]!r}')
    detail = ('only blocks, connectors and model identity lines changed'
              if not offenders else '; '.join(offenders[:5]))
    return gate('donor fidelity', not offenders, detail)


def donor_snapshot(path):
    """What the gates need to remember about a donor file."""
    doc = AlpDoc.open(path)
    blocks = {}
    for agent_class in class_nodes(doc):
        for block in doc.blocks(agent_class):
            parameters = block.child('Parameters')
            blocks[block.child_text('Name')] = (
                [node.child_text('Name') for node in
                 parameters.children_tagged('Parameter')] if parameters else [])
    return {'path': path, 'text': jsonio.read_bytes(path), 'blocks': blocks,
            'lines': owner_lines(doc)}
