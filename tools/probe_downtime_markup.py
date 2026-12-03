"""Dump the ``Downtime`` markup of one example model, verbatim.

``downtimeList`` appears in 63 example models but the literal ``<Downtime `` does
not appear in any of them, so the block must serialize under a different tag.
This probe prints every line that mentions ``owntime`` and the full parameter
blocks that reference a downtime list, which is enough to reconstruct the real
tag names.

Usage:
    python tools/probe_downtime_markup.py "models\\Solar Panel Production Line\\Solar Panel Production Line.alp"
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

DEFAULT = r"models\Solar Panel Production Line\Solar Panel Production Line.alp"


def main(argv):
    relative = argv[1] if len(argv) > 1 else DEFAULT
    path = relative if os.path.isabs(relative) else os.path.join(EXAMPLE_ROOT, relative)
    with io.open(path, "rb") as handle:
        text = handle.read().decode("utf-8", "replace")

    lines = ["file: %s (%d chars)" % (path, len(text)), ""]
    lines.append("=== every line mentioning a downtime token ===")
    for index, row in enumerate(text.splitlines(), 1):
        if "owntime" in row:
            lines.append("%5d | %s" % (index, row.rstrip()[:400]))
    lines.append("")
    lines.append("=== tag census (first token of every element line) ===")
    tags = {}
    for match in re.finditer(r"<([A-Za-z_][\w.:-]*)", text):
        tags[match.group(1)] = tags.get(match.group(1), 0) + 1
    for tag in sorted(tags, key=lambda name: (-tags[name], name)):
        if "ime" in tag or "vent" in tag:
            lines.append("  %-40s %d" % (tag, tags[tag]))

    out = "\n".join(lines)
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    target = os.path.join(PROBE, "downtime_markup.txt")
    io.open(target, "w", encoding="utf-8", newline="\n").write(out)
    print(out[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
