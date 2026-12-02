"""File IO shared by the whole pipeline: BOM-safe JSON, CRLF documents, sha256, repo root.

Every document this repository writes is UTF-8 **without** a BOM and uses CRLF, because
PowerShell's `StringBuilder.AppendLine()` and `File.WriteAllText()` do. Matching that here
means a Python run and a PowerShell run of the same plan produce byte-identical `.md`
files, which is what the parity test checks.

The `catalog/*.json` files are the opposite case: PowerShell 5.1 writes them *with* a BOM,
so every read goes through `utf-8-sig` instead of failing on the leading FEFF byte.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime

ENCODING = 'utf-8'
READ_ENCODING = 'utf-8-sig'
EOL = '\r\n'

# A folder is the repository root when it holds all of these.
_ROOT_MARKERS = ('.clinerules', 'catalog', 'scripts', 'templates')


class JsonIOError(RuntimeError):
    """A JSON document that cannot be read, with the path and the reason."""


def read_bytes(path: str) -> bytes:
    """Raw bytes of a file (no newline translation, no BOM stripping)."""
    with open(path, 'rb') as handle:
        return handle.read()


def read_text(path: str) -> str:
    """Text of a file, tolerating a UTF-8 BOM."""
    return read_bytes(path).decode(READ_ENCODING)


def read_json(path: str):
    """Parse a JSON file, tolerating the BOM that PowerShell writes."""
    try:
        raw = read_bytes(path)
    except OSError as exc:
        raise JsonIOError(f'{path}: cannot be read ({exc.strerror})') from exc
    try:
        return json.loads(raw.decode(READ_ENCODING))
    except ValueError as exc:
        raise JsonIOError(f'{path}: not valid JSON ({exc})') from exc


def ensure_dir(path: str) -> str:
    """Create a directory (and parents) if it is missing; return it."""
    if path:
        os.makedirs(path, exist_ok=True)
    return path


def write_text(path: str, text: str, eol: str = EOL) -> str:
    """Write a document atomically as UTF-8 without BOM, with the given line ending.

    `text` may use `\\n`; it is normalized to `eol` first. The file appears in one piece
    (temp file + replace), so an interrupted run cannot leave half a document behind.
    """
    normalized = text.replace('\r\n', '\n').replace('\n', eol)
    return write_bytes(path, normalized.encode(ENCODING))


def write_bytes(path: str, payload: bytes) -> str:
    """Write raw bytes atomically; create the parent directory when needed."""
    directory = os.path.dirname(os.path.abspath(path))
    ensure_dir(directory)
    handle, temp = tempfile.mkstemp(prefix='.tmp-', dir=directory)
    os.close(handle)
    try:
        with open(temp, 'wb') as out:
            out.write(payload)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise
    return path


def write_json(path: str, data, indent: int = 4, bom: bool = True) -> str:
    """Write JSON the way PowerShell writes it (4-space indent, BOM, CRLF)."""
    text = json.dumps(data, indent=indent, ensure_ascii=False)
    text = text.replace('\n', EOL) + EOL
    payload = text.encode(ENCODING)
    return write_bytes(path, (b'\xef\xbb\xbf' + payload) if bom else payload)


def sha256_bytes(payload: bytes, upper: bool = True) -> str:
    """sha256 of a byte string; upper case like `Get-FileHash`."""
    digest = hashlib.sha256(payload).hexdigest()
    return digest.upper() if upper else digest


def sha256_file(path: str, upper: bool = True) -> str:
    """sha256 of a file's bytes; upper case like `Get-FileHash`."""
    return sha256_bytes(read_bytes(path), upper=upper)


def timestamp(fmt: str = '%Y-%m-%d %H:%M') -> str:
    """Local time in the format PowerShell's `Get-Date.ToString()` produced."""
    return datetime.now().strftime(fmt)


def md_cell(text) -> str:
    """Make a value safe inside a Markdown table cell."""
    if text is None:
        return ''
    return str(text).replace('\r', ' ').replace('\n', ' ').replace('|', '/')


def repo_root(start: str | None = None) -> str:
    """Locate the repository root: the nearest directory holding `.clinerules`, etc."""
    chain: list[str] = []
    if start:
        chain.append(os.path.abspath(start))
    chain.append(os.path.abspath(os.getcwd()))
    here = os.path.abspath(os.path.dirname(__file__))
    chain.extend([here, os.path.dirname(here)])

    for origin in chain:
        current = origin if os.path.isdir(origin) else os.path.dirname(origin)
        while True:
            if all(os.path.exists(os.path.join(current, marker)) for marker in _ROOT_MARKERS):
                return current
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
    raise JsonIOError(
        'repository root not found: no parent directory contains '
        + ', '.join(_ROOT_MARKERS)
    )


def rel(path: str, root: str) -> str:
    """Repository-relative path with forward slashes, for documents."""
    try:
        value = os.path.relpath(os.path.abspath(path), os.path.abspath(root))
    except ValueError:
        value = os.path.abspath(path)
    return value.replace(os.sep, '/')
