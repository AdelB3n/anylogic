"""Print chosen line windows of an example ``.alp`` and census its ``Class=`` values.

Two questions this answers about the examples plugin:

1. How is a ``Downtime`` block instance serialized? Looking for the literal
   ``<Downtime`` finds nothing, so the tag must be generic (``EmbeddedObject``)
   with the class in an attribute.
2. What does a resource pool's ``downtimeList`` parameter value look like when it
   points at two Downtime blocks?

Usage:
    python tools/probe_region.py "models\\Solar Panel Production Line\\Solar Panel Production Line.alp" 9502,7456,3196
    python tools/probe_region.py --class-census "models\\Solar Panel Production Line\\Solar Panel Production Line.alp"
"""

from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PROBE = os.path.join(PROJECT, "probe")

EXAMPLE_ROOT = (r"C:\ProgramData\AnyLogic 8.9 Personal Learning Edition\eclipse\plugins"
                r"\com.anylogic.examples_8.9.10.202609231424")
RADIUS = 22


def load(relative):
    path = relative if os.path.isabs(relative) else os.path.join(EXAMPLE_ROOT, relative)
    with io.open(path, "rb") as handle:
        return path, handle.read().decode("utf-8", "replace").splitlines()


def embed_blocks(path, klass, limit=2):
    """Full ``<EmbeddedObject>`` markup of every block of ``klass``, verbatim."""
    rows = []
    with io.open(path, "rb") as handle:
        text = handle.read().decode("utf-8", "replace")
    for match in re.finditer(r"<EmbeddedObject>.*?</EmbeddedObject>", text, re.S):
        raw = match.group(0)
        found = re.search(r"<ClassName><!\[CDATA\[(.*?)\]\]></ClassName>", raw)
        if found is None or found.group(1) != klass:
            continue
        rows.append("--- %s block, %d chars ---" % (klass, len(raw)))
        rows.extend(row.rstrip() for row in raw.splitlines())
        limit -= 1
        if limit <= 0:
            break
    if not rows:
        rows.append("no %s block found" % klass)
    return rows


def parameter_blocks(path, name):
    """Every ``<Parameter>`` block of a model that mentions ``name``, verbatim."""
    rows = []
    with io.open(path, "rb") as handle:
        text = handle.read().decode("utf-8", "replace")
    for match in re.finditer(r"<Parameter>.*?</Parameter>", text, re.S):
        raw = match.group(0)
        if "<Name><![CDATA[%s]]></Name>" % name in raw:
            rows.append(raw)
    if not rows:
        rows.append("no %s parameter found" % name)
    return ["\n".join(rows)]


def event_blocks(path, name):
    """Full ``<Event>`` markup of the named event, verbatim."""
    with io.open(path, "rb") as handle:
        text = handle.read().decode("utf-8", "replace")
    rows = []
    for match in re.finditer(r"<Event>.*?</Event>", text, re.S):
        raw = match.group(0)
        if name == "*" or "<Name><![CDATA[%s]]></Name>" % name in raw:
            rows.append("--- <Event> %s, %d chars ---" % (name, len(raw)))
            rows.extend(row.rstrip() for row in raw.splitlines())
            if name == "*":
                break
    if not rows:
        rows.append("no event %r found" % name)
    return rows


def valued_parameters(path, klass):
    """For every ``<EmbeddedObject>`` of ``klass``: name plus only the set parameters."""
    with io.open(path, "rb") as handle:
        text = handle.read().decode("utf-8", "replace")
    rows = []
    for match in re.finditer(r"<EmbeddedObject>.*?</EmbeddedObject>", text, re.S):
        raw = match.group(0)
        found = re.search(r"<ClassName><!\[CDATA\[(.*?)\]\]></ClassName>", raw)
        if found is None or found.group(1) != klass:
            continue
        name = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", raw)
        rows.append("--- %s / %s ---" % (klass, name.group(1) if name else "?"))
        for param in re.finditer(r"<Parameter>(.*?)</Parameter>", raw, re.S):
            body = param.group(1)
            pname = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", body)
            if "<Value" not in body:
                continue
            code = re.search(r"<Code><!\[CDATA\[(.*?)\]\]></Code>", body, re.S)
            unit = re.search(r"<Unit Class=\"[^\"]+\"><!\[CDATA\[(.*?)\]\]></Unit>", body)
            rows.append("  %-28s %s%s" % (pname.group(1) if pname else "?",
                                          (code.group(1) if code else "?").strip()[:80],
                                          " [%s]" % unit.group(1) if unit else ""))
    if not rows:
        rows.append("no %s block found" % klass)
    return rows


def main(argv):
    """``--out``/``--embed``/``--param`` take a value; everything else is a line number."""
    options = {}
    positional = []
    index = 1
    while index < len(argv):
        item = argv[index]
        if item in ("--out", "--embed", "--param", "--grep", "--outline", "--event",
                    "--values"):
            options[item] = argv[index + 1]
            index += 2
            continue
        if item == "--class-census":
            options[item] = True
            index += 1
            continue
        positional.append(item)
        index += 1

    census = options.get("--class-census", False)
    relative = positional[0]
    path, rows = load(relative)
    out = ["file: %s (%d lines)" % (path, len(rows)), ""]

    if "--embed" in options:
        out += embed_blocks(path, options["--embed"])

    if "--param" in options:
        out += parameter_blocks(path, options["--param"])

    if "--event" in options:
        out += event_blocks(path, options["--event"])

    if "--values" in options:
        out += valued_parameters(path, options["--values"])

    if census:
        classes = {}
        for row in rows:
            for match in re.finditer(r'Class="([^"]+)"', row):
                name = match.group(1)
                classes[name] = classes.get(name, 0) + 1
        out.append("=== Class= values mentioning Downtime / Event / Schedule ===")
        for name in sorted(classes):
            if any(token in name for token in ("Downtime", "Event", "Schedule")):
                out.append("  %-70s %d" % (name, classes[name]))
        out.append("")
        out.append("=== element tags that carry a Downtime-looking class ===")
        for index, row in enumerate(rows, 1):
            if re.search(r'Class="[^"]*Downtime', row):
                out.append("%6d | %s" % (index, row.rstrip()[:300]))

    if "--grep" in options:
        needle = options["--grep"]
        hits = [index for index, row in enumerate(rows, 1) if needle in row]
        out.append("=== %d hit(s) for %r ===" % (len(hits), needle))
        for line in hits[:6]:
            out.append("")
            out.append("=== around line %d ===" % line)
            for index in range(max(1, line - RADIUS), min(len(rows), line + RADIUS) + 1):
                out.append("%6d | %s" % (index, rows[index - 1].rstrip()[:300]))

    if "--outline" in options:
        label = options["--outline"]
        out.append("=== child tag outline of the element named %r ===" % label)
        start = None
        for index, row in enumerate(rows):
            if row.strip() == "<Name><![CDATA[%s]]></Name>" % label:
                start = index
                break
        if start is None:
            out.append("element not found")
        else:
            top = rows[start].count("\t")
            out.append("%6d | depth %d" % (start + 1, top))
            for index in range(start, len(rows)):
                row = rows[index]
                stripped = row.strip()
                if not stripped.startswith("<"):
                    continue
                depth = row.count("\t")
                if depth < top:
                    break
                if depth == top and stripped.startswith("</EmbeddedObject"):
                    break
                if depth <= top + 1 and stripped.startswith("<") and not stripped.startswith("</"):
                    out.append("%6d | %s%s" % (index + 1, "  " * depth, stripped[:120]))

    lines = []
    for spec in positional[1:]:
        lines.extend(int(item) for item in spec.split(",") if item.strip())

    for line in lines:
        out.append("")
        out.append("=== around line %d ===" % line)
        for index in range(max(1, line - RADIUS), min(len(rows), line + RADIUS) + 1):
            out.append("%6d | %s" % (index, rows[index - 1].rstrip()[:300]))

    text = "\n".join(out)
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    io.open(os.path.join(PROBE, options.get("--out", "region.txt")), "w",
            encoding="utf-8", newline="\n").write(text)
    print(text[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
