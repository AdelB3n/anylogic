"""Apply an operation plan to a copy of a donor template.

The port of `scripts/AlpEdit.ps1`. Every mutation is one of four things, and all four are
`splice on the original bytes` through `app.alpdoc`:

    clone a real block        cut an existing `<EmbeddedObject>` out of a donor `.alp`,
                              rename it, move it, and paste it into the target
    clone a real connector    the same with a `<Connector>` that already exists
    rewrite a value           the text of an element that exists (id, name, X, Y,
                              `<Code>`, `<Unit>`, `<ItemName>`, the model name)
    remove an element         the blocks and connectors the donor started with

Nothing is created from scratch: no tag, no attribute and no id that was not already in a
real file. Two consequences worth knowing:

* a parameter can only be written when the cloned block already declares it **with a
  `<Value>`**; a parameter or an action hook that the donor leaves empty is refused with a
  message instead of inventing `<Value>` markup, because the exact shape AnyLogic writes
  for those has never been observed in `templates/`;
* blocks and connectors are cloned from the *first* template that contains the class
  (`catalog.prototype`), which is why the plan lists the donor instance of every block.

Structural edits (append/remove) re-index the document, so the builder always looks
nodes up again after one - see `AlpDoc._reindex`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from . import jsonio
from .alpdoc import AlpDoc, AlpError, reindent
from .catalog import CatalogError
from .planner import Plan
from .spec import TIME_UNITS
from . import validator

PROCESS_LIBRARY = 'com.anylogic.libraries.processmodeling'


def resolve_unit(text):
    """`minutes`, `MINUTE`, `Minute` -> the AnyLogic enum `MINUTE`; None when unknown.

    The specification, the catalog and the workspace spell the same unit three ways
    (`minutes`, `Minute`, `MINUTE`), so every comparison goes through this instead of
    comparing raw text - `'minutes' != 'Minute'` was reporting a unit mismatch on models
    that were already correct.
    """
    if not text:
        return None
    key = str(text).strip().lower()
    if key in TIME_UNITS:
        return TIME_UNITS[key]
    upper = key.upper()
    return upper if upper in set(TIME_UNITS.values()) else None


class BuilderError(RuntimeError):
    """The plan cannot be applied without inventing XML; the message says what is missing."""


class Builder:
    """Applies one `Plan` to a copy of its donor template."""

    def __init__(self, plan, layout=None, donor_root=None):
        from utilities import layout as layout_module

        self.plan: Plan = plan
        self.catalog = plan.catalog
        self.layout = layout or layout_module.load(plan.catalog.root)
        self.donor_root = donor_root or os.path.join(plan.catalog.root, 'templates')
        self.log = []
        self.doc = None
        self._donors = {}
        self._value_shapes = {}
        self._donor_params = {}
        self.notes = []
        self._connector_chunk = None
        self.main_class = 'Main'

    # ---------------------------------------------------------------- donors
    def donor(self, template_file):
        """An open, read-only `AlpDoc` for a donor `.alp`, cached per run."""
        key = template_file.replace('/', os.sep)
        if key not in self._donors:
            path = os.path.join(self.donor_root, key)
            self._donors[key] = AlpDoc.open(path)
        return self._donors[key]

    def _donor_block(self, reference):
        """The `<EmbeddedObject>` a `file.alp::block` reference points at."""
        template_file, _, block_name = reference.partition('::')
        donor = self.donor(template_file)
        agent_class = self._donor_class(donor, block_name, template_file)
        node = donor.block(agent_class, block_name)
        if node is None:
            raise BuilderError(f'{template_file}: block {block_name!r} not found')
        return donor, node

    @staticmethod
    def _donor_class(donor, block_name, template_file):
        for agent_class in donor.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                        'ActiveObjectClass'):
            if donor.block(agent_class, block_name) is not None:
                return agent_class
        raise BuilderError(f'{template_file}: no class contains block {block_name!r}')

    def _donor_connector(self, template_file):
        donor = self.donor(template_file)
        for agent_class in donor.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                       'ActiveObjectClass'):
            found = donor.connectors(agent_class)
            if found:
                return donor, found[0]
        raise BuilderError(f'{template_file}: no <Connector> to clone; the donor has no '
                           f'process flow')

    # ---------------------------------------------------------------- lookups
    def agent_class(self):
        """The root `<ActiveObjectClass>` the plan writes into (`Main`)."""
        for node in self.doc.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                    'ActiveObjectClass'):
            if node.child_text('Name') == self.main_class:
                return node
        raise BuilderError(f'{self.doc.path}: class {self.main_class!r} not found')

    def block(self, name):
        node = self.doc.block(self.agent_class(), name)
        if node is None:
            raise BuilderError(f'{self.doc.path}: block {name!r} does not exist after the '
                               f'clone step')
        return node

    def child_indent(self, container):
        """The indentation a child of `container` must use."""
        if container.children:
            return self.doc.indent_of(container.children[0])
        return self.doc.indent_of(container) + self.doc.indent_unit

    # ---------------------------------------------------------------- ids
    def _reset_ids(self):
        highest = 0
        for node in self.doc.find_all('Id'):
            try:
                highest = max(highest, int((node.text() or '0').strip()))
            except ValueError:
                continue
        self._next_id = highest + 1

    def take_id(self):
        """A fresh id: max(existing) + 1, exactly the scheme AlpEdit.ps1 used."""
        value = str(self._next_id)
        self._next_id += 1
        return value

    def unit_for(self, planned):
        """Map a planned time unit onto one that occurs in `templates/`, or give up.

        `HOUR`, `MINUTE` and `SECOND` are the only `<Unit Class="TimeUnits">` values the
        library contains. A unit outside that list is not written at all - the block keeps
        the unit the donor gave it - and the mismatch is noted for the validation report.
        """
        if not planned:
            return None
        wanted = str(planned).strip().upper()
        known = self.catalog.time_units()
        for unit in known:
            if unit.upper() == wanted:
                return unit
        self.note(f'time unit {planned!r} does not occur in templates/ '
                  f'({", ".join(known) or "none"}); the donor unit is kept')
        return None

    def note(self, message):
        """Record something the operator must know (surfaced in VALIDATION.md)."""
        if message not in self.notes:
            self.notes.append(message)
            self.log.append('note: ' + message)

    def check_model_time_unit(self):
        """Warn only when the generated project really ends up on another unit."""
        model = self.doc.first('/AnyLogicWorkspace/Model')
        current = model.child_text('ModelTimeUnit') if model else None
        settings = self.plan.spec.settings
        if not current:
            return
        # `settings.time_unit` is the resolved enum (`MINUTE`); the workspace spells the
        # same unit `Minute`, so both sides are resolved before they are compared.
        wanted = resolve_unit(settings.time_unit or settings.time_unit_text)
        if wanted and wanted == resolve_unit(current):
            return
        if wanted is None:
            known = self.catalog.model_time_units()
            self.note(f'model time unit stays {current!r}: {settings.time_unit_text!r} is not '
                      f'one of the units the templates declare ({", ".join(known)}) - set it '
                      f'in AnyLogic project properties')
        else:
            self.note(f'model time unit is {current!r} in the donor and '
                      f'{settings.time_unit_text!r} in the specification - set it in '
                      f'AnyLogic project properties')

    # ---------------------------------------------------------------- steps
    def _set_identity(self):
        model = self.doc.require('/AnyLogicWorkspace/Model')
        name = model.child('Name')
        if name is not None:
            self.doc.replace_text(name, self.plan.model_name)
        package = model.child('JavaPackageName')
        if package is not None and not package.self_closing:
            self.doc.replace_text(package, self.plan.java_package)
        # every reference to a model-local class follows the package; library packages
        # (com.anylogic.*) keep theirs
        for node in self.doc.find_all('PackageName'):
            if node.self_closing or node is package:
                continue
            text = (node.text() or '').strip()
            if not text or text.startswith('com.anylogic.'):
                continue
            self.doc.replace_text(node, self.plan.java_package)
        self.log.append(f'model identity: {self.plan.model_name} / {self.plan.java_package}')

    def _clear_flow(self):
        """Empty the class, keeping one connector as the template for new ones."""
        agent_class = self.agent_class()
        connectors = self.doc.connectors(agent_class)
        if connectors:
            self._connector_chunk = self.doc.slice(connectors[0])
            self._connector_indent = self.doc.indent_of(connectors[0])
            self._connector_unit = self.doc.indent_unit
        removed_connectors = 0
        while True:
            current = self.doc.connectors(self.agent_class())
            if not current:
                break
            self.doc.remove_element(current[0])
            removed_connectors += 1
        removed_blocks = 0
        while True:
            current = self.doc.blocks(self.agent_class())
            if not current:
                break
            self.doc.remove_element(current[0])
            removed_blocks += 1
        self.log.append(f'cleared {removed_blocks} block(s) and {removed_connectors} '
                        f'connector(s) from {self.main_class}')
        self._reset_ids()

    def coordinates(self):
        """Where every planned block goes, from `utilities/layout.py`."""
        blocks = [op for op in self.plan.ops if op.kind == 'block']
        flow = [op.data['name'] for op in blocks if 'poolIndex' not in op.data]
        pools = [op.data['name'] for op in blocks if 'poolIndex' in op.data]
        edges = [(op.data['from'], op.data['to'])
                 for op in self.plan.ops if op.kind == 'connector']
        placed = self.layout.place(flow, edges)
        placed.update(self.layout.place_pools(pools))
        return placed

    def _clone_block(self, donor, node, indent, new_id, name, x, y):
        """Cut a block out of the donor, reset it, rename it and re-indent it."""
        fragment = AlpDoc.fragment(donor.slice(node))
        # configured values are dropped so the clone starts from the library defaults;
        # the plan then writes the values it cares about. Every removal re-indexes the
        # fragment, so the parameter list is looked up again each round. The bytes of each
        # dropped <Value> are kept: they are the only proof of what that parameter's value
        # element looks like for this block, and they are what `set_parameter` re-inserts.
        while True:
            parameters = fragment.root.child('Parameters')
            if parameters is None:
                break
            doomed = None
            parameter_name = None
            for parameter in parameters.children_tagged('Parameter'):
                value = parameter.child('Value')
                if value is not None:
                    doomed = value
                    parameter_name = parameter.child_text('Name')
                    break
            if doomed is None:
                self._donor_params.setdefault(
                    name, [item.child_text('Name') for item in
                           parameters.children_tagged('Parameter')])
                break
            if parameter_name:
                self._value_shapes[(name, parameter_name)] = (
                    fragment.slice(doomed), fragment.indent_of(doomed),
                    fragment.indent_unit)
            fragment.remove_element(doomed)
        root = fragment.root
        fragment.replace_text(root.child('Id'), new_id)
        fragment.replace_text(root.child('Name'), name)
        for tag, coordinate in (('X', x), ('Y', y)):
            target = root.child(tag)
            if target is not None:
                fragment.replace_text(target, str(coordinate))
        flag = root.child('ReplicationFlag')
        if flag is not None:
            fragment.replace_text(flag, 'false')
        return reindent(fragment.to_bytes(), donor.indent_of(node), indent,
                        donor.indent_unit, self.doc.indent_unit)

    def add_block(self, operation, coordinates):
        """Clone one planned block into the target class."""
        donor, node = self._donor_block(operation.data['from'])
        container = self.agent_class().child('EmbeddedObjects')
        if container is None:
            raise BuilderError(f'{self.doc.path}: class has no <EmbeddedObjects>; refusing '
                               f'to create one')
        x, y = coordinates[operation.data['name']]
        chunk = self._clone_block(donor, node, self.child_indent(container), self.take_id(),
                                  operation.data['name'], x, y)
        self.doc.append_child(container, chunk)
        self.log.append(f'block {operation.data["name"]} <- {operation.data["from"]} '
                        f'at ({x}, {y})')

    def add_connector(self, operation):
        """Clone the kept connector, point it at the new blocks, append it."""
        if not getattr(self, '_connector_chunk', None):
            raise BuilderError(f'{self.doc.path}: no prototype connector was captured; the '
                               f'donor template has no process flow to clone from')
        fragment = AlpDoc.fragment(self._connector_chunk)
        root = fragment.root
        fragment.replace_text(root.child('Id'), self.take_id())
        data = operation.data
        for reference, item, class_name in (
                ('SourceEmbeddedObjectReference', data['from'], self.main_class),
                ('SourceConnectableItemReference', data['fromPort'], data['fromType']),
                ('TargetEmbeddedObjectReference', data['to'], self.main_class),
                ('TargetConnectableItemReference', data['toPort'], data['toType'])):
            node = root.child(reference)
            if node is None:
                raise BuilderError(f'prototype connector has no <{reference}>')
            is_port = reference.endswith('ConnectableItemReference')
            package = node.child('PackageName')
            if package is not None and not package.self_closing:
                fragment.replace_text(package, PROCESS_LIBRARY if is_port
                                      else self.plan.java_package)
            fragment.replace_text(node.child('ClassName'), class_name)
            fragment.replace_text(node.child('ItemName'), item)
        container = self.agent_class().child('Connectors')
        if container is None:
            raise BuilderError(f'{self.doc.path}: class has no <Connectors>; refusing to '
                               f'create one')
        chunk = reindent(fragment.to_bytes(), self._connector_indent,
                         self.child_indent(container), self._connector_unit,
                         self.doc.indent_unit)
        self.doc.append_child(container, chunk)
        self.log.append(f'connector {data["from"]}.{data["fromPort"]} -> '
                        f'{data["to"]}.{data["toPort"]}')

    def set_parameter(self, operation):
        """Rewrite a parameter value the cloned block already declares."""
        data = operation.data
        block = self.block(data['block'])
        block_type = block.child('ActiveObjectClass').child_text('ClassName')
        if not self.catalog.parameters_allowed(block_type, data['parameter']):
            allowed = ', '.join(self.catalog.cloneable_parameters(block_type)) or '(none)'
            raise BuilderError(
                f'{data["block"]} ({block_type}) does not declare a writable parameter '
                f'{data["parameter"]!r}. Cloneable parameters: {allowed}')
        parameters = block.child('Parameters')
        parameter = self.doc.named(parameters, data['parameter']) if parameters else None
        if parameter is None:
            declared = ', '.join(node.child_text('Name') or '?'
                                 for node in (parameters.children_tagged('Parameter')
                                              if parameters else []))
            raise BuilderError(f'{data["block"]} ({block_type}) has no parameter '
                               f'{data["parameter"]!r}. Declared: {declared}')
        value = parameter.child('Value')
        if value is None:
            self._recreate_value(data, parameter)
            return
        code = value.child('Code')
        if code is None:
            raise BuilderError(f'{data["block"]}.{data["parameter"]} has no <Code>')
        self.doc.replace_text(code, data['value'])
        unit = self.unit_for(data.get('unit'))
        if unit:
            unit_node = value.child('Unit')
            if unit_node is None:
                raise BuilderError(
                    f'{data["block"]}.{data["parameter"]} has no <Unit>; refusing to add '
                    f'one (write the value without a unit, or choose a parameter that '
                    f'carries one)')
            self.doc.replace_text(unit_node, unit)
            if value.get('Class') is None:
                self.doc.ensure_attribute(value, 'Class', 'CodeUnitValue')
        self.log.append(f'{data["block"]}.{data["parameter"]} = {data["value"]}'
                        + (f' [{unit}]' if unit else ''))

    def _recreate_value(self, data, parameter):
        """Put a value element back into a parameter, using the donor's own bytes.

        The clone drops every configured value so it starts from the library defaults.
        Writing one therefore means restoring the element the donor had - same tag, same
        `Class` attribute, same `<Unit>` - and only the `<Code>` text (and the unit name)
        change. A parameter the donor never gave a value stays unwritable: there is
        nothing to restore, and inventing the element is out of scope.
        """
        shape = self._value_shapes.get((data['block'], data['parameter']))
        if shape is None:
            raise BuilderError(
                f'{data["block"]}.{data["parameter"]} has no <Value> in the donor template, '
                f'so there is no observed markup to write a value into; choose a parameter '
                f'the donor configures, or extend templates/ with a model that sets it')
        payload, indent, source_unit = shape
        piece = AlpDoc.fragment(payload)
        code = piece.root.child('Code')
        if code is None:
            raise BuilderError(f'the donor value of {data["parameter"]} has no <Code>')
        planned_unit = self.unit_for(data.get('unit'))
        unit_node = piece.root.child('Unit')
        if planned_unit and unit_node is not None:
            piece.replace_text(unit_node, planned_unit)
        elif planned_unit:
            raise BuilderError(
                f'{data["block"]}.{data["parameter"]} carries no <Unit> in the donor, so a '
                f'unit cannot be written into it')
        piece.replace_text(code, data['value'])
        chunk = reindent(piece.to_bytes(), indent, self.child_indent(parameter),
                         source_unit, self.doc.indent_unit)
        self.doc.append_child(parameter, chunk)
        self.log.append(f'{data["block"]}.{data["parameter"]} = {data["value"]}'
                        + (f' [{planned_unit}]' if planned_unit else '')
                        + ' (value element restored from the donor)')

    def set_experiment(self):
        """Seed, final time, and point the experiment at the root class."""
        experiment = self.doc.first('/AnyLogicWorkspace/Model/Experiments/*')
        if experiment is None:
            raise BuilderError(f'{self.doc.path}: no experiment found in the workspace')
        seed = experiment.child('SeedValue')
        if seed is None:
            raise BuilderError('experiment has no <SeedValue>')
        self.doc.replace_text(seed, self.plan.spec.settings.seed)
        final = self.plan.spec.settings.final_time_text
        if final is not None:
            properties = experiment.child('ModelTimeProperties')
            if properties is None:
                raise BuilderError(f'experiment <{experiment.tag}> has no '
                                   f'<ModelTimeProperties>')
            node = properties.child('FinalTime')
            if node is None:
                raise BuilderError('experiment has no <FinalTime>')
            self.doc.replace_text(node, final)
        main_id = self.agent_class().child_text('Id')
        current = experiment.get('ActiveObjectClassId')
        if current and main_id and current != main_id:
            self.doc.set_attribute(experiment, 'ActiveObjectClassId', main_id)
            self.log.append(f'experiment retargeted to {self.main_class} ({main_id})')
        self.log.append(f'experiment: seed {self.plan.spec.settings.seed}'
                        + (f', final time {final}' if final else ''))

    # ---------------------------------------------------------------- run
    def run(self, target_path=None, apply=True, backup=True):
        """Copy the donor to the target, apply every operation, save, return the result."""
        target = target_path or self.plan.alp_path
        template_path = self.plan.template_path
        if not apply:
            return BuildResult(path=target, log=[], backup=None, apply=False,
                               summary=self.planned_summary())
        jsonio.write_bytes(target, jsonio.read_bytes(template_path))
        self.doc = AlpDoc.open(target)
        self._set_identity()
        self.check_model_time_unit()
        self._clear_flow()
        classes = len(self.doc.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                      'ActiveObjectClass'))
        if classes > 1:
            self.note(f'the donor carries {classes} agent classes and this run uses only '
                      f'{self.main_class}; decide in AnyLogic whether the others should be '
                      f'kept or removed')
        coordinates = self.coordinates()
        for operation in self.plan.ops:
            if operation.kind == 'block':
                self.add_block(operation, coordinates)
            elif operation.kind == 'connector':
                self.catalog.assert_port(operation.data['fromType'],
                                         operation.data['fromPort'],
                                         operation.data['from'])
                self.catalog.assert_port(operation.data['toType'],
                                         operation.data['toPort'], operation.data['to'])
                self.add_connector(operation)
            elif operation.kind == 'parameter':
                self.set_parameter(operation)
            elif operation.kind == 'experiment':
                continue
            else:
                raise BuilderError(f'refusing to skip an unsupported requirement: '
                                   f'{operation.target} - {operation.detail}')
        self.set_experiment()
        self.doc.save(backup=backup)
        gates = validator.validate(self.doc, self.catalog, self.donor_snapshot())
        return BuildResult(path=target, log=list(self.log), backup=target + '.bak',
                           apply=True, summary=self.summary(), gates=gates,
                           notes=list(self.notes))

    def donor_snapshot(self):
        """What the fidelity and parameter gates compare the result against."""
        path = self.plan.template_path
        return {'path': path, 'text': jsonio.read_bytes(path),
                'blocks': dict(self._donor_params),
                'lines': validator.owner_lines(AlpDoc.open(path))}

    def summary(self):
        """Counts of what the saved workspace now contains."""
        doc = self.doc
        model = doc.first('/AnyLogicWorkspace/Model')
        classes = doc.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass')
        return {
            'modelName': model.child_text('Name') if model else '',
            'javaPackage': model.child_text('JavaPackageName') if model else '',
            'timeUnit': model.child_text('ModelTimeUnit') if model else '',
            'classes': len(classes),
            'blocks': sum(len(doc.blocks(node)) for node in classes),
            'connectors': sum(len(doc.connectors(node)) for node in classes),
        }

    def planned_summary(self):
        """What the plan says the model will contain (dry run)."""
        kinds = self.plan.counts()
        return {'modelName': self.plan.model_name,
                'javaPackage': self.plan.java_package,
                'blocks': kinds.get('block', 0),
                'connectors': kinds.get('connector', 0),
                'operations': len(self.plan.ops)}


@dataclass
class BuildResult:
    """What a build did."""

    path: str
    log: list
    backup: str | None
    apply: bool
    summary: dict
    gates: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    @property
    def ok(self):
        return self.apply and all(gate.get('ok') for gate in self.gates)
