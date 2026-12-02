"""The catalog and the specification loader: the two inputs the planner trusts."""

import os
import unittest

from app import jsonio, spec as spec_module
from app.catalog import Catalog, CatalogError, Prototype

ROOT = jsonio.repo_root(os.path.dirname(__file__))


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog(root=ROOT)

    def test_templates_are_listed(self):
        self.assertEqual(len(self.catalog.templates), 6)
        self.assertTrue(all(template.get('sha256') for template in self.catalog.templates))

    def test_library_classes_exclude_model_local_agents(self):
        classes = self.catalog.classes()
        self.assertIn('Source', classes)
        self.assertIn('ResourcePool', classes)
        self.assertNotIn('Consumer', classes)
        self.assertIn('Consumer', self.catalog.model_local_classes())
        self.assertNotIn('Service', classes)
        self.assertIn('Service', self.catalog.absent_classes())

    def test_cloneable_parameters_are_the_write_whitelist(self):
        self.assertIn('delayTime', self.catalog.cloneable_parameters('Delay'))
        self.assertIn('capacity', self.catalog.cloneable_parameters('ResourcePool'))
        self.assertTrue(self.catalog.parameters_allowed('Seize', 'resourceSets'))
        self.assertFalse(self.catalog.parameters_allowed('Sink', 'onEnter'))
        self.assertFalse(self.catalog.parameters_allowed('Delay', 'nonsense'))

    def test_ports_come_from_the_harvested_vocabulary(self):
        self.assertEqual(self.catalog.all_ports('Source'), ['out'])
        self.assertEqual(self.catalog.all_ports('Sink'), ['in'])
        self.assertEqual(self.catalog.all_ports('PedSelectOutput'), ['in', 'out1', 'out2'])
        self.assertEqual(self.catalog.port_roles('Delay'), (['in'], ['out']))
        with self.assertRaises(CatalogError):
            self.catalog.assert_port('Delay', 'out2', 'block')

    def test_declared_sides_are_file_sides_not_flow_roles(self):
        """The same port sits on both XML sides, so a side can never be read as a flow role.

        `Source.out` is emitted as `<source>` in JOB SHOP and as `<target>` in smallfactory, and
        PedSelectOutput mixes an input (`in`) with an output (`out1`) on one side.
        """
        self.assertEqual(self.catalog.port_usage('Source'), (['out'], ['out']))
        self.assertEqual(self.catalog.port_usage('PedSelectOutput'),
                         (['in', 'out1'], ['out2']))
        self.assertEqual(self.catalog.port_roles('PedSelectOutput'),
                         (['in'], ['out1', 'out2']))

    def test_prototype_is_the_first_instance_in_scan_order(self):
        prototype = self.catalog.prototype('Source')
        self.assertEqual(prototype, Prototype(file='JOB SHOP\\JOB SHOP.alp',
                                              block='sourcePalette', class_name='Source',
                                              donor_class='Main'))
        self.assertEqual(prototype.reference, 'JOB SHOP\\JOB SHOP.alp::sourcePalette')
        self.assertTrue(os.path.exists(self.catalog.template_path(prototype.file)))
        with self.assertRaises(CatalogError):
            self.catalog.prototype('Schedule')

    def test_vocabularies(self):
        self.assertEqual(self.catalog.time_units(), ['HOUR', 'MINUTE', 'SECOND'])
        self.assertEqual(self.catalog.model_time_units(), ['Minute', 'Second'])


class SpecTest(unittest.TestCase):
    def test_example_spec_is_ready_shaped(self):
        spec = spec_module.load(os.path.join(ROOT, 'specifications', 'example.json'))
        self.assertEqual([block.name for block in spec.blocks],
                         ['arrivals', 'queueDesk', 'service', 'done'])
        self.assertEqual(spec.settings.time_unit, 'HOUR')
        self.assertEqual(spec.settings.final_time_text, '24')
        self.assertEqual(spec.pools[0].capacity, '1')
        self.assertEqual(spec.model_name, 'Model_Ticket')
        self.assertEqual(spec.warnings, [])
        self.assertTrue(spec.sha256)

    def test_spec_graph_is_accepted_unchanged(self):
        spec = spec_module.load(os.path.join(ROOT, 'specifications', 'spec_graph.json'))
        self.assertEqual(len(spec.blocks), 26)
        service = spec.block('openOrder')
        self.assertEqual(service.type, 'Service')
        self.assertEqual(service.delay, 'triangular(0.5, 1, 1.5)')
        self.assertEqual(len(spec.pools), 12)
        self.assertEqual(spec.settings.final_time_text, '8760')
        self.assertEqual(spec.type_counts()['Service'], 17)

    def test_conditional_edges_keep_their_numbers(self):
        spec = spec_module.load(os.path.join(ROOT, 'specifications', 'spec_graph.json'))
        edge = spec.connections[0]
        self.assertEqual((edge.source, edge.target), ('orderRelease', 'openOrder'))
        labelled = [item for item in spec.connections if item.probability]
        self.assertEqual(labelled[0].probability, '0.18')
        self.assertEqual(labelled[0].condition, 'true')

    def test_numbers_are_rendered_like_powershell(self):
        self.assertEqual(spec_module.number_text(8760), '8760')
        self.assertEqual(spec_module.number_text(8760.0), '8760')
        self.assertEqual(spec_module.number_text(0.18), '0.18')
        self.assertEqual(spec_module.value_text('triangular(2, 3, 4)'), 'triangular(2, 3, 4)')
        with self.assertRaises(spec_module.SpecError):
            spec_module.number_text('not a number')

    def test_invalid_specifications_are_rejected_with_a_reason(self):
        cases = [
            ({}, 'must be a non-empty list'),
            ({'blocks': [{'type': 'Source', 'name': 'bad name'}]}, 'not a legal'),
            ({'blocks': [{'type': 'Source', 'name': 'a'},
                         {'type': 'Sink', 'name': 'a'}]}, 'appears twice'),
            ({'blocks': [{'name': 'a'}]}, 'no "type"'),
            ({'blocks': [{'type': 'Source', 'name': 'a'}],
              'pools': [{'name': 'a'}]}, 'clashes'),
            ({'blocks': [{'type': 'Source', 'name': 'a'}],
              'settings': {'modelTimeHours': 'soon'}}, 'not numeric'),
        ]
        for payload, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(spec_module.SpecError) as caught:
                    spec_module.normalize(payload)
                self.assertIn(expected, str(caught.exception))

    def test_unknown_connection_endpoint_becomes_a_warning(self):
        spec = spec_module.normalize({
            'blocks': [{'type': 'Source', 'name': 'a'}],
            'connections': [{'from': 'a', 'to': 'ghost'}]})
        self.assertTrue(any('ghost' in warning for warning in spec.warnings))


if __name__ == '__main__':
    unittest.main()
