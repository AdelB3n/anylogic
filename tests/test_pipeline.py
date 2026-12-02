"""End to end: plan, parity with the PowerShell plan, build, gates, documents."""

import os
import re
import shutil
import tempfile
import unittest

from app import builder, catalog as catalog_module, docs, jsonio, planner, spec, validator
from app.alpdoc import AlpDoc

ROOT = jsonio.repo_root(os.path.dirname(__file__))

# The only lines allowed to differ between the PowerShell plan and this one: the line that
# names the generator and the three re-run commands, because they name the tool itself.
ALLOWED = re.compile(r'^(Generated .* by `.*`\.|    (powershell|python) .*)$')


def normalized(text):
    return [line for line in text.replace('\r\n', '\n').split('\n')
            if not ALLOWED.match(line)]


class ParityTest(unittest.TestCase):
    """The port must reproduce the plan the PowerShell pipeline produced."""

    @classmethod
    def setUpClass(cls):
        cls.catalog = catalog_module.Catalog(root=ROOT)
        cls.reference = jsonio.read_text(os.path.join(ROOT, 'generated', 'telaiotech_asis',
                                                      'PLAN.md'))

    def test_blocked_plan_matches_the_powershell_plan_line_for_line(self):
        loaded = spec.load(os.path.join(ROOT, 'specifications', 'spec_graph.json'))
        plan = planner.build(loaded, self.catalog, model_name='TelaioTech_ASIS',
                             out_root=os.path.join(tempfile.gettempdir(), 'parity'))
        mine = normalized(planner.plan_markdown(plan))
        theirs = normalized(self.reference)
        self.assertEqual(len(mine), len(theirs))
        for position, (left, right) in enumerate(zip(mine, theirs)):
            self.assertEqual(left, right, f'line {position + 1} of PLAN.md differs')
        self.assertTrue(plan.blocked)
        self.assertEqual(len(plan.unsupported), 7)

    def test_requirements_are_resolved_the_same_way(self):
        loaded = spec.load(os.path.join(ROOT, 'specifications', 'spec_graph.json'))
        plan = planner.build(loaded, self.catalog)
        kinds = {item.type: item.kind for item in plan.resolved}
        self.assertEqual(kinds['Source'], 'direct')
        self.assertEqual(kinds['Service'], 'composite')
        self.assertEqual(kinds['Sink'], 'direct')
        self.assertEqual(kinds['SelectOutput'], 'unsupported')
        self.assertEqual(kinds['Split'], 'unsupported')
        self.assertEqual(kinds['ResourcePool'], 'direct')
        self.assertEqual(plan.template_file, 'JOB SHOP\\JOB SHOP.alp')


class BuildTest(unittest.TestCase):
    """Build the example specification and check the result."""

    @classmethod
    def setUpClass(cls):
        cls.catalog = catalog_module.Catalog(root=ROOT)
        cls.out = tempfile.mkdtemp(prefix='alp-build-')
        loaded = spec.load(os.path.join(ROOT, 'specifications', 'example.json'))
        cls.plan = planner.build(loaded, cls.catalog, model_name='ExampleDesk',
                                 out_root=cls.out)
        cls.result = builder.Builder(cls.plan).run()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def test_the_model_is_written_next_to_a_backup(self):
        self.assertTrue(os.path.exists(self.result.path))
        self.assertTrue(os.path.exists(self.result.path + '.bak'))
        self.assertTrue(self.result.apply)

    def test_every_gate_passes(self):
        failed = [gate for gate in self.result.gates if not gate['ok']]
        self.assertEqual(failed, [])
        self.assertGreaterEqual(len(self.result.gates), 10)
        self.assertTrue(self.result.ok)

    def test_the_structure_is_what_the_plan_promised(self):
        summary = self.result.summary
        self.assertEqual(summary['modelName'], 'ExampleDesk')
        self.assertEqual(summary['javaPackage'], 'exampledesk')
        self.assertEqual(summary['blocks'], 7)
        self.assertEqual(summary['connectors'], 5)
        names = [op.target for op in self.plan.ops if op.kind == 'block']
        self.assertIn('service_seize', names)
        self.assertIn('Agents', names)

    def test_the_output_keeps_the_donor_physical_format(self):
        raw = jsonio.read_bytes(self.result.path)
        self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
        self.assertIn(b'\r\n', raw)
        self.assertIn(b'\r\n\t\t\t\t<EmbeddedObject>', raw)

    def test_parameter_values_and_units_are_written(self):
        raw = jsonio.read_bytes(self.result.path)
        self.assertIn(b'<Code><![CDATA[exponential(1.0/10.0)]]></Code>', raw)
        self.assertIn(b'<Unit Class="TimeUnits"><![CDATA[MINUTE]]></Unit>', raw)
        self.assertIn(b'<Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit>', raw)
        self.assertIn(b'<Code><![CDATA[0.1]]></Code>', raw)

    def test_the_templates_are_untouched(self):
        gate = next(item for item in self.result.gates
                    if item['gate'] == 'templates untouched')
        self.assertTrue(gate['ok'])

    def test_documents_are_written(self):
        written = docs.write_all(self.plan, self.result, self.plan.model_dir)
        self.assertEqual(len(written), 3)
        for path in written:
            self.assertGreater(os.path.getsize(path), 200)
        validation = jsonio.read_text(os.path.join(self.plan.model_dir, 'VALIDATION.md'))
        self.assertIn('NOT COMPILED IN ANYLOGIC', validation)
        self.assertIn('| donor fidelity | PASS |', validation)

    def test_a_second_run_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as other:
            again = builder.Builder(planner.build(
                spec.load(os.path.join(ROOT, 'specifications', 'example.json')),
                self.catalog, model_name='ExampleDesk', out_root=other)).run()
            self.assertEqual(jsonio.sha256_file(again.path),
                             jsonio.sha256_file(self.result.path))

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as other:
            plan = planner.build(spec.load(os.path.join(ROOT, 'specifications',
                                                        'example.json')),
                                 self.catalog, model_name='DryRun', out_root=other)
            result = builder.Builder(plan).run(apply=False)
            self.assertFalse(result.apply)
            self.assertFalse(os.path.exists(result.path))
            self.assertEqual(result.summary['operations'], len(plan.ops))


class ValidateExistingTest(unittest.TestCase):
    def test_a_template_passes_the_structural_gates(self):
        catalog = catalog_module.Catalog(root=ROOT)
        doc = AlpDoc.open(catalog.template_path('smallfactory'))
        gate_list = validator.validate(doc, catalog)
        self.assertTrue(all(item['ok'] for item in gate_list),
                        [item for item in gate_list if not item['ok']])


if __name__ == '__main__':
    unittest.main()
