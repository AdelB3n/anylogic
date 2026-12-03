"""Order of the top-level child elements of an ``ActiveObjectClass`` in real models.

The donor file is assembled by inserting ``<Events>``, ``<Connectors>``, ``<Schedules>``
and ``<EmbeddedObjects>`` into a skeleton, so their relative order is a decision this
project made rather than one it copied. Example models that contain both ``<Events>`` and
``<Connectors>`` show where AnyLogic itself puts them.

Usage:
    python tools/probe_layout_order.py
Writes ``probe/layout_order.txt``.
"""

from __future__ import annotations

import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PROBE = os.path.join(PROJECT, "probe")

ROOT = (r"C:\ProgramData\AnyLogic 8.9 Personal Learning Edition\eclipse\plugins"
        r"\com.anylogic.examples_8.9.10.202609231424")

TAGS = ("<CurrentLevel>", "<ConnectionsId>", "<Connectors>", "<Events>", "<Schedules>",
        "<EmbeddedObjects>", "<Presentations>", "<Datasets>", "<Charts>")


def main():
    rows = []
    shown = 0
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in sorted(names):
            if not name.lower().endswith(".alp"):
                continue
            path = os.path.join(folder, name)
            try:
                with io.open(path, "rb") as handle:
                    text = handle.read().decode("utf-8", "replace")
            except OSError:
                continue
            if "<Events>" not in text or "<Connectors>" not in text:
                continue
            found = []
            for tag in TAGS:
                index = text.find(tag)
                if index >= 0:
                    found.append((index, tag))
            order = " < ".join(tag for _, tag in sorted(found))
            rows.append("%-52s %s" % (name[:52], order))
            shown += 1
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    out = "\n".join(["%d model(s) with both <Events> and <Connectors>:" % shown, ""] + rows)
    io.open(os.path.join(PROBE, "layout_order.txt"), "w",
            encoding="utf-8", newline="\n").write(out)
    print(out[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
