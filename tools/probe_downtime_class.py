"""Find the real ``Downtime`` class identifier in example models.

A PML block is serialized as ``<EmbeddedObject>`` + ``<ClassName>``, so a Downtime
block would carry ``<ClassName><![CDATA[Downtime]]></ClassName>`` - a string the
tag census never looked for. This probe prints every line of the installed
examples that mentions ``Downtime`` without being one of the two palette
parameter names (``downtimeList`` / ``downtimeSource`` / ``downtimes``).

Usage:
    python tools/probe_downtime_class.py
Writes ``probe/downtime_class.txt``.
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
PARAMETER_NAMES = ("downtimeList", "downtimeSource", "downtimes", "seizeAtDowntimePolicy")


def main():
    rows = []
    files = 0
    carriers = 0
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
            files += 1
            if "Downtime" not in text:
                continue
            interesting = []
            for index, row in enumerate(text.splitlines(), 1):
                if "Downtime" not in row:
                    continue
                if any(token in row for token in PARAMETER_NAMES):
                    continue
                interesting.append("%6d | %s" % (index, row.strip()[:260]))
            if interesting:
                carriers += 1
                rows.append("%s" % path)
                rows.extend(interesting[:40])

    out = ["scanned %d .alp file(s); %d carry a non-parameter Downtime mention"
           % (files, carriers), ""] + rows
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    text = "\n".join(out)
    io.open(os.path.join(PROBE, "downtime_class.txt"), "w",
            encoding="utf-8", newline="\n").write(text)
    print(text[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
