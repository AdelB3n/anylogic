"""Capability resolution, template ranking and the operation plan.

This is the port of `scripts/New-ModelFromTemplate.ps1` up to the point where it either
writes `PLAN.md` and stops (blocked) or hands the operation list to `app/builder.py`.

Three rules drive everything:

* a spec block type is **direct** when the class exists in `templates/` (it is cloned from
  a real instance), **composite** when the class does not exist but the library has the
  pieces, and **unsupported** otherwise - and an unsupported requirement blocks the run;
* nothing is hardcoded: the class list, the cloneable parameters, the prototype instances
  and the ports all come from `catalog/`;
* the plan is a flat, auditable list of operations (`block`, `connector`, `parameter`,
  `experiment`, `unsupported`) exactly as the PowerShell writer produced it, so the two
  implementations can be compared line by line.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import jsonio, spec as spec_module
from .catalog import Catalog, CatalogError

# A class the library does not contain, but whose parts do. The parts must all exist.
COMPOSITES = {
    'Service': ['Seize', 'Delay', 'Release', 'ResourcePool'],
}

# Classes a specification may ask for and the library cannot provide a substitute for.
UNSUPPORTABLE = [
    'SelectOutput', 'SelectOutput5', 'Split', 'Combine', 'Batch', 'Match', 'Assembler',
    'Schedule', 'Failure', 'Hold', 'Wait', 'TimeMeasureStart', 'TimeMeasureEnd',
    'StatisticsContinuous',
]

MANUAL_STEPS_PLAN = [
    'Open the project in AnyLogic and check that it compiles (this tooling cannot compile).',
    'Draw the presentation geometry; block positions are only approximate.',
    'Attach the shift `Schedule` to the pools (no Schedule block exists in the library).',
    'Add failures, statistics and agent statecharts if the specification asks for them.',
]


@dataclass
class Requirement:
    """One spec block type, resolved against the capability matrix."""

    type: str
    kind: str                    # direct | composite | unsupported
    parts: tuple = ()
    reason: str = ''


@dataclass
class Operation:
    """One concrete edit the builder will make."""

    index: int
    kind: str                    # block | connector | parameter | experiment | unsupported
    target: str
    detail: str
    data: dict = field(default_factory=dict)


@dataclass
class Ranked:
    """A template with its capability score for this specification."""

    template: dict
    score: int
    notes: list = field(default_factory=list)

    @property
    def file(self):
        return self.template.get('file', '')


@dataclass
class BlockPlanEntry:
    """A spec block mapped onto the concrete blocks that will exist."""

    spec_name: str
    type: str
    kind: str
    blocks: list = field(default_factory=list)
    in_block: str | None = None
    out_block: str | None = None
    pools: tuple = ()
    delay: str | None = None


def resolve(requirement_type, catalog):
    """Map a spec block type onto direct / composite / unsupported."""
    if catalog.has(requirement_type) and catalog.family(requirement_type) != 'model-local':
        return Requirement(requirement_type, 'direct', (requirement_type,),
                           'available in the library')
    parts = COMPOSITES.get(requirement_type)
    if parts:
        missing = [part for part in parts if not catalog.has(part)]
        if not missing:
            return Requirement(requirement_type, 'composite', tuple(parts),
                               f'no {requirement_type} block in the library; built from '
                               + ' -> '.join(parts))
    if requirement_type in UNSUPPORTABLE:
        reason = (f'no {requirement_type} block in the library and no legal substitute '
                  f'(see catalog\\STRUCTURE.md section 13)')
    else:
        reason = (f'no {requirement_type} block in the library and no substitution is '
                  f'defined for it')
    return Requirement(requirement_type, 'unsupported', (), reason)


def requirements(spec, catalog):
    """Resolve every spec block type, plus `ResourcePool` when pools are specified."""
    resolved = [resolve(block_type, catalog) for block_type in spec.type_counts()]
    if spec.pools:
        resolved.append(resolve('ResourcePool', catalog))
    return resolved


def rank(catalog, resolved):
    """Score every template the way the PowerShell pipeline does, then sort stably."""
    ranked = []
    for template in catalog.templates:
        available = set(template.get('blockClasses', {}))
        capabilities = template.get('capabilities', {})
        score = 0
        notes = []
        for requirement in resolved:
            if requirement.kind == 'direct' and requirement.type in available:
                score += 3
            elif requirement.kind == 'composite':
                present = [part for part in requirement.parts if part in available]
                if len(present) == len(requirement.parts):
                    score += 2
        if capabilities.get('hasProcessFlow'):
            score += 4
            notes.append('has connectors to clone')
            if int(template.get('connectorCount') or 0) >= 3:
                score += 2
        if int(template.get('blockCount') or 0) >= 4:
            score += 1
        if capabilities.get('hasDeclarations'):
            score += 1
        if int(template.get('classCount') or 0) > 1:
            score -= 1
            notes.append('extra agent classes must be kept or removed by hand')
        ranked.append(Ranked(template, score, notes))
    return sorted(ranked, key=lambda item: (-item.score,
                                            -int(item.template.get('blockCount') or 0)))


def choose(catalog, ranked, forced=None):
    """The donor template: forced by name/file, otherwise the best score."""
    if forced:
        return catalog.template(forced)
    if not ranked:
        raise CatalogError('catalog/index.json lists no templates; nothing can be cloned')
    return ranked[0].template


@dataclass
class Plan:
    """Everything a generation run decided, before a single byte is written."""

    spec: object
    catalog: Catalog
    resolved: list
    ranked: list
    chosen: dict
    ops: list
    block_plan: dict
    model_name: str
    java_package: str
    out_root: str

    @property
    def blocked(self):
        return any(op.kind == 'unsupported' for op in self.ops)

    @property
    def unsupported(self):
        return [op for op in self.ops if op.kind == 'unsupported']

    @property
    def model_dir(self):
        return os.path.join(self.out_root, self.model_name.lower())

    @property
    def alp_path(self):
        return os.path.join(self.model_dir, self.model_name + '.alp')

    @property
    def template_file(self):
        return self.chosen.get('file', '')

    @property
    def template_path(self):
        return self.catalog.template_path(self.chosen)

    def counts(self):
        """Operation count per kind."""
        kinds = {}
        for op in self.ops:
            kinds[op.kind] = kinds.get(op.kind, 0) + 1
        return kinds


def build(spec, catalog, model_name=None, template=None, out_root=None):
    """Resolve, rank and lay out the operation list. No file is touched."""
    out_root = out_root or os.path.join(catalog.root, 'generated')
    name = model_name or spec.model_name
    if not spec_module.IDENTIFIER.match(name):
        raise spec_module.SpecError(
            f'model name {name!r} is not a legal file stem (letters, digits, underscore)')

    resolved = requirements(spec, catalog)
    ranked = rank(catalog, resolved)
    chosen = choose(catalog, ranked, forced=template)

    ops = []
    block_plan = {}

    def add(kind, target, detail, data=None):
        ops.append(Operation(len(ops) + 1, kind, target, detail, data or {}))

    for block in spec.blocks:
        requirement = next((item for item in resolved if item.type == block.type), None)
        kind = requirement.kind if requirement else 'unsupported'
        entry = BlockPlanEntry(block.name, block.type, kind, pools=block.pools,
                               delay=block.delay)

        if kind == 'direct':
            prototype = catalog.prototype(block.type)
            add('block', block.name, f'clone {block.type} from {prototype.reference}',
                {'type': block.type, 'name': block.name, 'from': prototype.reference})
            entry.blocks = [block.name]
            entry.in_block = block.name
            entry.out_block = block.name
            for parameter in block.parameters:
                add('parameter', block.name, f'{parameter["name"]} = {parameter["value"]}',
                    {'block': block.name, 'parameter': parameter['name'],
                     'value': parameter['value'], 'unit': parameter['unit'],
                     'unitClass': parameter['unitClass']})
            if block.delay is not None and block.type == 'Delay':
                add('parameter', block.name, f'delayTime = {block.delay}',
                    {'block': block.name, 'parameter': 'delayTime',
                     'value': block.delay, 'unit': spec.settings.time_unit,
                     'unitClass': 'TimeUnits'})

        elif kind == 'composite':
            seize = block.name + '_seize'
            delay = block.name + '_delay'
            release = block.name + '_release'
            add('block', seize, f'clone Seize (entry of the {block.type} service)',
                {'type': 'Seize', 'name': seize,
                 'from': catalog.prototype('Seize').reference})
            add('block', delay, 'clone Delay (work content)',
                {'type': 'Delay', 'name': delay,
                 'from': catalog.prototype('Delay').reference})
            add('block', release, f'clone Release (exit of the {block.type} service)',
                {'type': 'Release', 'name': release,
                 'from': catalog.prototype('Release').reference})
            add('connector', f'{seize} -> {delay}', 'in -> in',
                {'from': seize, 'fromPort': 'out', 'fromType': 'Seize',
                 'to': delay, 'toPort': 'in', 'toType': 'Delay'})
            add('connector', f'{delay} -> {release}', 'out -> in',
                {'from': delay, 'fromPort': 'out', 'fromType': 'Delay',
                 'to': release, 'toPort': 'in', 'toType': 'Release'})
            if entry.pools:
                resource_sets = '{ { ' + ', '.join(entry.pools) + ' } }'
                add('parameter', seize, f'resourceSets = {resource_sets}',
                    {'block': seize, 'parameter': 'resourceSets',
                     'value': resource_sets, 'unit': None})
            if block.delay is not None:
                add('parameter', delay, f'delayTime = {block.delay}',
                    {'block': delay, 'parameter': 'delayTime', 'value': block.delay,
                     'unit': spec.settings.time_unit, 'unitClass': 'TimeUnits'})
            entry.blocks = [seize, delay, release]
            entry.in_block = seize
            entry.out_block = release

        else:
            add('unsupported', block.name,
                requirement.reason if requirement else
                f'no {block.type} block in the library')

        block_plan[block.name] = entry

    _plan_pools(ops, add, spec, catalog)
    concrete_types = {op.data['name']: op.data['type'] for op in ops if op.kind == 'block'}
    _plan_connections(ops, add, spec, block_plan, concrete_types)
    _plan_experiment(add, spec)

    package = re.sub(r'[^A-Za-z0-9]', '', name).lower()
    return Plan(spec=spec, catalog=catalog, resolved=resolved, ranked=ranked,
                chosen=chosen, ops=ops, block_plan=block_plan, model_name=name,
                java_package=package, out_root=out_root)


def _plan_pools(ops, add, spec, catalog):
    """One `ResourcePool` block per spec pool, plus its capacity."""
    for position, pool in enumerate(spec.pools):
        add('block', pool.name, f'clone ResourcePool (capacity {pool.capacity})',
            {'type': 'ResourcePool', 'name': pool.name,
             'from': catalog.prototype('ResourcePool').reference, 'poolIndex': position})
        if pool.capacity is not None:
            add('parameter', pool.name, f'capacity = {pool.capacity}',
                {'block': pool.name, 'parameter': 'capacity',
                 'value': str(int(float(pool.capacity))), 'unit': None})


def _plan_connections(ops, add, spec, block_plan, concrete_types):
    """Wire the blocks that actually exist; a labelled edge is unsupported."""
    for connection in spec.connections:
        source = block_plan.get(connection.source)
        target = block_plan.get(connection.target)
        if source is None or target is None or not source.out_block or not target.in_block:
            continue
        if connection.condition is not None or connection.probability is not None:
            bits = []
            if connection.condition is not None:
                bits.append('condition=' + connection.condition)
            if connection.probability is not None:
                bits.append('p=' + connection.probability)
            add('unsupported', f'{connection.source} -> {connection.target}',
                'conditional edge [' + ', '.join(bits) + '] needs a SelectOutput block, '
                'which the library does not have')
            continue
        add('connector', f'{connection.source} -> {connection.target}',
            f'{source.out_block}.out -> {target.in_block}.in',
            {'from': source.out_block, 'fromPort': 'out',
             'fromType': concrete_types[source.out_block],
             'to': target.in_block, 'toPort': 'in',
             'toType': concrete_types[target.in_block]})


def _plan_experiment(add, spec):
    """One experiment operation: the seed and the final time from the spec."""
    if not spec.settings.time_unit_text and spec.settings.model_time_hours is None:
        return
    final = spec.settings.final_time_text or '100'
    unit = spec.settings.time_unit_text or ''
    # Only <FinalTime> is written. <StopOption> stays exactly as the donor wrote it,
    # because this library contains only "Never" and "Stop at specified date", so the
    # enum for "stop at specified time" would have to be invented (see the note in
    # scripts\New-ModelFromTemplate.ps1); it is a manual step instead. The operation is
    # worded to say "final time", not "stop at", so the plan cannot claim a stop
    # condition the generated file does not have.
    add('experiment', 'Simulation',
        f'seed {spec.settings.seed}, final time {final} {unit} '
        f'(stop condition left as the donor\'s - manual step)')


def plan_markdown(plan, tool='python -m app plan', rerun=None):
    """The PLAN document: requirements, ranking, every operation, what is missing.

    The section order, the table columns and the wording match `New-PlanMarkdown` in
    `scripts\\New-ModelFromTemplate.ps1` so the two plans can be diffed; only the line
    naming the tool and the re-run commands differ, because they name the tool itself.
    """
    spec_path = os.path.abspath(plan.spec.path) if plan.spec.path else '(in memory)'
    spec_sha = plan.spec.sha256 or '(none)'
    status = ('BLOCKED - the library cannot express the whole specification'
              if plan.blocked else 'READY - every requirement maps to a cloneable block')
    counts = plan.spec.type_counts()
    lines = [
        f'# PLAN - {plan.model_name}',
        '',
        f'Generated {jsonio.timestamp()} by `{tool}`.',
        '',
        f'* spec graph: `{spec_path}` (sha256 {spec_sha})',
        '* catalog   : `catalog\\index.json`, `catalog\\_capability_matrix.json`',
        f'* status    : **{status}**',
        '',
        '## 1. Requirements against the library',
        '',
        '| Spec block type | Count | Resolution | Detail |',
        '|---|---|---|---|',
    ]
    for requirement in plan.resolved:
        lines.append(f'| `{requirement.type}` | {counts.get(requirement.type, 1)} | '
                     f'{requirement.kind} | {jsonio.md_cell(requirement.reason)} |')
    lines += [
        '',
        '## 2. Template ranking',
        '',
        '| Template | Score | Blocks | Connectors | Time unit | Notes |',
        '|---|---|---|---|---|---|',
    ]
    for ranked in plan.ranked:
        mark = ' **<- chosen**' if ranked.file == plan.template_file else ''
        template = ranked.template
        lines.append(f'| `{ranked.file}`{mark} | {ranked.score} | '
                     f'{template.get("blockCount")} | {template.get("connectorCount")} | '
                     f'{template.get("timeUnit")} | {jsonio.md_cell("; ".join(ranked.notes))} |')
    lines += [
        '',
        f'Chosen donor: `{plan.template_file}`',
        '',
        f'## 3. Planned operations ({len(plan.ops)})',
        '',
        '| # | Kind | Target | Detail |',
        '|---|---|---|---|',
    ]
    for operation in plan.ops:
        lines.append(f'| {operation.index} | {operation.kind} | `{operation.target}` | '
                     f'{jsonio.md_cell(operation.detail)} |')
    lines.append('')

    if plan.unsupported:
        lines += [f'## 4. Unsupported requirements ({len(plan.unsupported)})', '']
        for operation in plan.unsupported:
            lines.append(f'* `{operation.target}`: {jsonio.md_cell(operation.detail)}')
        lines += [
            '',
            'Nothing was written. To unblock, drop a real .alp that contains these blocks '
            'into',
            '`templates\\`, then re-run the pipeline:',
            '',
        ]
        lines += ['    ' + command for command in (rerun or [
            'python -m app inventory',
            'python -m app catalog',
            f'python -m app plan --spec {spec_path}',
        ])]
        lines.append('')

    lines += ['## 5. Manual steps that the generator never does', '']
    lines += [f'* {step}' for step in MANUAL_STEPS_PLAN]
    lines += ['', '']   # PowerShell's trailing AppendLine('') leaves a final blank line
    return '\n'.join(lines)


def write_plan(plan, path=None):
    """Write PLAN.md; returns the path."""
    target = path or os.path.join(plan.model_dir, 'PLAN.md')
    jsonio.write_text(target, plan_markdown(plan))
    return target
