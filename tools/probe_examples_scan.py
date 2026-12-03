"""Scan the installed AnyLogic example models for ``Downtime`` and ``Event`` markup.

The examples plugin (``com.anylogic.examples_<build>\\basicmodels``) ships hundreds
of ``.alp`` files AnyLogic itself wrote. They are the widest oracle on this
machine for the two constructs the donor still lacks:

* a ``Downtime`` **block instance** (``<Downtime .../>`` as an element, not the
  PML ``ActiveObjectClass`` declaration), and
* the ``<Events><Event>`` serialization, including the ``<Properties>`` body
  that carries trigger type, mode and recurrence time.

Usage:
    python tools/probe_examples_scan.py
Writes ``probe/examples_scan.txt``: a per-file needle table plus the verbatim
``<Events>`` blocks of the files that use a cyclic event.
"""

from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PROBE = os.path.join(PROJECT, "probe")

ROOT = (r"C:\ProgramData\AnyLogic 8.9 Personal Learning Edition\eclipse\plugins"
        r"\com.anylogic.examples_8.9.10.202609231424")

NEEDLES = (
    "<Downtime ", "<Downtimes>", "downtimeList", "downtimeSource",
    "<Events>", 'Mode="cyclic"', 'TriggerType="timeout"', "<ScheduleV2>",
)

MAX_DUMPS = 4


def alp_files(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
        for name in sorted(files):
            if name.lower().endswith(".alp"):
                yield os.path.join(folder, name)


def read_alp(path):
    with io.open(path, "rb") as handle:
        data = handle.read()
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return None


def short(path):
    return path.replace(ROOT + os.sep, "")


def main():
    table, dumps = [], []
    counts = dict((needle, 0) for needle in NEEDLES)
    total = 0
    for path in alp_files(ROOT):
        text = read_alp(path)
        if text is None:
            continue
        total += 1
        hits = []
        for needle in NEEDLES:
            found = text.count(needle)
            if found:
                counts[needle] += 1
                hits.append("%s=%d" % (needle, found))
        if not hits:
            continue
        table.append("%-88s %s" % (short(path)[:88], "  ".join(hits)))
        if 'Mode="cyclic"' in text and len(dumps) < MAX_DUMPS:
            match = re.search(r"<Events>.*?</Events>", text, re.S)
            if match:
                dumps.append("%s\n    --- <Events> block, %d chars ---\n%s"
                             % (short(path), len(match.group(0)),
                                "\n".join("    " + row.rstrip()
                                          for row in match.group(0).splitlines())))

    summary = ["scanned %d .alp file(s) under the examples plugin" % total, "",
               "files containing each needle:"]
    for needle in NEEDLES:
        summary.append("  %-22s %d" % (needle, counts[needle]))
    out = "\n".join(summary + ["", "=== per file ==="] + table
                    + ["", "=== cyclic <Events> dumps ==="] + dumps)
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    io.open(os.path.join(PROBE, "examples_scan.txt"), "w",
            encoding="utf-8", newline="\n").write(out)
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
