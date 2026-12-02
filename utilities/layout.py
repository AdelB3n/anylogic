"""Deterministic geometry for generated models.

The numbers live in `config/layout.xml`; this module only turns a block graph into
coordinates, so re-running the generator never moves a block:

* a block's **column** is the number of steps on the longest chain that reaches it, so
  the flow reads left to right and a branch finger shares its column with its siblings;
* inside a column, blocks are stacked in specification order;
* resource pools sit on their own rows below the flow.

Nothing here is random and nothing depends on the clock, which is what makes the
generated file reproducible byte for byte.
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass


class LayoutError(RuntimeError):
    """config/layout.xml is missing or does not carry the numbers it must."""


@dataclass(frozen=True)
class FlowGrid:
    origin_x: int = 40
    origin_y: int = 40
    column_step: int = 180
    row_step: int = 90


@dataclass(frozen=True)
class PoolGrid:
    origin_x: int = 40
    origin_y: int = 260
    row_step: int = 60


@dataclass
class Layout:
    """Grid settings plus the placement algorithm that uses them."""

    flow: FlowGrid = FlowGrid()
    pools: PoolGrid = PoolGrid()

    # ---------------------------------------------------------------- loading
    @classmethod
    def defaults(cls):
        return cls()

    @classmethod
    def from_file(cls, path):
        if not os.path.exists(path):
            raise LayoutError(f'layout file not found: {path}')
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            raise LayoutError(f'{path}: not well-formed XML ({exc})') from exc
        if root.tag != 'layout':
            raise LayoutError(f'{path}: root element is <{root.tag}>, expected <layout>')
        flow_node = root.find('flow')
        pool_node = root.find('pools')
        if flow_node is None or pool_node is None:
            raise LayoutError(f'{path}: <flow> and <pools> are both required')
        return cls(flow=_numbers(FlowGrid, flow_node, path),
                   pools=_numbers(PoolGrid, pool_node, path))

    # ---------------------------------------------------------------- placement
    def place(self, nodes, edges):
        """Coordinates for `nodes` (declaration order) given (from, to) `edges`."""
        names = list(dict.fromkeys(nodes))
        index = {name: position for position, name in enumerate(names)}
        successors = {name: [] for name in names}
        indegree = {name: 0 for name in names}
        for source, target in edges:
            if source in index and target in index and source != target:
                if target not in successors[source]:
                    successors[source].append(target)
                    indegree[target] += 1

        layer = {name: 0 for name in names}
        ready = [name for name in names if indegree[name] == 0]
        seen = []
        while ready:
            current = ready.pop(0)
            seen.append(current)
            for successor in successors[current]:
                layer[successor] = max(layer[successor], layer[current] + 1)
                indegree[successor] -= 1
                if indegree[successor] == 0:
                    ready.append(successor)

        # A cycle cannot be layered; the remaining blocks share the column after the
        # deepest resolved one, so the run still produces a usable drawing.
        deepest = max([layer[name] for name in seen], default=-1)
        for name in names:
            if name not in seen:
                layer[name] = deepest + 1

        rows = {}
        coordinates = {}
        for name in names:
            column = layer[name]
            row = rows.get(column, 0)
            rows[column] = row + 1
            coordinates[name] = (self.flow.origin_x + column * self.flow.column_step,
                                 self.flow.origin_y + row * self.flow.row_step)
        return coordinates

    def place_pools(self, names):
        """Coordinates for resource pools: one per row, below the flow."""
        return {name: (self.pools.origin_x, self.pools.origin_y + position * self.pools.row_step)
                for position, name in enumerate(dict.fromkeys(names))}


def load(root):
    """Load `config/layout.xml` from a repository root; falls back to the defaults."""
    path = os.path.join(root, 'config', 'layout.xml')
    return Layout.defaults() if not os.path.exists(path) else Layout.from_file(path)


def _numbers(cls, node, path):
    values = {}
    for field_name in cls.__dataclass_fields__:
        attribute = ''.join(part.capitalize() if position else part
                            for position, part in enumerate(field_name.split('_')))
        raw = node.get(attribute)
        if raw is None:
            raise LayoutError(f'{path}: <{node.tag}> is missing @{attribute}')
        try:
            values[field_name] = int(float(raw))
        except ValueError as exc:
            raise LayoutError(f'{path}: @{attribute}={raw!r} is not a number') from exc
    return cls(**values)


def load(root):
    """Load `config/layout.xml` from a repository root; falls back to the defaults."""
    path = os.path.join(root, 'config', 'layout.xml')
    return Layout.defaults() if not os.path.exists(path) else Layout.from_file(path)
