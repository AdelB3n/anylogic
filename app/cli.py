"""Command line: `python -m app <command>`.

    plan       write PLAN.md and stop            (dry run, default)
    generate   write PLAN.md, then the project   (dry run unless --apply)
    validate   run the structural gates over an existing .alp
    inventory  check templates/ against catalog/ (drift report)
    catalog    check that the catalog files agree with each other and with templates/

Exit codes, the same as the PowerShell pipeline: `0` success, `1` a gate or an input
failed, `2` the specification asks for blocks the library cannot express (the run is
blocked and only PLAN.md is written).
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

from . import jsonio, spec as spec_module
from .alpdoc import AlpDoc, AlpError
from .builder import Builder, BuilderError
from .catalog import Catalog, CatalogError
from .planner import build as build_plan, write_plan
from . import docs, validator

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 2


def _catalog(args):
    return Catalog(root=args.root or jsonio.repo_root())


def _load(args, cat):
    path = args.spec or os.path.join(cat.root, 'specifications', 'example.json')
    spec = spec_module.load(path)
    for warning in spec.warnings:
        print(f'warning: {warning}')
    return spec


def _plan(args, cat):
    spec = _load(args, cat)
    out_root = args.out or os.path.join(cat.root, 'generated')
    return build_plan(spec, cat, model_name=args.model_name, template=args.template,
                      out_root=out_root)


def _report(plan):
    print(f'status      : {"BLOCKED" if plan.blocked else "READY"}')
    print(f'template    : {plan.template_file}')
    print(f'operations  : {len(plan.ops)} ({len(plan.unsupported)} unsupported)')
    print(f'model       : {plan.alp_path}')


def cmd_plan(args):
    cat = _catalog(args)
    plan = _plan(args, cat)
    path = write_plan(plan)
    print(f'plan        : {path}')
    _report(plan)
    return EXIT_BLOCKED if plan.blocked else EXIT_OK


def cmd_generate(args):
    cat = _catalog(args)
    plan = _plan(args, cat)
    jsonio.ensure_dir(plan.model_dir)
    print(f'plan        : {write_plan(plan)}')
    _report(plan)
    if plan.blocked:
        print('\nThe library cannot express every block of this specification, so no .alp '
              'was written. See section 4 of PLAN.md.')
        return EXIT_BLOCKED
    if not args.apply:
        print('\nDry run only. Re-run with --apply to write the project.')
        return EXIT_OK
    result = Builder(plan).run(apply=True, backup=args.backup)
    print(f'\nwritten     : {result.path}')
    for gate in result.gates:
        print(f'  [{"PASS" if gate["ok"] else "FAIL"}] {gate["gate"]}: {gate["detail"]}')
    for path in docs.write_all(plan, result, plan.model_dir):
        print(f'written     : {path}')
    print(f'sha256      : {jsonio.sha256_file(result.path)}')
    print('compile     : NOT COMPILED IN ANYLOGIC')
    return EXIT_OK if result.ok else EXIT_FAIL


def cmd_validate(args):
    cat = _catalog(args)
    doc = AlpDoc.open(args.alp)
    gates = validator.validate(doc, cat)
    for gate in gates:
        print(f'  [{"PASS" if gate["ok"] else "FAIL"}] {gate["gate"]}: {gate["detail"]}')
    return EXIT_OK if all(gate['ok'] for gate in gates) else EXIT_FAIL


def cmd_inventory(args):
    """Compare `templates/` with what the catalog says about it.

    This is a drift check, not a second inventory implementation: the catalog stays owned
    by `scripts/Get-AlpInventory.ps1` + `scripts/Build-Catalog.ps1`, and this command
    proves the two have not gone out of step.
    """
    cat = _catalog(args)
    problems = []
    pattern = os.path.join(cat.root, 'templates', '**', '*.alp')
    found = {path for path in glob.glob(pattern, recursive=True)
             if not os.path.basename(path).endswith('.original.alp')}
    for template in cat.templates:
        path = cat.template_path(template)
        if jsonio.sha256_file(path) != str(template.get('sha256', '')).upper():
            problems.append(f'{template["file"]}: sha256 differs from catalog/index.json')
            continue
        doc = AlpDoc.open(path)
        classes = validator.class_nodes(doc)
        blocks = sum(len(doc.blocks(node)) for node in classes)
        connectors = sum(len(doc.connectors(node)) for node in classes)
        if blocks != int(template.get('blockCount') or 0):
            problems.append(f'{template["file"]}: {blocks} blocks on disk, '
                            f'{template.get("blockCount")} in the catalog')
        if connectors != int(template.get('connectorCount') or 0):
            problems.append(f'{template["file"]}: {connectors} connectors on disk, '
                            f'{template.get("connectorCount")} in the catalog')
    listed = {os.path.normcase(cat.template_path(t)) for t in cat.templates}
    for path in sorted(found):
        if os.path.normcase(path) not in listed:
            problems.append(f'{jsonio.rel(path, cat.root)}: on disk but not in the catalog')
    print(f'templates   : {len(cat.templates)} in the catalog, {len(found)} on disk')
    print(f'block classes: {len(cat.classes())} library, '
          f'{len(cat.model_local_classes())} model-local')
    for problem in problems:
        print(f'  [DRIFT] {problem}')
    print('inventory   : ' + ('in step with catalog/' if not problems
                              else f'{len(problems)} difference(s)'))
    return EXIT_OK if not problems else EXIT_FAIL


def cmd_catalog(args):
    """Check that the four catalog files agree with each other."""
    cat = _catalog(args)
    problems = []
    classes = set(cat.classes()) | set(cat.model_local_classes())
    for record in cat.class_records():
        for parameter in record.get('cloneableParameters') or []:
            if not isinstance(parameter, str):
                problems.append(f'{record["class"]}: non-string cloneable parameter')
    for name in cat.vocabulary:
        if name not in classes:
            problems.append(f'port vocabulary names unknown class {name}')
        if not cat.all_ports(name):
            problems.append(f'port vocabulary for {name} lists no ports')
    for template in cat.templates:
        for block_class in template.get('blockClasses', {}):
            if block_class not in classes:
                problems.append(f'{template["file"]} uses unknown class {block_class}')
    for absent in cat.absent_classes():
        if absent in classes:
            problems.append(f'{absent} is both present and absent in the matrix')
    print(f'block classes: {len(cat.classes())} library, '
          f'{len(cat.absent_classes())} absent, {len(cat.model_local_classes())} model-local')
    print(f'time units   : {", ".join(cat.time_units()) or "none"} '
          f'(model units: {", ".join(cat.model_time_units()) or "none"})')
    for problem in problems:
        print(f'  [INCONSISTENT] {problem}')
    print('catalog     : ' + ('consistent' if not problems
                              else f'{len(problems)} inconsistency(ies)'))
    return EXIT_OK if not problems else EXIT_FAIL


def build_parser():
    parser = argparse.ArgumentParser(
        prog='python -m app',
        description='Generate an AnyLogic .alp model from a specification, using only '
                    'blocks that exist in templates/.')
    parser.add_argument('--root', help='repository root (default: discovered)')
    sub = parser.add_subparsers(dest='command', required=True)

    for name, handler in (('plan', cmd_plan), ('generate', cmd_generate)):
        node = sub.add_parser(name)
        node.add_argument('--spec', help='specification JSON (default: '
                                         'specifications/example.json)')
        node.add_argument('--model-name', help='model name and file stem')
        node.add_argument('--template', help='force a donor template instead of ranking')
        node.add_argument('--out', help='output root (default: generated/)')
        node.set_defaults(handler=handler)
        if name == 'generate':
            node.add_argument('--apply', action='store_true',
                              help='write the .alp and the documents')
            node.add_argument('--no-backup', dest='backup', action='store_false',
                              help='do not keep a .bak of a file that already exists')
            node.set_defaults(backup=True)

    node = sub.add_parser('validate', help='run the structural gates over an .alp')
    node.add_argument('--alp', required=True, help='path of the .alp to check')
    node.set_defaults(handler=cmd_validate)

    node = sub.add_parser('inventory', help='check templates/ against catalog/')
    node.set_defaults(handler=cmd_inventory)

    node = sub.add_parser('catalog', help='check the catalog files against each other')
    node.set_defaults(handler=cmd_catalog)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (CatalogError, BuilderError, AlpError, spec_module.SpecError,
            jsonio.JsonIOError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return EXIT_FAIL
