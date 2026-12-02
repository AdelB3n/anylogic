"""Read-only access to `catalog/`: templates, block classes, ports, cloneable parameters.

Everything the generator decides comes from these four files, which are produced by
`scripts/Get-AlpInventory.ps1` and `scripts/Build-Catalog.ps1`:

    catalog/index.json               one record per template (sha256, counts, capabilities)
    catalog/_capability_matrix.json  blockClasses[] with cloneableParameters, absentClasses[]
    catalog/_port_vocabulary.json    per-class port names observed in real files
    catalog/_raw_alp_inventory.json  per-project block names - the only place where a
                                     cloneable *instance* name is recorded

None of them is written here. `python -m app catalog` only checks that they agree with
`templates/`, so a stale catalog cannot quietly produce a wrong model.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from . import jsonio

IDENTIFIER = r'^[A-Za-z_][A-Za-z0-9_]*$'


class CatalogError(RuntimeError):
    """A catalog file is missing, unreadable, or does not describe what was asked."""


@dataclass(frozen=True)
class Prototype:
    """A block instance in a donor template that can be cloned."""

    file: str        # repository-relative with backslashes, as recorded in index.json
    block: str       # instance name inside the donor class
    class_name: str  # AnyLogic block class (Source, Delay, ...)
    donor_class: str # agent class that hosts it (Main in every template here)

    @property
    def reference(self) -> str:
        """`smallfactory\\smallfactory.alp::sourcebodies`, the form the PS tools accept."""
        return f'{self.file}::{self.block}'


class Catalog:
    """The verified facts about `templates/`, as recorded by the PowerShell pipeline."""

    def __init__(self, root=None):
        self.root = root or jsonio.repo_root()
        self.dir = os.path.join(self.root, 'catalog')
        self.index = self._load('index.json')
        self.matrix = self._load('_capability_matrix.json')
        self.vocabulary = self._load('_port_vocabulary.json')
        self.inventory = self._load('_raw_alp_inventory.json')

    def _load(self, name):
        path = os.path.join(self.dir, name)
        try:
            return jsonio.read_json(path)
        except jsonio.JsonIOError as exc:
            raise CatalogError(f'{exc}; run scripts\\Get-AlpInventory.ps1 and '
                               f'scripts\\Build-Catalog.ps1 first') from exc

    # ---------------------------------------------------------------- templates
    @property
    def templates(self):
        return self.index.get('templates', [])

    def template(self, name_or_file):
        """Look a template up by name, folder, file or id."""
        wanted = str(name_or_file).replace('\\', '/').lower()
        for template in self.templates:
            candidates = {str(template.get(key, '')).replace('\\', '/').lower()
                          for key in ('id', 'name', 'file', 'folder')}
            if wanted in candidates:
                return template
        raise CatalogError(f'template {name_or_file!r} is not in catalog/index.json')

    def template_path(self, template):
        """Absolute path of a template record or file name, verified to exist."""
        record = self.template(template) if isinstance(template, str) else template
        path = os.path.join(self.root, 'templates', record['file'].replace('\\', os.sep))
        if not os.path.exists(path):
            raise CatalogError(f'template file is missing: {path}')
        return path

    def template_sha256(self, template):
        record = self.template(template) if isinstance(template, str) else template
        return str(record.get('sha256', '')).upper()

    # ---------------------------------------------------------------- block classes
    def class_records(self):
        return self.matrix.get('blockClasses', [])

    def classes(self):
        """Block classes a model may use: the library ones, not model-local agents."""
        return [record['class'] for record in self.class_records()
                if record.get('family') != 'model-local']

    def model_local_classes(self):
        return [record['class'] for record in self.class_records()
                if record.get('family') == 'model-local']

    def record(self, class_name):
        for record in self.class_records():
            if record['class'] == class_name:
                return record
        return None

    def has(self, class_name):
        return self.record(class_name) is not None

    def family(self, class_name):
        record = self.record(class_name)
        return None if record is None else record.get('family')

    def instance_count(self, class_name):
        record = self.record(class_name)
        return 0 if record is None else int(record.get('instances', 0))

    def cloneable_parameters(self, class_name):
        """The parameter write whitelist: names observed on real instances of the class."""
        record = self.record(class_name)
        return [] if record is None else list(record.get('cloneableParameters') or [])

    def parameters_allowed(self, class_name, parameter):
        return parameter in self.cloneable_parameters(class_name)

    def absent_classes(self):
        """Classes the library does not contain, with no legal substitute."""
        return [record['class'] for record in self.matrix.get('absentClasses', [])]

    # ---------------------------------------------------------------- vocabularies
    def time_units(self):
        """Every `<Unit Class="TimeUnits">` value that actually occurs in `templates/`."""
        found = set()
        for project in self.inventory.get('projects', []):
            for agent_class in project.get('classes', []):
                for block in agent_class.get('blocks', []):
                    for parameter in (block.get('configuredParameters') or {}).values():
                        if parameter.get('unitClass') == 'TimeUnits' and parameter.get('unit'):
                            found.add(str(parameter['unit']))
        return sorted(found)

    def model_time_units(self):
        """Every `Model/ModelTimeUnit` the templates declare (for example `Minute`)."""
        return sorted({str(template.get('timeUnit')) for template in self.templates
                       if template.get('timeUnit')})

    # ---------------------------------------------------------------- ports
    def all_ports(self, class_name):
        record = self.vocabulary.get(class_name) or {}
        return list(record.get('allPorts') or [])

    def ports_documented(self, class_name):
        return bool(self.all_ports(class_name))

    def port_roles(self, class_name):
        """(input ports, output ports), derived from the port names AnyLogic exported.

        `declaredSource`/`declaredTarget` in the catalog are XML `<Connector>` element sides,
        not flow directions: `Source.out` is recorded on both sides across the templates
        (`smallfactory` writes `Queue.in -> Source.out`, `JOB SHOP` also writes
        `Source.out -> MoveTo.in`), and `PedSelectOutput` mixes `in` with `out1` on one side.
        Roles are therefore read from the names themselves (`in`, `out`, `out1`, ...); the gate
        only requires that a port exists in `allPorts`, exactly like `Assert-Port`.
        """
        ports = self.all_ports(class_name)
        inputs = [port for port in ports if not _looks_like_output(port)]
        outputs = [port for port in ports if _looks_like_output(port)]
        return inputs, outputs

    def port_usage(self, class_name):
        """(ports on the declared Source side, ports on the declared Target side), verbatim.

        XML element sides, never flow directions: `Source.out` is a `declaredSource` in one
        template and a `declaredTarget` in another. Use `port_roles` or `all_ports` to reason
        about which way a model flows.
        """
        record = self.vocabulary.get(class_name) or {}
        return (list(record.get('declaredSource') or []),
                list(record.get('declaredTarget') or []))

    def assert_port(self, class_name, port, block):
        """Raise unless `port` is a port AnyLogic has actually exported for the class."""
        ports = self.all_ports(class_name)
        if not ports:
            raise CatalogError(f'no port vocabulary for block class {class_name!r} (block '
                               f'{block!r}); add a template that uses it')
        if port not in ports:
            raise CatalogError(f'port {port!r} is not legal on {class_name} (block '
                               f'{block!r}). Legal ports: {", ".join(ports)}')

    # ---------------------------------------------------------------- prototypes
    def donors_of(self, class_name):
        """Every template holding a cloneable instance of the class, in inventory order."""
        found = []
        for project in self.inventory.get('projects', []):
            for agent_class in project.get('classes', []):
                for block in agent_class.get('blocks', []):
                    if block.get('class') == class_name:
                        found.append(Prototype(file=project['file'], block=block['name'],
                                               class_name=class_name,
                                               donor_class=agent_class['name']))
        return found

    def prototype(self, class_name):
        """The instance the PowerShell pipeline clones: the first one found."""
        found = self.donors_of(class_name)
        if not found:
            raise CatalogError(f'no instance of {class_name!r} exists in templates/, so '
                               f'nothing can be cloned')
        return found[0]


def _looks_like_output(port):
    return port.lower().startswith('out')


def load(root=None):
    """Convenience: a `Catalog` for the repository holding this package."""
    return Catalog(root=root)
