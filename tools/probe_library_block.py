"""Dump one library element declaration from the Process Modeling Library XML.

``library.xml`` inside ``com.anylogic.process_modeling_library*.jar`` declares
every palette element as an ``<ActiveObjectClass>`` with its full variable /
parameter list and defaults. This is the authoritative description of what a
``Downtime`` block accepts, so it is the donor used when no project ``.alp`` on
this machine instantiates the element.

Usage:
    python tools/probe_library_block.py Downtime [Event] [...]
Writes ``probe/lib_blocks.txt``.
"""

from __future__ import annotations

import glob
import io
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, "probe")
PLUGIN_GLOB = os.path.join(
    r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins",
    "com.anylogic.process_modeling_library_*",
    "lib",
    "*.jar",
)


def find_library_xml():
    """Return ``(jar_path, entry_name)`` for the Process Modeling Library xml."""
    for jar in glob.glob(PLUGIN_GLOB):
        try:
            archive = zipfile.ZipFile(jar)
        except Exception:  # noqa: BLE001 - skip unreadable jars
            continue
        with archive:
            for entry in archive.namelist():
                if entry.lower().endswith("library.xml"):
                    return jar, entry
    return None, None


def class_block(text, class_name):
    """Return the ``<ActiveObjectClass>`` block whose ``<Name>`` is class_name."""
    needle = "<Name><![CDATA[%s]]></Name>" % class_name
    position = text.find(needle)
    if position == -1:
        return None
    start = text.rfind("<ActiveObjectClass>", 0, position)
    if start == -1:
        return None
    end = text.find("</ActiveObjectClass>", position)
    if end == -1:
        return None
    return text[start : end + len("</ActiveObjectClass>")]


def main(argv):
    names = argv[1:]
    if not names:
        print(__doc__)
        return 2
    jar, entry = find_library_xml()
    if not jar:
        print("library.xml not found")
        return 1
    with zipfile.ZipFile(jar) as archive:
        text = archive.read(entry).decode("utf-8", "replace")
    chunks = ["jar: %s" % jar, "entry: %s (%d chars)" % (entry, len(text))]
    for name in names:
        block = class_block(text, name)
        if block is None:
            chunks.append("### %s: NOT FOUND" % name)
            continue
        chunks.append("### %s: %d chars" % (name, len(block)))
        chunks.append(block)
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    target = os.path.join(PROBE, "lib_blocks.txt")
    io.open(target, "w", encoding="utf-8", newline="\n").write("\n".join(chunks))
    print("wrote %s" % target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
