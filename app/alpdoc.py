"""Byte-preserving reader/writer for AnyLogic `.alp` workspaces.

Why not `xml.dom.minidom` or `ElementTree`: re-serializing a DOM rewrites the whole file.
Measured on the six templates here, that changes 9-11 lines out of 1531-5470 (prolog
encoding dropped, the newline before `<!--` lost, empty `<![CDATA[]]>` collapsed to
`<Tag/>`). AnyLogic is tolerant, but a generated model would then differ from its donor
in places nobody asked about, and code review becomes impossible.

So every element is indexed with `expat` as a **byte range in the original file**:

    raw[start:open_end]       the start tag, attributes verbatim
    raw[open_end:close_start] the element's text, CDATA markers verbatim
    raw[close_start:end]      the end tag

A read never moves a byte. A write replaces exactly one span - the text of one element,
one attribute value, one inserted block - and every offset after it is shifted, so the
next read sees the new state. Round-tripping a template is byte-identical *by
construction*, and a diff after generation shows only the elements that were touched.

The only place XML is produced is a cloned element: it is cut out of a real donor `.alp`,
edited in place through this same class, and pasted in. No tag, attribute or id is
invented.
"""

from __future__ import annotations

import os
import re
from xml.parsers import expat

from .jsonio import read_bytes, write_bytes

ENCODING = 'utf-8'


class AlpError(RuntimeError):
    """The file is not an AnyLogic workspace, or an edit would not be well formed."""


def _tag_end(raw: bytes, index: int) -> int:
    """Offset of the `>` that closes the tag starting at `index`, quotes respected."""
    quote = 0
    for position in range(index + 1, len(raw)):
        char = raw[position]
        if quote:
            if char == quote:
                quote = 0
        elif char in (0x22, 0x27):
            quote = char
        elif char == 0x3E:
            return position
    raise AlpError(f'unterminated tag at byte {index}')


def _decode_text(span: bytes) -> str:
    """Decoded text of an element, with CDATA markers removed and entities resolved."""
    stripped = span.strip()
    if b'<![CDATA[' in span:
        if stripped.startswith(b'<![CDATA[') and stripped.endswith(b']]>'):
            return stripped[9:-3].decode(ENCODING)
        inner = span.replace(b'<![CDATA[', b'').replace(b']]>', b'')
        return inner.decode(ENCODING, 'replace')
    value = span.decode(ENCODING, 'replace')
    for entity, char in (('&lt;', '<'), ('&gt;', '>'), ('&quot;', '"'), ('&apos;', "'")):
        value = value.replace(entity, char)
    return value.replace('&amp;', '&')


def _encode_text(value: str) -> bytes:
    return (value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .encode(ENCODING))


class Node:
    """One element, addressed by its byte range inside `AlpDoc.raw`."""

    __slots__ = ('tag', 'attrs', 'start', 'open_end', 'close_start', 'end',
                 'parent', 'children', 'self_closing', 'doc')

    def __init__(self, doc, tag, attrs, start, open_end, parent, self_closing):
        self.doc = doc
        self.tag = tag
        self.attrs = attrs
        self.start = start
        self.open_end = open_end
        self.close_start = open_end if self_closing else None
        self.end = open_end if self_closing else None
        self.parent = parent
        self.children = []
        self.self_closing = self_closing

    # ---------------------------------------------------------------- reading
    def text(self):
        """Element text with CDATA markers and entities resolved; `None` when empty."""
        if self.self_closing:
            return None
        return _decode_text(self.doc.raw[self.open_end:self.close_start])

    def inner(self) -> str:
        """Raw markup between the tags, verbatim."""
        if self.self_closing:
            return ''
        return self.doc.raw[self.open_end:self.close_start].decode(ENCODING, 'replace')

    def is_cdata(self) -> bool:
        if self.self_closing:
            return False
        return b'<![CDATA[' in self.doc.raw[self.open_end:self.close_start]

    def get(self, name: str, default=None):
        return self.attrs.get(name, default)

    def child(self, tag: str):
        for node in self.children:
            if node.tag == tag:
                return node
        return None

    def children_tagged(self, tag: str):
        return [node for node in self.children if node.tag == tag]

    def descendants(self, tag=None):
        found = []
        stack = list(reversed(self.children))
        while stack:
            node = stack.pop()
            if tag is None or node.tag == tag:
                found.append(node)
            stack.extend(reversed(node.children))
        return found

    def child_text(self, tag: str):
        node = self.child(tag)
        return None if node is None else node.text()

    def path(self) -> str:
        parts = []
        node = self
        while node is not None:
            parts.append(node.tag)
            node = node.parent
        return '/' + '/'.join(reversed(parts))

    def index_in_parent(self) -> int:
        return -1 if self.parent is None else self.parent.children.index(self)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        name = self.attrs.get('Name') or self.child_text('Name')
        return f'<Node {self.tag} {name!r} @{self.start}>'

class AlpDoc:
    """An `.alp` file held as bytes plus an index of every element's byte range."""

    def __init__(self, raw, path=None, fragment=False):
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError('AlpDoc expects bytes; decoding happens inside this class')
        self.raw = bytes(raw)
        self.path = path
        self.fragment = bool(fragment)
        self.source = bytes(raw)
        self.nodes = []
        self.root = None
        self.eol = b'\r\n' if b'\r\n' in self.raw else b'\n'
        self._parse()
        self._indent_unit = self._detect_indent_unit()

    @classmethod
    def fragment(cls, payload, label='(fragment)'):
        """Index a single element cut out of a real `.alp` (a block or a connector)."""
        return cls(payload, path=label, fragment=True)

    # ---------------------------------------------------------------- parsing
    def _parse(self):
        parser = expat.ParserCreate()
        stack = []

        def start(tag, attrs):
            position = parser.CurrentByteIndex
            open_end = _tag_end(self.raw, position) + 1
            self_closing = self.raw[position:open_end - 1].rstrip().endswith(b'/')
            parent = stack[-1] if stack else None
            node = Node(self, tag, dict(attrs), position, open_end, parent, self_closing)
            if parent is None:
                if self.root is not None:
                    raise AlpError('more than one root element')
                self.root = node
            else:
                parent.children.append(node)
            self.nodes.append(node)
            stack.append(node)

        def end(tag):
            node = stack.pop()
            if node.self_closing:
                return
            node.close_start = parser.CurrentByteIndex
            node.end = _tag_end(self.raw, node.close_start) + 1

        parser.StartElementHandler = start
        parser.EndElementHandler = end
        try:
            parser.Parse(self.raw, True)
        except expat.ExpatError as exc:
            where = f'{self.path}: ' if self.path else ''
            raise AlpError(f'{where}not well-formed XML at line {exc.lineno}, column '
                           f'{exc.offset} ({expat.ErrorString(exc.code)})') from exc
        if self.root is None:
            raise AlpError('empty document')
        if not self.fragment and self.root.tag != 'AnyLogicWorkspace':
            raise AlpError(f'not an AnyLogic workspace file (root element is '
                           f'<{self.root.tag}>)')
        self._validate_index()

    def _validate_index(self):
        """Prove the byte index agrees with the markup before trusting it for edits."""
        raw = self.raw
        for node in self.nodes:
            if raw[node.start:node.start + 1] != b'<':
                raise AlpError(f'index drift: <{node.tag}> does not start at byte '
                               f'{node.start}')
            if not raw[node.start + 1:node.start + 1 + len(node.tag)].startswith(
                    node.tag.encode(ENCODING)):
                raise AlpError(f'index drift: tag name mismatch at byte {node.start}')
            if raw[node.open_end - 1:node.open_end] != b'>':
                raise AlpError(f'index drift: start tag of <{node.tag}> ends badly')
            if node.end is None or node.end < node.start:
                raise AlpError(f'index drift: <{node.tag}> has no closing offset')
            for child in node.children:
                if not (node.start < child.start and child.end <= node.end):
                    raise AlpError(f'index drift: <{child.tag}> escapes <{node.tag}>')
            for left, right in zip(node.children, node.children[1:]):
                if left.end > right.start:
                    raise AlpError(f'index drift: <{left.tag}> overlaps <{right.tag}>')

    def _detect_indent_unit(self):
        parent = self.root
        while parent is not None and parent.children:
            child = parent.children[0]
            outer = self.indent_of(parent)
            inner = self.indent_of(child)
            if inner.startswith(outer) and len(inner) > len(outer):
                return inner[len(outer):] or '\t'
            if inner:
                return inner
            parent = child
        return '\t'

    @classmethod
    def open(cls, path):
        return cls(read_bytes(path), path=path)

    @property
    def indent_unit(self):
        return self._indent_unit

    # ---------------------------------------------------------------- selecting
    def select(self, path):
        """Tag-only path from the root, e.g. `/AnyLogicWorkspace/Model/Experiments/*`."""
        parts = [piece for piece in path.split('/') if piece]
        if parts and parts[0] == self.root.tag:
            parts = parts[1:]
        current = [self.root]
        for part in parts:
            if part == '*':
                current = [child for node in current for child in node.children]
            else:
                current = [child for node in current for child in node.children
                           if child.tag == part]
        return current

    def find_all(self, tag):
        """Every element with this tag, in document order."""
        return [node for node in self.nodes if node.tag == tag]

    def first(self, path):
        found = self.select(path)
        return found[0] if found else None

    def require(self, path):
        node = self.first(path)
        if node is None:
            raise AlpError(f'{self.path or "document"}: required element {path} missing')
        return node

    def named(self, container, name):
        """Direct child of `container` whose own `<Name>` element equals `name`."""
        for node in container.children:
            if node.child_text('Name') == name:
                return node
        return None

    def blocks(self, class_node):
        """Every `<EmbeddedObject>` of an `<ActiveObjectClass>`, in document order."""
        container = class_node.child('EmbeddedObjects')
        return [] if container is None else container.children_tagged('EmbeddedObject')

    def block(self, class_node, name):
        """One `<EmbeddedObject>` of a class by its `<Name>`, or `None`."""
        for node in self.blocks(class_node):
            if node.child_text('Name') == name:
                return node
        return None

    def connectors(self, class_node):
        """Every `<Connector>` of an `<ActiveObjectClass>`."""
        container = class_node.child('Connectors')
        return [] if container is None else container.children_tagged('Connector')

    # ---------------------------------------------------------------- text layout
    def indent_of(self, node):
        """The whitespace that precedes `node` on its line ('' when it starts inline)."""
        line_start = self.raw.rfind(self.eol, 0, node.start)
        prefix = self.raw[line_start + len(self.eol) if line_start >= 0 else 0:node.start]
        try:
            text = prefix.decode(ENCODING)
        except UnicodeDecodeError:
            return ''
        return text if text.strip() == '' else ''

    def line_start(self, node):
        """Offset just after the previous newline, or `None` when `node` starts inline."""
        start = self.raw.rfind(self.eol, 0, node.start)
        origin = 0 if start < 0 else start + len(self.eol)
        return origin if self.raw[origin:node.start].strip() == b'' else None

    def slice(self, node):
        """Verbatim bytes of the whole element."""
        return self.raw[node.start:node.end]

    def line_of(self, offset):
        """Zero-based line number of a byte offset."""
        return self.raw.count(b'\n', 0, min(offset, len(self.raw)))

    # ---------------------------------------------------------------- editing
    def _splice(self, start, end, payload):
        """Replace one byte range and shift every index that sits after it."""
        if not (0 <= start <= end <= len(self.raw)):
            raise AlpError(f'splice out of range: {start}:{end} of {len(self.raw)} bytes')
        delta = len(payload) - (end - start)
        self.raw = self.raw[:start] + payload + self.raw[end:]
        if delta == 0:
            return
        for node in self.nodes:
            if node.start >= end:
                node.start += delta
                node.open_end += delta
                if node.close_start is not None:
                    node.close_start += delta
                if node.end is not None:
                    node.end += delta
            elif node.end is not None and node.end <= start:
                continue
            elif node.end is not None:
                node.end += delta
                if node.close_start is not None and node.close_start >= end:
                    node.close_start += delta

    def replace_text(self, node, value, cdata=None):
        """Rewrite the text of an element that exists, keeping its encoding style."""
        if node.self_closing:
            raise AlpError(f'<{node.tag}> is self-closing; refusing to give it text')
        if cdata is None:
            cdata = node.is_cdata()
        payload = (b'<![CDATA[' + value.encode(ENCODING) + b']]>' if cdata
                   else _encode_text(value))
        self._splice(node.open_end, node.close_start, payload)

    def replace_span(self, start, end, payload):
        """Rewrite any byte range (used for reference blocks and inline values)."""
        self._splice(start, end, payload)

    def set_attribute(self, node, name, value):
        """Change the value of an attribute the element already carries."""
        open_tag = self.raw[node.start:node.open_end]
        pattern = re.compile(rb'(?<![\w:.-])' + re.escape(name.encode(ENCODING))
                             + rb'\s*=\s*(["\'])(.*?)\1', re.S)
        match = pattern.search(open_tag)
        if match is None:
            raise AlpError(f'<{node.tag}> has no attribute {name}; refusing to invent one')
        quoted = value.encode(ENCODING).replace(b'"', b'&quot;')
        self._splice(node.start + match.start(2), node.start + match.end(2), quoted)
        node.attrs[name] = value

    def ensure_attribute(self, node, name, value):
        """Set an attribute if present; add it only where AnyLogic itself omits it."""
        open_tag = self.raw[node.start:node.open_end]
        if re.search(rb'(?<![\w:.-])' + re.escape(name.encode(ENCODING)) + rb'\s*=',
                     open_tag):
            self.set_attribute(node, name, value)
            return
        cut = node.open_end - 1
        while cut > node.start and self.raw[cut - 1:cut] in (b'/', b' ', b'\t'):
            cut -= 1
        payload = b' ' + name.encode(ENCODING) + b'="' + value.encode(ENCODING) + b'"'
        self._splice(cut, cut, payload)
        node.attrs[name] = value

    def _check_current(self, node):
        """Refuse to use a Node that a structural edit has invalidated."""
        if node.doc is not self or node not in self.nodes:
            raise AlpError(f'<{node.tag}> is a stale index entry: the document was '
                           f're-indexed by an insert or a removal, so look the element up '
                           f'again before editing it')

    def insert_at(self, offset, payload):
        """Insert bytes at an offset. Re-indexes, so re-fetch any Node you hold."""
        self._splice(offset, offset, payload)
        self._reindex()

    def remove_element(self, node):
        """Delete an element, and its own line when it sits alone on one.

        Re-indexes the document: any Node reference held elsewhere becomes stale.
        """
        self._check_current(node)
        origin = self.line_start(node)
        if origin is not None and self.raw[node.end:node.end + len(self.eol)] == self.eol:
            self._splice(origin, node.end + len(self.eol), b'')
        else:
            self._splice(node.start, node.end, b'')
        self._reindex()

    def insert_after(self, node, payload):
        """Insert a sibling after `node`, on its own line, matching its indentation."""
        self._check_current(node)
        chunk = self.eol + self.indent_of(node).encode(ENCODING) + payload
        self._splice(node.end, node.end, chunk)
        self._reindex()

    def append_child(self, container, payload):
        """Insert a child element as the last line inside `container`."""
        self._check_current(container)
        if container.self_closing:
            raise AlpError(f'<{container.tag}> is empty and self-closing; refusing to '
                           f'expand it into a container')
        if container.children:
            last = container.children[-1]
            chunk = self.eol + self.indent_of(last).encode(ENCODING) + payload
            self._splice(last.end, last.end, chunk)
        else:
            indent = self.indent_of(container) + self.indent_unit
            self._splice(container.open_end, container.open_end,
                         self.eol + indent.encode(ENCODING) + payload)
        self._reindex()

    def _reindex(self):
        """Rebuild the element index from the current bytes after a structural edit."""
        self.nodes = []
        self.root = None
        self._parse()

    # ---------------------------------------------------------------- writing
    def to_bytes(self):
        """Current state of the document."""
        return self.raw

    def edited(self):
        return self.raw != self.source

    def save(self, path=None, backup=False):
        """Write the bytes back out; `backup` keeps the file as it was when opened."""
        target = path or self.path
        if not target:
            raise AlpError('no path to save to')
        if backup and os.path.exists(target):
            write_bytes(target + '.bak', self.source)
        write_bytes(target, self.raw)
        self.path = target
        self.source = self.raw
        return target


def reindent(payload, from_indent, to_indent, from_unit='\t', to_unit='\t'):
    """Move a cloned element from its donor indentation onto the target indentation.

    Only the leading whitespace of lines 2..n is touched; `from_indent` is the absolute
    indentation the element had in the donor file, and any deeper indentation inside it
    is preserved (converted when the two files use different indent units).
    """
    if not from_indent:
        return payload
    source = from_indent.encode(ENCODING)
    destination = to_indent.encode(ENCODING)
    convert = bool(from_unit and to_unit and from_unit != to_unit)
    lines = payload.split(b'\n')
    out = [lines[0]]
    for line in lines[1:]:
        carriage = b'\r' if line.endswith(b'\r') else b''
        body = line[:-1] if carriage else line
        width = len(body) - len(body.lstrip(b' \t'))
        indent = body[:width].decode(ENCODING)
        if not indent.startswith(from_indent):
            out.append(line)
            continue
        extra = indent[len(from_indent):]
        if convert and extra:
            extra = to_unit * len(extra)
        out.append(destination + extra.encode(ENCODING) + body[width:] + carriage)
    return b'\n'.join(out)


def roundtrip_check(path):
    """Open a file and prove that saving it again reproduces it byte for byte."""
    original = read_bytes(path)
    doc = AlpDoc(original, path=path)
    if doc.to_bytes() != original:
        raise AlpError(f'{path}: round-trip is not byte identical')
    return doc



