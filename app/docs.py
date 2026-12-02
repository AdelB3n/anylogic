"""The three documents a generated model folder carries.

`README.md` explains the model, `VALIDATION.md` states what was and was not checked, and
`GENERATED.md` is the manifest: template, sha256, operations, files. They follow the same
shape as the PowerShell writer produced so a reviewer can compare the two runs, with one
addition: every gate result is printed, and nothing claims a successful compile.
"""

from __future__ import annotations

import os

from . import jsonio

COMPILE_NOTE = ('**NOT COMPILED IN ANYLOGIC.** The file was produced by byte-level editing '
                'on top of a real AnyLogic project and passed the structural gates below. '
                'Only AnyLogic can confirm that the model compiles and runs.')


def manual_steps(plan, result=None, notes=None):
    """What a human still has to do, in the order they will hit it."""
    spec = plan.spec
    steps = [
        f'Open the project in AnyLogic {plan.chosen.get("anylogicVersion", "8.x")} and press '
        f'Build - this tooling cannot compile a model.',
        'Attach the shift `Schedule` to the resource pools: the library contains no Schedule '
        'block, so no shift pattern is written.',
        'Draw or adjust the presentation; the generated coordinates come from '
        '`config/layout.xml` and are only approximate.',
        'Check the resource set expressions of the Seize blocks: they are written as '
        '`{ { Pool } }` code and must name a pool that exists in the model.',
    ]
    if spec.settings.time_unit_text:
        steps.append(f'Set the model time unit to {spec.settings.time_unit_text} in the project '
                     f'properties if the donor used another one.')
    if spec.settings.model_time_hours is not None:
        steps.append(f'Select the stop condition in the experiment so the run ends at '
                     f'{spec.settings.final_time_text} '
                     f'{spec.settings.time_unit_text or "time units"}.')
    if plan.chosen and int(plan.chosen.get('classCount') or 1) > 1:
        steps.append('Decide whether the agent classes inherited from the donor that this '
                     'specification does not use should be kept.')
    steps.extend(notes or [])
    return steps


def readme(plan, result):
    spec = plan.spec
    summary = result.summary
    lines = [
        f'# {plan.model_name}',
        '',
        f'Generated {jsonio.timestamp("%Y-%m-%d")} from `{os.path.basename(spec.path or "")}` '
        f'- **not opened in AnyLogic yet**.',
        '',
        '## What it is',
        '',
        f'A Process Modelling Library model with {summary.get("blocks")} blocks, '
        f'{summary.get("connectors")} connectors and {len(spec.pools)} resource pools,',
        f'built by cloning existing blocks from `{plan.template_file}`.',
        '',
        '## How to open and run',
        '',
        f'1. Open AnyLogic and choose *File > Open* on `{os.path.basename(result.path)}`.',
        '2. Press *Build* to compile the model.',
        '3. Run the `Simulation` experiment.',
        '',
        '## Blocks: specification name -> generated blocks',
        '',
        '| Spec block | Type | Resolution | Generated blocks |',
        '|---|---|---|---|',
    ]
    for entry in plan.block_plan.values():
        blocks = ', '.join(f'`{name}`' for name in entry.blocks)
        lines.append(f'| `{entry.spec_name}` | {entry.type} | {entry.kind} | {blocks} |')
    lines += ['', '## Resource pools', '',
              '| Pool | Capacity in the model | Shift in the specification |',
              '|---|---|---|']
    for pool in spec.pools:
        lines.append(f'| `{pool.name}` | {pool.capacity} | {pool.shift or "none"} |')
    lines += ['', '## Experiment', '',
              f'* seed: `{spec.settings.seed}`',
              f'* model time unit in the specification: `{spec.settings.time_unit_text}`',
              f'* final time written: `{spec.settings.final_time_text or "unchanged"}` '
              f'(the stop condition itself must be selected in AnyLogic)',
              '', '## Deviations from the specification', '']
    deviations = [item for item in plan.resolved if item.kind != 'direct']
    if deviations:
        lines += [f'* `{item.type}`: {item.reason}' for item in deviations]
    else:
        lines.append('None: every block type exists in the library.')
    lines += ['', '## Manual steps', '']
    lines += [f'* {step}' for step in manual_steps(plan, result)]
    lines.append('')
    return '\n'.join(lines)


def validation(plan, result):
    summary = result.summary
    sha = jsonio.sha256_file(result.path) if os.path.exists(result.path) else '(not written)'
    lines = [
        f'# VALIDATION - {plan.model_name}',
        '',
        '## Compile status',
        '',
        COMPILE_NOTE,
        '',
        '## Gates',
        '',
        '| Gate | Result | Detail |',
        '|---|---|---|',
    ]
    for item in result.gates:
        lines.append(f'| {item["gate"]} | {"PASS" if item["ok"] else "FAIL"} | '
                     f'{jsonio.md_cell(item["detail"])} |')
    lines += ['', '## Structure produced', '',
              '| Item | Value |',
              '|---|---|',
              f'| model name | `{summary.get("modelName")}` |',
              f'| java package | `{summary.get("javaPackage")}` |',
              f'| classes | {summary.get("classes")} |',
              f'| blocks | {summary.get("blocks")} |',
              f'| connectors | {summary.get("connectors")} |',
              f'| operations applied | {len(plan.ops)} |',
              f'| sha256 | `{sha}` |',
              '', '## Applied operations', '',
              '| # | Kind | Target | Detail |',
              '|---|---|---|---|']
    for operation in plan.ops:
        lines.append(f'| {operation.index} | {operation.kind} | `{operation.target}` | '
                     f'{jsonio.md_cell(operation.detail)} |')
    lines += ['', '## Not validated', '',
              '* Java compilation of action code (this run writes no action code).',
              '* Behaviour: lead time, WIP and throughput against the analytical benchmark.',
              '* Presentation: block layout and animation.',
              '* That AnyLogic accepts a parameter value restored into a block whose donor '
              'had it configured (the markup is the donor\'s own, but only AnyLogic proves it).',
              '', '## Notes from this run', '']
    lines += [f'* {note}' for note in (result.notes or ['none'])]
    lines += ['', '## Manual steps', '']
    lines += [f'* {step}' for step in manual_steps(plan, result)]
    lines.append('')
    return '\n'.join(lines)


def manifest(plan, result, model_dir):
    sha = jsonio.sha256_file(result.path) if os.path.exists(result.path) else '(not written)'
    template_sha = plan.catalog.template_sha256(plan.chosen)
    lines = [
        f'# GENERATED - {plan.model_name}',
        '',
        '| Field | Value |',
        '|---|---|',
        f'| model | `{plan.model_name}` |',
        f'| generated | {jsonio.timestamp("%Y-%m-%d %H:%M:%S")} |',
        '| tool | `python -m app generate` |',
        f'| spec graph | `{os.path.abspath(plan.spec.path)}` |',
        f'| spec sha256 | `{plan.spec.sha256}` |',
        f'| template | `{plan.template_file}` |',
        f'| template sha256 | `{template_sha}` |',
        f'| template AnyLogic version | {plan.chosen.get("anylogicVersion")} |',
        f'| operations applied | {len(plan.ops)} |',
        f'| model sha256 | `{sha}` |',
        '', '## Files', '',
        '| File | Bytes | sha256 |',
        '|---|---|---|',
    ]
    for name in sorted(os.listdir(model_dir)):
        path = os.path.join(model_dir, name)
        if not os.path.isfile(path) or name.endswith('.bak'):
            continue
        lines.append(f'| `{name}` | {os.path.getsize(path)} | `{jsonio.sha256_file(path)}` |')
    lines += ['', '## Deviations', '']
    deviations = [item for item in plan.resolved if item.kind != 'direct']
    if deviations:
        lines += [f'* `{item.type}`: {item.reason}' for item in deviations]
    else:
        lines.append('None.')
    lines.append('')
    return '\n'.join(lines)


def write_all(plan, result, model_dir):
    """Write README.md, VALIDATION.md and GENERATED.md; returns their paths."""
    written = []
    written.append(jsonio.write_text(os.path.join(model_dir, 'README.md'),
                                     readme(plan, result)))
    written.append(jsonio.write_text(os.path.join(model_dir, 'VALIDATION.md'),
                                     validation(plan, result)))
    written.append(jsonio.write_text(os.path.join(model_dir, 'GENERATED.md'),
                                     manifest(plan, result, model_dir)))
    return written
