"""Step 1 gate: every template survives a parse + save with zero byte changes."""

import glob
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from app import jsonio
from app.alpdoc import AlpDoc, AlpError, reindent, roundtrip_check

ROOT = jsonio.repo_root(os.path.dirname(__file__))


def templates():
    found = sorted(glob.glob(os.path.join(ROOT, 'templates', '**', '*.alp'),
                            recursive=True))
    return [path for path in found if '.original.' not in os.path.basename(path)]


class RoundTripTest(unittest.TestCase):
    def test_templates_are_found(self):
        self.assertGreaterEqual(len(templates()), 6)

    def test_every_template_round_trips_byte_identical(self):
        for path in templates():
            with self.subTest(template=os.path.basename(path)):
                original = jsonio.read_bytes(path)
                doc = roundtrip_check(path)
                self.assertEqual(doc.to_bytes(), original)
                self.assertEqual(doc.source, original)
                self.assertFalse(doc.edited())
                self.assertEqual(doc.root.tag, 'AnyLogicWorkspace')
                self.assertGreater(len(doc.nodes), 50)

    def test_templates_keep_their_physical_format(self):
        """The writer must not add a BOM, convert tabs or change line endings."""
        for path in templates():
            with self.subTest(template=os.path.basename(path)):
                raw = jsonio.read_bytes(path)
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
                self.assertIn(b'\r\n', raw)
                doc = AlpDoc(raw, path=path)
                self.assertEqual(doc.eol, b'\r\n')
                self.assertEqual(doc.indent_unit, '\t')

    def test_index_agrees_with_elementtree(self):
        """Two independent parsers must see the same elements in the same order."""
        for path in templates():
            with self.subTest(template=os.path.basename(path)):
                doc = AlpDoc.open(path)
                expected = [node.tag for node in ET.parse(path).iter()]
                self.assertEqual([node.tag for node in doc.nodes], expected)

    def test_save_reproduces_the_source(self):
        path = os.path.join(ROOT, 'templates', 'smallfactory', 'smallfactory.alp')
        target = os.path.join(tempfile.gettempdir(), 'alpdoc_save_probe.alp')
        AlpDoc.open(path).save(target)
        self.assertEqual(jsonio.read_bytes(target), jsonio.read_bytes(path))
        os.unlink(target)


class ReadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = AlpDoc.open(os.path.join(ROOT, 'templates', 'smallfactory',
                                           'smallfactory.alp'))
        cls.cls = cls.doc.first('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                'ActiveObjectClass')

    def test_cdata_text_is_decoded(self):
        name = self.doc.block(self.cls, 'sourcebodies').child('Name')
        self.assertTrue(name.is_cdata())
        self.assertEqual(name.text(), 'sourcebodies')

    def test_plain_text_is_trimmed(self):
        block = self.doc.block(self.cls, 'sourcebodies')
        self.assertEqual(block.child_text('X'), '30')
        self.assertEqual(block.child('ActiveObjectClass').child_text('ClassName'), 'Source')

    def test_indentation_is_read_from_the_file(self):
        container = self.cls.child('EmbeddedObjects')
        self.assertEqual(self.doc.indent_of(container), '\t' * 3)
        self.assertEqual(self.doc.indent_of(container.children[0]), '\t' * 4)


class EditTest(unittest.TestCase):
    def setUp(self):
        self.doc = AlpDoc.open(os.path.join(ROOT, 'templates', 'smallfactory',
                                            'smallfactory.alp'))
        self.cls = self.doc.first('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                                  'ActiveObjectClass')

    def test_replace_text_keeps_cdata_and_everything_else(self):
        block = self.doc.block(self.cls, 'queuebodies')
        before = self.doc.to_bytes()
        self.doc.replace_text(block.child('Name'), 'queueBodies')
        after = self.doc.to_bytes()
        self.assertEqual(len(before), len(after))
        self.assertEqual(self.doc.block(self.cls, 'queueBodies'), block)
        self.assertEqual(block.child_text('Name'), 'queueBodies')
        self.assertTrue(block.child('Name').is_cdata())
        self.assertIn(b'<Name><![CDATA[queueBodies]]></Name>', after)
        AlpDoc(after)  # still well formed

    def test_replace_inline_element_text(self):
        block = self.doc.block(self.cls, 'sourcebodies')
        self.doc.replace_text(block.child('X'), '420')
        self.doc.replace_text(block.child('Y'), '-15')
        self.assertEqual(block.child_text('X'), '420')
        self.assertEqual(block.child_text('Y'), '-15')
        self.assertIn(b'<X>420</X><Y>-15</Y>', AlpDoc(self.doc.to_bytes()).to_bytes())

    def test_text_edits_shift_later_offsets_correctly(self):
        """Editing earlier bytes must not corrupt later reads - the offset fix-up."""
        first = self.doc.block(self.cls, 'sourcebodies')
        last = self.doc.block(self.cls, 'sink')
        self.doc.replace_text(first.child('Name'), 'aMuchLongerBlockName')
        self.assertEqual(last.child_text('Name'), 'sink')
        self.assertEqual(last.child('ActiveObjectClass').child_text('ClassName'), 'Sink')
        self.assertEqual(self.doc.block(self.cls, 'aMuchLongerBlockName'), first)

    def test_remove_element_drops_the_whole_line(self):
        block = self.doc.block(self.cls, 'conveyorbodies')
        before = self.doc.to_bytes()
        block_lines = self.doc.slice(block).count(b'\r\n') + 1
        self.doc.remove_element(block)
        after = self.doc.to_bytes()
        self.assertNotIn(b'<Name><![CDATA[conveyorbodies]]></Name>', after)
        self.assertEqual(after.count(b'\r\n'), before.count(b'\r\n') - block_lines)
        self.assertIsNone(self.doc.block(self.doc.first(
            '/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass'),
            'conveyorbodies'))
        AlpDoc(after)

    def test_append_child_matches_neighbour_indentation(self):
        container = self.cls.child('EmbeddedObjects')
        donor = self.doc.block(self.cls, 'sink')
        payload = b'<EmbeddedObject>' + donor.inner().encode() + b'</EmbeddedObject>'
        count = len(container.children)
        self.doc.append_child(container, payload)
        after = self.doc.to_bytes()
        self.assertIn(b'\r\n' + b'\t' * 4 + b'<EmbeddedObject>', after)
        fresh = AlpDoc(after)
        blocks = fresh.first('/AnyLogicWorkspace/Model/ActiveObjectClasses/'
                             'ActiveObjectClass/EmbeddedObjects')
        self.assertEqual(len(blocks.children), count + 1)

    def test_self_closing_element_refuses_text(self):
        node = next(node for node in self.doc.nodes if node.self_closing)
        with self.assertRaises(AlpError):
            self.doc.replace_text(node, 'x')

    def test_missing_attribute_is_not_invented(self):
        block = self.doc.block(self.cls, 'sink')
        with self.assertRaises(AlpError):
            self.doc.set_attribute(block, 'NoSuchAttribute', '1')

    def test_existing_attribute_can_be_set(self):
        experiment = self.doc.first('/AnyLogicWorkspace/Model/Experiments/'
                                    'SimulationExperiment')
        self.doc.set_attribute(experiment, 'ActiveObjectClassId', '123')
        self.assertIn(b'ActiveObjectClassId="123"', self.doc.to_bytes())
        self.assertEqual(experiment.get('ActiveObjectClassId'), '123')

    def test_reindent_moves_internal_lines_only(self):
        payload = b'<A>\r\n\t\t<B>\r\n\t\t\t<C/>\r\n\t\t</B>\r\n</A>'
        moved = reindent(payload, '\t\t', '\t\t\t')
        self.assertTrue(moved.startswith(b'<A>'))
        self.assertIn(b'\r\n\t\t\t<B>', moved)
        self.assertIn(b'\r\n\t\t\t\t<C/>', moved)
        self.assertEqual(reindent(payload, '', 'x'), payload)
        converted = reindent(payload, '\t\t', '        ', from_unit='\t', to_unit='  ')
        self.assertIn(b'\r\n        <B>', converted)
        self.assertIn(b'\r\n          <C/>', converted)


class RejectionTest(unittest.TestCase):
    def test_non_workspace_is_rejected(self):
        with self.assertRaises(AlpError):
            AlpDoc(b'<?xml version="1.0"?><Other/>')

    def test_malformed_xml_is_rejected(self):
        with self.assertRaises(AlpError):
            AlpDoc(b'<?xml version="1.0"?><AnyLogicWorkspace><Model></AnyLogicWorkspace>')

    def test_text_input_is_rejected(self):
        with self.assertRaises(TypeError):
            AlpDoc('<?xml version="1.0"?><AnyLogicWorkspace/>')


if __name__ == '__main__':
    unittest.main()

