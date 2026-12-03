"""Scan every ``.alp`` under the given roots for structural needles.

Answers questions such as "does any real model on this machine serialize an
``Event`` element or a ``Downtime`` block?". Writes ``probe/alp_tagscan.txt``.

Usage:
    python tools/probe_alp_tagscan.py ROOT [ROOT ...]
"""

from __future__ import annotations

import io
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT_DIR, "probe", "alp_tagscan.txt")

NEEDLES = [
    "<Events>",
    "<Event>",
    "<Event ",
    "CDATA[Downtime]",
    "<Downtimes>",
    "<DoBlock",
    "<ScheduleV2>",
    "<Mode>TIMEOUT",
    "<Mode>CYCLIC",
    "CYCLIC",
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", "database", "cache"}


def walk(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name.lower().endswith(".alp"):
                yield os.path.join(base, name)


def main(argv):
    roots = argv[1:]
    if not roots:
        print(__doc__)
        return 2
    lines = []
    found = 0
    for root in roots:
        if not os.path.isdir(root):
            lines.append("!! missing root: %s" % root)
            continue
        for path in walk(root):
            found += 1
            with io.open(path, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
            hits = [(needle, text.count(needle)) for needle in NEEDLES]
            hits = [pair for pair in hits if pair[1]]
            summary = ", ".join("%s x%d" % pair for pair in hits) or "no needles"
            lines.append("%s | %d chars | %s" % (path, len(text), summary))
    lines.insert(0, "scanned %d file(s) under %d root(s)" % (found, len(roots)))
    if not os.path.isdir(os.path.dirname(OUT)):
        os.makedirs(os.path.dirname(OUT))
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("wrote %s (%d lines)" % (OUT, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
