"""Print the parameter table of one or more Process Modeling Library classes.

``library.xml`` declares each palette element as ``<ActiveObjectClass>`` whose
``<Variables>`` hold both ``Class="Variable"`` (the constants the palette shows)
and ``Class="Parameter"`` (the user-editable fields, with a ``<DefaultValue>``).
The parameter list plus defaults is exactly what an ``<EmbeddedObject>``
instance has to supply, so this is the oracle used when no ``.alp`` on this
machine instantiates the element.

Usage:
    python tools/probe_lib_params.py Downtime ResourcePool
Writes ``probe/lib_params.txt`` and prints the same text.
"""

from __future__ import annotations

import io
import os
import re
import sys

from probe_library_block import PROBE, class_block, find_library_xml

PARAMETER = re.compile(r"<Variable Class=\"Parameter\">(.*?)</Variable>", re.S)


def text_of(body, tag):
    """Inner text of ``<tag …>``, unwrapping CDATA and dropping one indent level."""
    pattern = r"<%s(?:\s[^>]*)?>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</%s>" % (tag, tag)
    match = re.search(pattern, body, re.S)
    if not match:
        return ""
    value = match.group(1).strip()
    return re.sub(r"\s*\n\s*", " ", value)


def compact_value(raw):
    """``<Code>…</Code><Unit…>HOUR</Unit>`` -> ``code [HOUR]``."""
    if raw == "<none>":
        return raw
    code = re.search(r"<Code>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</Code>", raw, re.S)
    unit = re.search(r"<Unit[^>]*>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</Unit>", raw, re.S)
    value = code.group(1).strip() if code else raw
    if unit and unit.group(1).strip():
        value += " [%s]" % unit.group(1).strip()
    return value


def parameter_rows(block):
    rows = []
    for match in PARAMETER.finditer(block):
        body = match.group(1)
        rows.append((
            text_of(body, "Name"),
            text_of(body, "Description").splitlines()[0] if "<Description>" in body else "",
            text_of(body, "Type"),
            compact_value(text_of(body, "DefaultValue") or "<none>"),
            text_of(body, "UnitType") or "-",
        ))
    return rows


def main(argv):
    names = argv[1:]
    if not names:
        print(__doc__)
        return 2
    jar, entry = find_library_xml()
    if not jar:
        print("library.xml not found")
        return 1
    import zipfile

    with zipfile.ZipFile(jar) as archive:
        text = archive.read(entry).decode("utf-8", "replace")

    lines = ["jar: %s" % jar]
    for name in names:
        block = class_block(text, name)
        if block is None:
            lines.append("### %s: NOT FOUND" % name)
            continue
        rows = parameter_rows(block)
        lines.append("### %s: %d parameter(s)" % (name, len(rows)))
        for pname, description, ptype, default, unit in rows:
            lines.append("  %-28s %-46s = %-24s %s" % (pname, ptype, default, description))
    out = "\n".join(lines)
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    target = os.path.join(PROBE, "lib_params.txt")
    io.open(target, "w", encoding="utf-8", newline="\n").write(out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
