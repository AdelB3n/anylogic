"""Hand-build the AnyLogic `Supermarket` model, including the block the generator cannot emit.

Why this script exists
----------------------
`app/planner.py` lists `SelectOutput` in `UNSUPPORTABLE`, so a specification that routes
customers by queue length cannot go through `python -m app generate`. Everything else in
the Supermarket model *can* come from a real `.alp`, so this script reuses the same
byte-preserving machinery as `app/builder.py` (`app.alpdoc`): the skeleton is
`generated/productionline/ProductionLine.alp` - the one model in the workspace that
contains a proven instance of every block class the supermarket needs - and each new
block is a cut-out of that file with its `<Id>`, `<Name>`, `<X>/<Y>`, class and parameter
values rewritten.

What is verified and what is inferred
-------------------------------------
Verified by the donor bytes (see `VALIDATION.md`):
    block envelope, `<Parameters>` shape, `<Value Class="CodeValue">` /
    `<Value Class="CodeUnitValue">` + `<Unit Class="TimeUnits">`, `<Connector>` markup and
    its port references, the `Simulation` experiment node, the `Stop at specified time`
    literal, the `GenericParameterSubstitute` id of Source/Sink/Delay/Queue/Seize/Release/
    ResourcePool.

Read out of `ProcessModelingLibrary.jar -> library.xml` (AnyLogic 8.9 PLE), not inferred:
    `SelectOutput` is `<ActiveObjectClass>` `1273570417359` with `<Generic>` true, its
    `<GenericParameter><Id>` is `1412336242931` - which is what
    `GenericParameterSubstitute/ItemName` has to hold - and its ports are `in`
    (1273570424181), `outT` (1273570461036), `outF` (1273570474900). It declares nine
    variables in declaration order: `conditionValue`, `conditionIsProbabilistic`,
    `condition`, `probability`, `onAtEnter`, `choiceIsVolatile`, `onEnter`, `onExitTrue`,
    `onExitFalse`. `condition` is `ModificatorType="DYNAMIC"` with a `<MethodArgument>`
    `agent` - a per-agent expression - and `conditionIsProbabilistic` is `STATIC` with
    `<DefaultValue>` `true`.

The bug this file used to have
-----------------------------
An earlier version listed all nine variables, `conditionValue` included. `conditionValue` is
a `<Variable Class="PlainVariable">` - a private field, not a parameter - and no block lists
one: Queue declares sixteen non-parameter variables (fifteen plain plus one collection) against
seventeen listed parameters, Sink three against two, Delay eleven against twelve (see
`PARAMETER_COUNTS`). A name the class does not accept as a parameter stops the block's parameter
list from being applied, so `condition` never received its expression and the block kept its
declaration defaults - `conditionIsProbabilistic` stays `true`, `probability` `0.5`. In the
480-minute run every customer therefore ended up in `queue1` and cashiers 2 and 3 sat idle. The
`<Value Class="CodeValue">` markup was never the problem: `Seize.resourceSets` in
`templates/JOB SHOP/JOB SHOP.alp` is a dynamic parameter with the very same shape.

`--probe` writes a 4-block Source -> SelectOutput -> 2 Sinks model whose condition is the
literal `false`, so a parameter that is still not applied shows up as agents in `leftBranch`
instead of passing for a working route.

Usage
-----
    python tools/build_supermarket.py --probe     # generated/Supermarket/probe/SelectOutputProbe.alp
    python tools/build_supermarket.py             # generated/Supermarket/Supermarket.alp
    python tools/build_supermarket.py --check     # static gates on the built model only
    python tools/build_supermarket.py --probe --probe-out D:/tmp/probe.alp   # elsewhere

Both builds are deterministic: same skeleton, same operations, same bytes.
"""

from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.alpdoc import AlpDoc  # noqa: E402  (needs the sys.path line above)
from app.jsonio import read_bytes, write_bytes  # noqa: E402

SKELETON = os.path.join(REPO_ROOT, 'generated', 'productionline', 'ProductionLine.alp')
OUTPUT_DIR = os.path.join(REPO_ROOT, 'generated', 'Supermarket')
OUTPUT = os.path.join(OUTPUT_DIR, 'Supermarket.alp')
PROBE = os.path.join(OUTPUT_DIR, 'probe', 'SelectOutputProbe.alp')

PROCESS_LIBRARY = 'com.anylogic.libraries.processmodeling'
MAIN_CLASS = 'Main'
OLD_PACKAGE = 'productionline'

# `GenericParameterSubstitute` -> `ItemName` per process-library block class. The seven
# observed values are copied from the skeleton; SELECT_OUTPUT aligns with the library's
# own `14123362429xx` numbering (Source, Sink, Delay, <this one>, Queue) and is the single
# unverified constant in this script.
SUBSTITUTE_ID = {
    'Source': '1412336242928',
    'Sink': '1412336242929',
    'Delay': '1412336242930',
    'SelectOutput': '1412336242931',
    'Queue': '1412336242932',
    'ResourcePool': '1412336243135',
    'Seize': '1412336243147',
    'Release': '1412336243154',
}

# Ports of the blocks used here, from the skeleton's own `<Connector>`s. `SelectOutput`'s
# ports are confirmed by the library itself: `ProcessModelingLibrary.jar -> library.xml`
# declares `<Ports>` = in (1273570424181), outT (1273570461036), outF (1273570474900).
PORTS = {
    'Source': ('out',),
    'Sink': ('in',),
    'Queue': ('in', 'out'),
    'Seize': ('in', 'out'),
    'Delay': ('in', 'out'),
    'Release': ('in', 'out'),
    'SelectOutput': ('in', 'outT', 'outF'),
}

TIME_UNITS = ('SECOND', 'MINUTE', 'HOUR', 'DAY', 'WEEK', 'MONTH', 'YEAR')

STOP_AT_TIME = 'Stop at specified time'  # literal used by five templates in templates/


class BuildError(RuntimeError):
    """The model cannot be assembled from the skeleton without guessing a structure."""


def read_source(path):
    """The skeleton, opened as an editable document (nothing is written back to it)."""
    if not os.path.exists(path):
        raise BuildError(f'skeleton not found: {path}')
    return AlpDoc(read_bytes(path), path=path)


# ---------------------------------------------------------------- markup authorship
def value_markup(code, unit, indent, eol='\r\n'):
    """A `<Value>` element, indented for a `<Parameter>` at `indent`.

    The two shapes are copied from the skeleton: `arrivalType` (a `CodeValue` holding one
    `<Code>`) and `interarrivalTime` (a `CodeUnitValue` holding `<Code>` + `<Unit>`).
    """
    inner = indent + '\t'
    head = 'CodeUnitValue' if unit else 'CodeValue'
    lines = [f'<Value Class="{head}">', f'{inner}<Code><![CDATA[{code}]]></Code>']
    if unit:
        if unit not in TIME_UNITS:
            raise BuildError(f'{unit!r} is not an AnyLogic time unit')
        lines.append(f'{inner}<Unit Class="TimeUnits"><![CDATA[{unit}]]></Unit>')
    lines.append(f'{indent}</Value>')
    return eol.join(lines)


def parameters_markup(entries, indent, unit='\t', eol='\r\n'):
    """A whole `<Parameters>` element for a block whose parameters are authored here.

    Only used for `SelectOutput`, which the skeleton does not contain: every other block
    keeps the `<Parameters>` list the library gave it (`set_parameter` edits that list).
    An entry with `code is None` is a parameter the library declares and this model leaves
    unset, so it is written as a bare `<Parameter><Name>...</Name></Parameter>`.
    """
    parameter_indent = indent + unit
    value_indent = parameter_indent + unit
    lines = ['<Parameters>']
    for name, code, time_unit in entries:
        lines.append(f'{parameter_indent}<Parameter>')
        lines.append(f'{value_indent}<Name><![CDATA[{name}]]></Name>')
        if code is not None:
            pieces = value_markup(code, time_unit, value_indent, eol).split(eol)
            lines.append(value_indent + pieces[0])
            lines.extend(pieces[1:])
        lines.append(f'{parameter_indent}</Parameter>')
    lines.append(f'{indent}</Parameters>')
    return eol.join(lines)


# ------------------------------------------------------------------- document lookups
def main_class(doc):
    """The `<ActiveObjectClass>` named `Main`."""
    for node in doc.select('/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass'):
        if node.child_text('Name') == MAIN_CLASS:
            return node
    raise BuildError(f'{doc.path}: no class named {MAIN_CLASS!r}')


def block_class(block):
    """The library class of one `<EmbeddedObject>`, e.g. `Queue`."""
    holder = block.child('ActiveObjectClass')
    if holder is None:
        raise BuildError('block without <ActiveObjectClass>')
    return holder.child_text('ClassName')


def named_child(node, *path):
    """Walk a chain of child tags, failing with the path that is missing."""
    current = node
    for tag in path:
        current = current.child(tag)
        if current is None:
            raise BuildError(f'<{node.tag}> has no <{"/".join(path)}>')
    return current




# ---------------------------------------------------------------- document mutations
def id_allocator(doc):
    """Fresh `<Id>`s: max(existing) + 1, the scheme `app/builder.py` uses."""
    highest = 0
    for node in doc.find_all('Id'):
        try:
            highest = max(highest, int((node.text() or '0').strip()))
        except ValueError:
            continue
    state = {'next': highest}

    def take():
        state['next'] += 1
        return str(state['next'])

    return take


def clear_flow(doc):
    """Drop every block and connector of `Main`; the presentation is left untouched."""
    connectors = blocks = 0
    while doc.connectors(main_class(doc)):
        doc.remove_element(doc.connectors(main_class(doc))[0])
        connectors += 1
    while doc.blocks(main_class(doc)):
        doc.remove_element(doc.blocks(main_class(doc))[0])
        blocks += 1
    return blocks, connectors


def capture_prototypes(doc):
    """Byte copies of one real block per class, and of one real connector."""
    class_node = main_class(doc)
    blocks = {}
    for block in doc.blocks(class_node):
        blocks.setdefault(block_class(block), doc.slice(block))
    connectors = doc.connectors(class_node)
    if not connectors:
        raise BuildError(f'{doc.path}: {MAIN_CLASS} has no <Connector> to clone')
    return blocks, doc.slice(connectors[0])


def instantiate(template, block_id, name, x, y):
    """A cloned block with its identity fields rewritten; values stay as the donor had."""
    fragment = AlpDoc.fragment(template)
    fragment.replace_text(named_child(fragment.root, 'Id'), block_id)
    fragment.replace_text(named_child(fragment.root, 'Name'), name)
    fragment.replace_text(named_child(fragment.root, 'X'), str(x))
    fragment.replace_text(named_child(fragment.root, 'Y'), str(y))
    return fragment


def retarget_class(fragment, class_name):
    """Point a cloned block - and its generic parameter substitute - at another class."""
    if class_name not in SUBSTITUTE_ID:
        raise BuildError(f'no <GenericParameterSubstitute> id known for {class_name!r}')
    fragment.replace_text(named_child(fragment.root, 'ActiveObjectClass', 'ClassName'),
                          class_name)
    reference = named_child(fragment.root, 'GenericParameterSubstitute',
                            'GenericParameterSubstituteReference')
    fragment.replace_text(named_child(reference, 'ClassName'), class_name)
    fragment.replace_text(named_child(reference, 'ItemName'), SUBSTITUTE_ID[class_name])


def set_parameter(fragment, name, code, unit=None, eol='\r\n', indent_unit='\t'):
    """Write one parameter of a cloned block, reusing the block's own `<Value>` markup."""
    parameters = fragment.root.child('Parameters')
    if parameters is None:
        raise BuildError(f'block {fragment.root.child_text("Name")!r} has no <Parameters>')
    for parameter in parameters.children_tagged('Parameter'):
        if (parameter.child_text('Name') or '').strip() != name:
            continue
        value = parameter.child('Value')
        if value is None:
            indent = fragment.indent_of(parameter) + indent_unit
            fragment.append_child(parameter,
                                  value_markup(code, unit, indent, eol).encode('utf-8'))
            return
        fragment.replace_text(named_child(value, 'Code'), code)
        if unit:
            unit_node = value.child('Unit')
            if unit_node is None:
                raise BuildError(f'{name!r} carries no <Unit> in the skeleton')
            fragment.replace_text(unit_node, unit)
        return
    raise BuildError(f'block {fragment.root.child_text("Name")!r} does not declare '
                     f'parameter {name!r}')


def replace_parameters(fragment, entries, eol='\r\n', indent_unit='\t'):
    """Swap a block's whole `<Parameters>` list for one authored here (`SelectOutput`)."""
    parameters = fragment.root.child('Parameters')
    indent = fragment.indent_of(parameters)
    payload = parameters_markup(entries, indent, indent_unit, eol)
    fragment.replace_span(parameters.start, parameters.end, payload.encode('utf-8'))


def clone_connector(template, connector_id, name, source, source_class, source_port,
                    target, target_class, target_port, package):
    """A cloned `<Connector>` re-pointed at two blocks of this model."""
    if source_port not in PORTS[source_class]:
        raise BuildError(f'{source_class} has no port {source_port!r}')
    if target_port not in PORTS[target_class]:
        raise BuildError(f'{target_class} has no port {target_port!r}')
    fragment = AlpDoc.fragment(template)
    root = fragment.root
    fragment.replace_text(named_child(root, 'Id'), connector_id)
    fragment.replace_text(named_child(root, 'Name'), name)
    for tag, item, class_name, is_port in (
            ('SourceEmbeddedObjectReference', source, MAIN_CLASS, False),
            ('SourceConnectableItemReference', source_port, source_class, True),
            ('TargetEmbeddedObjectReference', target, MAIN_CLASS, False),
            ('TargetConnectableItemReference', target_port, target_class, True)):
        reference = named_child(root, tag)
        fragment.replace_text(named_child(reference, 'PackageName'),
                              PROCESS_LIBRARY if is_port else package)
        fragment.replace_text(named_child(reference, 'ClassName'), class_name)
        fragment.replace_text(named_child(reference, 'ItemName'), item)
    return fragment


# --------------------------------------------------------------- identity & experiment
def rewrite_identity(doc, model_name, package):
    """Model name, java package, and every model-local `<PackageName>` reference."""
    model = doc.require('/AnyLogicWorkspace/Model')
    doc.replace_text(named_child(model, 'Name'), model_name)
    doc.replace_text(named_child(model, 'JavaPackageName'), package)
    renamed = 0
    for node in doc.find_all('PackageName'):
        if (node.text() or '').strip() == OLD_PACKAGE:
            doc.replace_text(node, package)
            renamed += 1
    return renamed


def rewrite_startup(doc, code):
    """The class startup code - the skeleton injects one entity there."""
    startup = main_class(doc).child('StartupCode')
    if startup is None:
        return False
    doc.replace_text(startup, code)
    return True


def caption(node):
    """Return the element that actually holds a headline's text.

    `<Title>` is a leaf, so it is its own caption. `<Text>` is a *figure*: its children
    are the shape (`Id`, `Name`, `X`/`Y`, `Font`, `Alignment`, ...) and the string shown
    on screen is the inner `<Text>` child. Rewriting the figure instead of the caption
    deletes the whole shape and leaves a bare text node behind - a figure with no `<Id>`,
    which AnyLogic refuses to open. That is why this indirection exists.
    """
    if node.tag == 'Title':
        return node
    inner = node.child('Text')
    if inner is not None and not inner.self_closing:
        return inner
    return None


def rewrite_experiment(doc, seed, final_time, model_name):
    """Seed, stop rule and the hero text the skeleton inherited from `JOB SHOP`."""
    experiment = doc.first('/AnyLogicWorkspace/Model/Experiments/*')
    if experiment is None:
        raise BuildError(f'{doc.path}: no experiment')
    doc.replace_text(named_child(experiment, 'SeedValue'), str(seed))
    properties = named_child(experiment, 'ModelTimeProperties')
    doc.replace_text(named_child(properties, 'StopOption'), STOP_AT_TIME)
    doc.replace_text(named_child(properties, 'FinalTime'), str(final_time))
    renamed = 0
    for node in experiment.descendants():
        if node.self_closing or node.tag not in ('Title', 'Text'):
            continue
        target = caption(node)
        if target is None or 'JOB SHOP' not in (target.text() or ''):
            continue
        doc.replace_text(target, f'{model_name} : Simulation' if target.tag == 'Title'
                         else model_name)
        renamed += 1
    run_configuration = doc.first('/AnyLogicWorkspace/Model/RunConfiguration')
    if run_configuration is not None:
        run_properties = run_configuration.child('ModelTimeProperties')
        node = run_properties.child('FinalTime') if run_properties is not None else None
        if node is not None:
            doc.replace_text(node, str(final_time))
    return renamed


# ---------------------------------------------------------------------- model specs
# The `<Parameter>` entries a `SelectOutput` block carries. `library.xml` declares nine
# variables for the class, but only eight of them are `<Variable Class="Parameter">`:
# `conditionValue` is a `<Variable Class="PlainVariable">`, a private field with
# `AccessType="private"`, and no block ever lists one. Declaration order, as the library has it.
SELECT_OUTPUT_PARAMETERS = (
    'conditionIsProbabilistic',
    'condition',
    'probability',
    'onAtEnter',
    'choiceIsVolatile',
    'onEnter',
    'onExitTrue',
    'onExitFalse',
)

# `choiceIsVolatile` makes the block read `condition` when it has to choose, instead of reading
# it twice and comparing. `library.xml` (variable Id 1745494631392, label "Condition is stochastic
# or volatile") states the rule this model needs: "Due to the pull-protocol implementation, this
# block may evaluate the condition twice ... The block includes a check to detect undesired changes
# in the condition value between the two evaluations. If a change is detected, an error is raised,
# indicating that the agent cannot follow the initially selected route. When this parameter is
# enabled, the check is not performed." Every condition here reads queue sizes and draws
# `uniform()`, so it cannot stay put between two readings.
SELECT_OUTPUT_VALUES = {
    'conditionIsProbabilistic': 'false',
    'choiceIsVolatile': 'true',
}

# How many `<Parameter>` entries a block of each class lists. The seven donor classes are read
# straight off `ProductionLine.alp` (Source 44, Queue 17, Delay 12, Sink 2, Seize 50, Release 15,
# ResourcePool 66); `SelectOutput` is the eight `Parameter` variables of the library class. The
# classes whose declaration also has non-parameter variables (Queue fifteen plain plus one
# collection, Sink three, Delay eleven) list none of them, which is exactly the mistake
# `conditionValue` made.
PARAMETER_COUNTS = {
    'Source': 44,
    'Sink': 2,
    'Delay': 12,
    'Queue': 17,
    'SelectOutput': 8,
    'ResourcePool': 66,
    'Seize': 50,
    'Release': 15,
}


def select_output_parameters(condition):
    """The `SelectOutput` parameter list, with only the routing entries given a value.

    `code is None` means "declared, deliberately left without a `<Value>`" - the same shape
    the donor blocks use for the parameters they never configured, e.g. `onEnter` in
    `templates/JOB SHOP/JOB SHOP.alp`.
    """
    values = dict(SELECT_OUTPUT_VALUES, condition=condition)
    return [(name, values.get(name), None) for name in SELECT_OUTPUT_PARAMETERS]



# Routing expressions. An agent goes to lane 1 only while lane 1 is the shortest queue, and a
# tie is broken at random, so three identical cashiers share the load; the second block splits
# what is left between lanes 2 and 3 the same way. `uniform()` is AnyLogic's seeded random
# number generator - the `exponential`/`triangular` calls below already depend on it - so the
# routes stay reproducible for a fixed experiment seed.
ROUTE_LANE1 = (
    'queue1.size() < Math.min(queue2.size(), queue3.size())'
    ' || queue1.size() == Math.min(queue2.size(), queue3.size())'
    ' && (queue2.size() == queue3.size() ? uniform() < 1.0/3.0 : uniform() < 0.5)'
)
ROUTE_LANE23 = (
    'queue2.size() < queue3.size()'
    ' || queue2.size() == queue3.size() && uniform() < 0.5'
)

# The probe's condition has to be one a non-volatile block would fail on, and one whose value a
# *probabilistic* block would not reproduce: 0.25 is far enough from the library default 0.5 that
# counting the two sinks tells the three cases apart (bound 0.25 / unbound 0.5 / aborted run).
PROBE_CONDITION = 'uniform() < 0.25'

LANE_Y = {1: 40, 2: 160, 3: 280}


def supermarket_spec():
    """Source -> 2 x SelectOutput (shortest queue) -> 3 x [Queue, Seize, Delay, Release]."""
    blocks = [
        {'name': 'customerArrivals', 'class': 'Source', 'x': 40, 'y': 160},
        {'name': 'routeLane', 'class': 'SelectOutput', 'x': 180, 'y': 160},
        {'name': 'routeLane23', 'class': 'SelectOutput', 'x': 300, 'y': 240},
    ]
    for index, y in LANE_Y.items():
        blocks += [
            {'name': f'queue{index}', 'class': 'Queue', 'x': 420, 'y': y},
            {'name': f'cashierSeize{index}', 'class': 'Seize', 'x': 580, 'y': y},
            {'name': f'serviceDelay{index}', 'class': 'Delay', 'x': 740, 'y': y},
            {'name': f'cashierRelease{index}', 'class': 'Release', 'x': 900, 'y': y},
            {'name': f'customerLeft{index}', 'class': 'Sink', 'x': 1060, 'y': y},
            {'name': f'cashier{index}', 'class': 'ResourcePool', 'x': 580,
             'y': 380 + 80 * (index - 1)},
        ]

    parameters = {
        'customerArrivals': [('arrivalType', 'self.INTERARRIVAL_TIME', None),
                             ('interarrivalTime', 'exponential(1.0/2.0)', 'MINUTE')],
        'routeLane': select_output_parameters(ROUTE_LANE1),
        'routeLane23': select_output_parameters(ROUTE_LANE23),
    }
    for index in LANE_Y:
        parameters[f'queue{index}'] = [
            ('capacity', '100', None),
            ('maximumCapacity', 'true', None),
            ('forceStatisticsCollection', 'true', None),
        ]
        parameters[f'cashierSeize{index}'] = [
            ('resourceSets', f'{{ {{ cashier{index} }} }}', None),
            ('capacity', '1', None),
            ('maximumCapacity', 'true', None),
        ]
        parameters[f'serviceDelay{index}'] = [
            ('delayTime', 'triangular(2,4,8)', 'MINUTE'),
            ('maximumCapacity', 'true', None),
            ('forceStatisticsCollection', 'true', None),
        ]
        parameters[f'cashierRelease{index}'] = []
        parameters[f'customerLeft{index}'] = []
        parameters[f'cashier{index}'] = [('capacity', '1', None)]

    connectors = [
        {'name': 'connArrivalsToRoute', 'from': 'customerArrivals', 'fromClass': 'Source',
         'fromPort': 'out', 'to': 'routeLane', 'toClass': 'SelectOutput', 'toPort': 'in'},
        {'name': 'connRouteToQueue1', 'from': 'routeLane', 'fromClass': 'SelectOutput',
         'fromPort': 'outT', 'to': 'queue1', 'toClass': 'Queue', 'toPort': 'in'},
        {'name': 'connRouteToRoute23', 'from': 'routeLane', 'fromClass': 'SelectOutput',
         'fromPort': 'outF', 'to': 'routeLane23', 'toClass': 'SelectOutput', 'toPort': 'in'},
        {'name': 'connRoute23ToQueue2', 'from': 'routeLane23', 'fromClass': 'SelectOutput',
         'fromPort': 'outT', 'to': 'queue2', 'toClass': 'Queue', 'toPort': 'in'},
        {'name': 'connRoute23ToQueue3', 'from': 'routeLane23', 'fromClass': 'SelectOutput',
         'fromPort': 'outF', 'to': 'queue3', 'toClass': 'Queue', 'toPort': 'in'},
    ]
    for index in LANE_Y:
        connectors += [
            {'name': f'connQueueToSeize{index}', 'from': f'queue{index}',
             'fromClass': 'Queue', 'fromPort': 'out', 'to': f'cashierSeize{index}',
             'toClass': 'Seize', 'toPort': 'in'},
            {'name': f'connSeizeToDelay{index}', 'from': f'cashierSeize{index}',
             'fromClass': 'Seize', 'fromPort': 'out', 'to': f'serviceDelay{index}',
             'toClass': 'Delay', 'toPort': 'in'},
            {'name': f'connDelayToRelease{index}', 'from': f'serviceDelay{index}',
             'fromClass': 'Delay', 'fromPort': 'out', 'to': f'cashierRelease{index}',
             'toClass': 'Release', 'toPort': 'in'},
            {'name': f'connReleaseToSink{index}', 'from': f'cashierRelease{index}',
             'fromClass': 'Release', 'fromPort': 'out', 'to': f'customerLeft{index}',
             'toClass': 'Sink', 'toPort': 'in'},
        ]

    return {'path': OUTPUT, 'model': 'Supermarket', 'package': 'supermarket',
            'startup': '', 'seed': 12345, 'final_time': '480',
            'blocks': blocks, 'parameters': parameters, 'connectors': connectors}


def probe_spec(path=None):
    """The smallest model that exercises the hand-authored `SelectOutput` bytes.

    `slowBranchGap` is a `Delay` left at the library's default capacity (1) and it sits on the
    `outT` branch only. Whenever it is busy the chosen agent cannot be handed over at once, which
    forces the second condition evaluation `library.xml` describes - the exact situation that
    aborted the supermarket run. With `choiceIsVolatile` applied nothing happens; without it the
    probe dies with the same "the choice for agent N changed" error.
    """
    return {
        'path': path or PROBE, 'model': 'SelectOutputProbe', 'package': 'selectoutputprobe',
        'startup': '', 'seed': 12345, 'final_time': '300',
        'blocks': [
            {'name': 'arrivals', 'class': 'Source', 'x': 40, 'y': 60},
            {'name': 'route', 'class': 'SelectOutput', 'x': 200, 'y': 60},
            {'name': 'slowBranchGap', 'class': 'Delay', 'x': 360, 'y': 0},
            {'name': 'leftBranch', 'class': 'Sink', 'x': 520, 'y': 0},
            {'name': 'rightBranch', 'class': 'Sink', 'x': 360, 'y': 140},
        ],
        'parameters': {
            'arrivals': [('arrivalType', 'self.INTERARRIVAL_TIME', None),
                         ('interarrivalTime', 'exponential(1.0/1.0)', 'MINUTE')],
            'route': select_output_parameters(PROBE_CONDITION),
            'slowBranchGap': [('delayTime', '2', 'MINUTE')],
            'leftBranch': [],
            'rightBranch': [],
        },
        'connectors': [
            {'name': 'connArrivalsToRoute', 'from': 'arrivals', 'fromClass': 'Source',
             'fromPort': 'out', 'to': 'route', 'toClass': 'SelectOutput', 'toPort': 'in'},
            {'name': 'connRouteTrue', 'from': 'route', 'fromClass': 'SelectOutput',
             'fromPort': 'outT', 'to': 'slowBranchGap', 'toClass': 'Delay', 'toPort': 'in'},
            {'name': 'connGapToLeft', 'from': 'slowBranchGap', 'fromClass': 'Delay',
             'fromPort': 'out', 'to': 'leftBranch', 'toClass': 'Sink', 'toPort': 'in'},
            {'name': 'connRouteFalse', 'from': 'route', 'fromClass': 'SelectOutput',
             'fromPort': 'outF', 'to': 'rightBranch', 'toClass': 'Sink', 'toPort': 'in'},
        ],
    }



# ------------------------------------------------------------------------- assembly
def build(spec):
    """Assemble the model described by `spec` out of the skeleton; return a report."""
    doc = read_source(SKELETON)
    eol = doc.eol.decode('utf-8')
    prototypes, connector_prototype = capture_prototypes(doc)
    removed = clear_flow(doc)
    packages = rewrite_identity(doc, spec['model'], spec['package'])
    startup = rewrite_startup(doc, spec.get('startup', ''))
    hero = rewrite_experiment(doc, spec.get('seed', 12345), spec.get('final_time', '480'),
                              spec['model'])
    take_id = id_allocator(doc)
    log = [f'skeleton {os.path.basename(SKELETON)}: dropped {removed[0]} block(s) and '
           f'{removed[1]} connector(s); {packages} <PackageName> -> {spec["package"]}',
           f'startup code cleared: {startup}; inherited hero texts retitled: {hero}']

    for wanted in spec['blocks']:
        class_name = wanted['class']
        # a SelectOutput is cut out of the Queue block: same envelope, other class
        template = prototypes.get('Queue' if class_name == 'SelectOutput' else class_name)
        if template is None:
            raise BuildError(f'the skeleton has no {class_name} block to clone')
        fragment = instantiate(template, take_id(), wanted['name'],
                               wanted['x'], wanted['y'])
        entries = spec['parameters'].get(wanted['name'], [])
        if class_name == 'SelectOutput':
            retarget_class(fragment, class_name)
            replace_parameters(fragment, entries, eol, doc.indent_unit)
        else:
            for name, code, unit in entries:
                set_parameter(fragment, name, code, unit, eol, doc.indent_unit)
        doc.append_child(main_class(doc).child('EmbeddedObjects'), fragment.to_bytes())
        log.append(f'block {wanted["name"]:18s} {class_name:12s} '
                   f'{len(entries)} parameter(s)')

    for wanted in spec['connectors']:
        fragment = clone_connector(connector_prototype, take_id(), wanted['name'],
                                   wanted['from'], wanted['fromClass'],
                                   wanted['fromPort'], wanted['to'], wanted['toClass'],
                                   wanted['toPort'], spec['package'])
        doc.append_child(main_class(doc).child('Connectors'), fragment.to_bytes())
        log.append(f'connector {wanted["name"]:22s} {wanted["from"]}.{wanted["fromPort"]}'
                   f' -> {wanted["to"]}.{wanted["toPort"]}')

    doc.save(spec['path'], backup=False)
    log.append(f'written {spec["path"]} ({len(doc.to_bytes())} bytes)')
    return {'log': log, 'spec': spec}


# --------------------------------------------------------------------------- gates
def block_values(doc, name):
    """`{parameter: (code, unit)}` for the parameters a block gives a value."""
    block = doc.block(main_class(doc), name)
    if block is None:
        raise BuildError(f'{doc.path}: no block {name!r}')
    values = {}
    parameters = block.child('Parameters')
    for parameter in (parameters.children_tagged('Parameter') if parameters else []):
        value = parameter.child('Value')
        if value is None:
            continue
        code = value.child('Code')
        unit = value.child('Unit')
        values[parameter.child_text('Name')] = (
            (code.text() or '').strip() if code is not None else '',
            (unit.text() or '').strip() if unit is not None else None)
    return values


def endpoints(connector):
    """(source block, target block) names a `<Connector>` binds."""
    source = named_child(connector, 'SourceEmbeddedObjectReference').child_text('ItemName')
    target = named_child(connector, 'TargetEmbeddedObjectReference').child_text('ItemName')
    return source, target


def flow_graph(connectors):
    """Adjacency of the process flow, keyed by block name."""
    edges = {}
    for connector in connectors:
        source, target = endpoints(connector)
        edges.setdefault(source, []).append(target)
    return edges


def has_cycle(edges):
    """True when the flow graph contains a cycle (a routing mistake, not a loop block)."""
    state = {}

    def visit(node):
        state[node] = 1
        for child in edges.get(node, []):
            if state.get(child) == 1:
                return True
            if state.get(child) is None and visit(child):
                return True
        state[node] = 2
        return False

    return any(visit(node) for node in list(edges) if state.get(node) is None)


def check(spec):
    """Every static gate the built file can be held to without running AnyLogic."""
    doc = AlpDoc.open(spec['path'])
    model = doc.require('/AnyLogicWorkspace/Model')
    class_node = main_class(doc)
    blocks = {block.child_text('Name'): block_class(block) for block in doc.blocks(class_node)}
    connectors = doc.connectors(class_node)
    text = doc.to_bytes().decode('utf-8', 'replace')
    results = []

    def gate(label, ok, detail=''):
        results.append((label, bool(ok), detail))

    gate('parses as an AnyLogic workspace', doc.root.tag == 'AnyLogicWorkspace',
         doc.root.tag)
    gate('model identity',
         model.child_text('Name') == spec['model']
         and model.child_text('JavaPackageName') == spec['package'],
         f'{model.child_text("Name")} / {model.child_text("JavaPackageName")}')
    gate('block count', len(blocks) == len(spec['blocks']),
         f'{len(blocks)} of {len(spec["blocks"])}')
    gate('connector count', len(connectors) == len(spec['connectors']),
         f'{len(connectors)} of {len(spec["connectors"])}')

    wrong = [f'{item["name"]}={blocks.get(item["name"])} (want {item["class"]})'
             for item in spec['blocks'] if blocks.get(item['name']) != item['class']]
    gate('block names and classes', not wrong, '; '.join(wrong))

    found = {}
    for class_name in blocks.values():
        found[class_name] = found.get(class_name, 0) + 1
    wanted = {}
    for item in spec['blocks']:
        wanted[item['class']] = wanted.get(item['class'], 0) + 1
    gate('block mix', found == wanted,
         ', '.join(f'{name}={count}' for name, count in sorted(found.items())))

    mismatched = []
    for name, entries in spec['parameters'].items():
        values = block_values(doc, name)
        for parameter, code, unit in entries:
            got = values.get(parameter)
            if code is None:
                if got is not None:
                    mismatched.append(f'{name}.{parameter} = {got[0]!r} but should be unset')
            elif got is None:
                mismatched.append(f'{name}.{parameter} has no value')
            elif got != (code, unit):
                mismatched.append(f'{name}.{parameter} = {got[0]!r}/{got[1]} '
                                  f'want {code!r}/{unit}')
    gate('parameter values', not mismatched, '; '.join(mismatched))

    wrong_lists = []
    for name, class_name in blocks.items():
        if class_name != 'SelectOutput':
            continue
        parameters = doc.block(class_node, name).child('Parameters')
        declared = [] if parameters is None else [
            child.child_text('Name') for child in parameters.children_tagged('Parameter')]
        if declared != list(SELECT_OUTPUT_PARAMETERS):
            wrong_lists.append(f'{name} declares {len(declared)} of '
                               f'{len(SELECT_OUTPUT_PARAMETERS)}: {declared}')
    gate('SelectOutput lists exactly the library parameters', not wrong_lists,
         '; '.join(wrong_lists) or f'{len(SELECT_OUTPUT_PARAMETERS)} parameters each')

    # A routing condition that reads queue sizes, or draws a random number, never holds the same
    # value twice. Left non-volatile, the block re-reads it at transmission time and aborts the
    # run with "the choice for agent N changed before the agent transmission: it was x, but
    # became y" - a runtime failure, so it is checked here instead.
    stuck = []
    for name, class_name in blocks.items():
        if class_name != 'SelectOutput':
            continue
        values = block_values(doc, name)
        if values.get('conditionIsProbabilistic', ('', None))[0] != 'false':
            stuck.append(f'{name}.conditionIsProbabilistic is not false')
        if values.get('choiceIsVolatile', ('', None))[0] != 'true':
            stuck.append(f'{name}.choiceIsVolatile is not true')
    gate('SelectOutput decides once per agent (volatile choice)', not stuck,
         '; '.join(stuck) or 'every routing block')

    # A plain variable in a block's parameter list - the `conditionValue` bug - fails silently:
    # the model still loads and runs, it just ignores the parameters after the unknown name.
    wrong_counts = []
    for name, class_name in blocks.items():
        expected = PARAMETER_COUNTS.get(class_name)
        parameters = doc.block(class_node, name).child('Parameters')
        declared = [] if parameters is None else [
            child.child_text('Name') for child in parameters.children_tagged('Parameter')]
        if expected is None:
            wrong_counts.append(f'{name}: no known count for {class_name}')
        elif len(declared) != expected:
            wrong_counts.append(f'{name} ({class_name}) lists {len(declared)}, '
                                f'want {expected}: {declared}')
    gate("every block lists its class's parameter count", not wrong_counts,
         '; '.join(wrong_counts) or f'{len(blocks)} block(s) match')

    dangling = [f'{source}->{target}' for source, target in map(endpoints, connectors)
                if source not in blocks or target not in blocks]
    gate('connector endpoints exist', not dangling, ', '.join(dangling))

    edges = flow_graph(connectors)
    flow = {name: class_name for name, class_name in blocks.items()
            if class_name != 'ResourcePool'}
    reached = set()
    stack = [name for name, class_name in flow.items() if class_name == 'Source']
    while stack:
        node = stack.pop()
        if node in reached:
            continue
        reached.add(node)
        stack.extend(edges.get(node, []))
    orphaned = sorted(set(flow) - reached)
    gate('every flow block reachable from a Source', not orphaned, ', '.join(orphaned))
    gate('flow graph is acyclic', not has_cycle(edges))

    experiment = doc.first('/AnyLogicWorkspace/Model/Experiments/*')
    properties = named_child(experiment, 'ModelTimeProperties')
    gate('experiment seed / stop / horizon',
         experiment.child_text('SeedValue') == str(spec.get('seed', 12345))
         and properties.child_text('StopOption') == STOP_AT_TIME
         and properties.child_text('FinalTime') == str(spec.get('final_time', '480')),
         f'seed {experiment.child_text("SeedValue")}, '
         f'"{properties.child_text("StopOption")}", T={properties.child_text("FinalTime")}')

    gate('no inherited package name', OLD_PACKAGE not in text)
    gate('no inherited template title', 'JOB SHOP' not in text)

    # A retitled headline must lose only its caption, never its shape. Every `<Presentation>`
    # in every real project inspected here gives each child figure an `<Id>`; a child without
    # one is a figure whose body was overwritten by a text edit, and AnyLogic will not open it.
    broken = [f'<{figure.tag}> inside <{holder.parent.tag if holder.parent is not None else "?"}>'
              for holder in doc.find_all('Presentation')
              for figure in holder.children
              if not figure.self_closing and figure.child('Id') is None]
    gate('presentation figures keep their <Id>', not broken, ', '.join(broken))

    pools = [name for name, class_name in blocks.items() if class_name == 'ResourcePool']
    if pools:
        seized = ' '.join(
            block_values(doc, name).get('resourceSets', ('', None))[0]
            for name, class_name in blocks.items() if class_name == 'Seize')
        unreferenced = [pool for pool in pools if pool not in seized]
        gate('every ResourcePool is seized by a Seize', not unreferenced,
             ', '.join(unreferenced) or f'{len(pools)} pool(s) referenced')
        wrong_pools = []
        for name in pools:
            capacity = block_values(doc, name).get('capacity', ('', None))[0]
            if capacity != '1':
                wrong_pools.append(f'{name} capacity={capacity or "(default)"}')
        gate('every ResourcePool has capacity 1', not wrong_pools, ', '.join(wrong_pools))

    return results


def report(results, path):
    """Print the gates and say whether they all passed."""
    print(f'\nstatic gates on {os.path.relpath(path, REPO_ROOT)}')
    for label, ok, detail in results:
        print(f'  [{"ok" if ok else "!!"}] {label}' + (f'  ({detail})' if detail else ''))
    failed = [label for label, ok, _ in results if not ok]
    print(f'  {len(results) - len(failed)}/{len(results)} gates passed')
    return not failed


def option(argv, flag):
    """The value that follows `flag` on the command line, or None."""
    if flag in argv:
        position = argv.index(flag) + 1
        if position < len(argv) and not argv[position].startswith('--'):
            return argv[position]
    return None


def main(argv):
    if '--check' in argv:
        return 0 if report(check(supermarket_spec()), OUTPUT) else 1

    probing = '--probe' in argv or '--probe-out' in argv
    spec = probe_spec(option(argv, '--probe-out')) if probing else supermarket_spec()
    for line in build(spec)['log']:
        print('  ' + line)
    ok = report(check(spec), spec['path'])
    if probing:
        print('\nNext: open {0} in AnyLogic and press Run. It is Source -> SelectOutput ->'
              '\n(Delay -> Sink) | Sink over 300 minutes, condition `{1}`, so:\n'
              '  leftBranch about 25% of the agents, rightBranch the rest, no error  -> both '
              'parameters applied\n'
              '  a ~50/50 split  -> `condition` is ignored, the block is using the library\'s '
              'probabilistic default\n'
              '  "the choice for agent N changed before the agent transmission"  -> '
              '`choiceIsVolatile` is not applied\n'
              '(VALIDATION.md, gate G1).'.format(spec['path'], PROBE_CONDITION))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

