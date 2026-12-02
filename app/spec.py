"""Specification loading and normalization.

One normalized shape serves both inputs, so a hand-written spec and the machine-parsed
`specifications/spec_graph.json` cannot drift apart:

    {
      "settings":    { "timeUnit": "hours", "modelTimeHours": 8760, "seed": "12345" },
      "agentTypes":  [ { "name": "Order", "parameters": [...] } ],
      "pools":       [ { "name": "Planner", "capacity": 1, "shift": "workShift" } ],
      "blocks":      [ { "type": "Source", "name": "orderRelease", "pools": [],
                         "delay": null,
                         "parameters": [ { "name": "interarrivalTime",
                                           "value": "exponential(1.0/10.0)",
                                           "unit": "MINUTE" } ] } ],
      "blockTypes":  { "Source": 1, "Service": 17 },
      "connections": [ { "from": "orderRelease", "to": "openOrder" } ]
    }

`blocks[].parameters` is an addition to the PowerShell schema: it is how a hand-written
spec asks for a parameter value without an operation list. Every name in it is checked
against `catalog/_capability_matrix.json` before anything is written.

Nothing here decides whether a requirement can be built - that is `app/planner.py`.
This module only guarantees the shape: identifiers are legal, names are unique,
numbers parse, and unknown connection endpoints are reported instead of silently kept.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import jsonio

IDENTIFIER = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

# Mirrors ConvertTo-TimeUnit in scripts\New-ModelFromTemplate.ps1.
TIME_UNITS = {
    'hour': 'HOUR', 'hours': 'HOUR',
    'minute': 'MINUTE', 'minutes': 'MINUTE',
    'second': 'SECOND', 'seconds': 'SECOND',
    'day': 'DAY', 'days': 'DAY',
    'week': 'WEEK', 'weeks': 'WEEK',
}


class SpecError(RuntimeError):
    """The specification is structurally wrong; the message names the field."""


@dataclass
class Settings:
    time_unit_text: str | None = None
    time_unit: str | None = None          # AnyLogic enum, e.g. HOUR
    model_time_hours: float | None = None
    seed: str = '12345'

    @property
    def final_time_text(self):
        return None if self.model_time_hours is None else number_text(
            self.model_time_hours)


@dataclass
class Block:
    index: int
    type: str
    name: str
    pools: tuple = ()
    delay: str | None = None
    parameters: tuple = ()
    delay_text: str | None = None     # what the spec document said, for the plan


@dataclass
class Pool:
    name: str
    capacity: str | None = None
    shift: str | None = None


@dataclass
class Connection:
    source: str
    target: str
    condition: str | None = None
    probability: str | None = None


@dataclass
class Spec:
    path: str | None
    settings: Settings
    blocks: list = field(default_factory=list)
    pools: list = field(default_factory=list)
    connections: list = field(default_factory=list)
    block_types: dict = field(default_factory=dict)
    agent_types: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    sha256: str = ''

    @property
    def root(self):
        return os.path.dirname(self.path) if self.path else ''

    def block(self, name):
        for block in self.blocks:
            if block.name == name:
                return block
        return None

    def pool(self, name):
        for pool in self.pools:
            if pool.name == name:
                return pool
        return None

    @property
    def model_name(self):
        """Default file name, mirroring the PowerShell fallback (`Model_<agent>`)."""
        if self.agent_types:
            first = self.agent_types[0]
            name = first.get('name') if isinstance(first, dict) else None
            if name:
                return 'Model_' + str(name)
        return 'GeneratedModel'

    def type_counts(self):
        """Spec block type -> occurrences, taking the declared table when present."""
        counts = dict(self.block_types)
        for block in self.blocks:
            counts.setdefault(block.type, 0)
        if not self.block_types:
            counts = {}
            for block in self.blocks:
                counts[block.type] = counts.get(block.type, 0) + 1
        return counts


def number_text(value):
    """Render a JSON number the way PowerShell's `[string][double]` does."""
    if isinstance(value, bool) or value is None:
        raise SpecError(f'{value!r} is not a number')
    if isinstance(value, int):
        return str(value)
    try:
        number = float(value.strip() if isinstance(value, str) else value)
    except (TypeError, ValueError) as exc:
        raise SpecError(f'{value!r} is not a number') from exc
    return str(int(number)) if number.is_integer() else repr(number)


def to_float(value):
    """Parse a JSON number or numeric string; `None` when there is nothing to parse."""
    if value is None or value == '':
        return None
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise SpecError(f'{value!r} is not numeric') from exc


def value_text(value):
    """Render a spec value: numbers as PowerShell would, expressions verbatim.

    A delay in a real specification is a Java expression (`triangular(0.5, 1, 1.5)`) or a
    number; both are written into the model as they stand, so only the numeric form is
    normalized.
    """
    if isinstance(value, bool) or value is None:
        raise SpecError(f'{value!r} is not a value')
    if isinstance(value, (int, float)):
        return number_text(value)
    text = str(value).strip()
    if not text:
        raise SpecError('an empty string is not a value')
    try:
        return number_text(text)
    except (ValueError, SpecError):
        return text


def identifier(value, what):
    text = '' if value is None else str(value).strip()
    if not IDENTIFIER.match(text):
        raise SpecError(f'{what} {text!r} is not a legal AnyLogic identifier '
                        f'(letters, digits, underscore; no spaces)')
    return text


def _text(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def load(path):
    """Read and normalize a specification file."""
    spec = normalize(jsonio.read_json(path), path=path)
    spec.sha256 = jsonio.sha256_file(path)
    return spec


def normalize(data, path=None):
    """Turn a raw JSON document into a validated `Spec`."""
    where = os.path.basename(path) if path else 'specification'
    if not isinstance(data, dict):
        raise SpecError(f'{where}: the document must be a JSON object')

    warnings = []
    settings = _settings(data.get('settings'), where, warnings)

    blocks = []
    seen = set()
    raw_blocks = data.get('blocks')
    if not isinstance(raw_blocks, list) or not raw_blocks:
        raise SpecError(f'{where}: "blocks" must be a non-empty list')
    for position, raw in enumerate(raw_blocks, start=1):
        if not isinstance(raw, dict):
            raise SpecError(f'{where}: blocks[{position}] must be an object')
        name = identifier(raw.get('name'), f'{where}: blocks[{position}].name')
        if name in seen:
            raise SpecError(f'{where}: block name {name!r} appears twice')
        seen.add(name)
        block_type = str(raw.get('type') or '').strip()
        if not block_type:
            raise SpecError(f'{where}: block {name!r} has no "type"')
        delay = raw.get('delay')
        blocks.append(Block(
            index=int(raw.get('index') or position),
            type=block_type,
            name=name,
            pools=tuple(str(pool) for pool in (raw.get('pools') or [])),
            delay=None if delay in (None, '') else value_text(delay),
            parameters=tuple(_parameters(raw.get('parameters'), where, name)),
            delay_text=_text(raw.get('delayText')),
        ))

    pools = []
    raw_pools = data.get('pools') or []
    if not isinstance(raw_pools, list):
        raise SpecError(f'{where}: "pools" must be a list')
    for position, raw in enumerate(raw_pools, start=1):
        if not isinstance(raw, dict):
            raise SpecError(f'{where}: pools[{position}] must be an object')
        name = identifier(raw.get('name'), f'{where}: pools[{position}].name')
        if name in seen:
            raise SpecError(f'{where}: pool {name!r} clashes with another name')
        seen.add(name)
        capacity = raw.get('capacity')
        pools.append(Pool(
            name=name,
            capacity=None if capacity in (None, '') else value_text(capacity),
            shift=_text(raw.get('shift')),
        ))

    connections = []
    raw_connections = data.get('connections') or []
    if not isinstance(raw_connections, list):
        raise SpecError(f'{where}: "connections" must be a list')
    for position, raw in enumerate(raw_connections, start=1):
        if not isinstance(raw, dict):
            raise SpecError(f'{where}: connections[{position}] must be an object')
        source = identifier(raw.get('from'), f'{where}: connections[{position}].from')
        target = identifier(raw.get('to'), f'{where}: connections[{position}].to')
        for endpoint in (source, target):
            if endpoint not in seen:
                warnings.append(f'connection {source} -> {target}: {endpoint!r} is not a '
                                f'specified block; the edge is skipped')
                break
        connections.append(Connection(
            source=source,
            target=target,
            condition=_text(raw.get('condition')),
            probability=None if raw.get('probability') in (None, '')
            else value_text(raw.get('probability')),
        ))

    raw_types = data.get('blockTypes')
    block_types = {}
    if isinstance(raw_types, dict):
        block_types = {str(key): int(value) for key, value in raw_types.items()}

    agent_types = data.get('agentTypes') or []
    if not isinstance(agent_types, list):
        raise SpecError(f'{where}: "agentTypes" must be a list')

    return Spec(path=path, settings=settings, blocks=blocks, pools=pools,
                connections=connections, block_types=block_types,
                agent_types=[agent for agent in agent_types if isinstance(agent, dict)],
                warnings=warnings)


def _settings(raw, where, warnings):
    if raw is None:
        warnings.append(f'{where}: no "settings" object; defaults are used '
                        f'(seed 12345, no final time)')
        return Settings()
    if not isinstance(raw, dict):
        raise SpecError(f'{where}: "settings" must be an object')
    text = _text(raw.get('timeUnit'))
    unit = TIME_UNITS.get(text.lower()) if text else None
    if text and unit is None:
        warnings.append(f'{where}: time unit {text!r} is not one of '
                        f'{", ".join(sorted(set(TIME_UNITS)))}; no unit is written')
    seed = raw.get('seed')
    return Settings(
        time_unit_text=text,
        time_unit=unit,
        model_time_hours=to_float(raw.get('modelTimeHours')),
        seed='12345' if seed in (None, '') else str(seed).strip(),
    )


def _parameters(raw, where, block):
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise SpecError(f'{where}: block {block!r} "parameters" must be a list')
    parsed = []
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise SpecError(f'{where}: {block}.parameters[{position}] must be an object')
        name = identifier(item.get('name'), f'{where}: {block}.parameters[{position}]')
        value = item.get('value')
        if value is None:
            raise SpecError(f'{where}: {block}.parameters[{position}] has no "value"')
        parsed.append({'name': name, 'value': str(value),
                       'unit': _text(item.get('unit')),
                       'unitClass': _text(item.get('unitClass'))})
    return parsed

