"""Extract ``.alp`` entries from every jar under a root and scan them.

AnyLogic ships model fragments as ``.alp`` resources inside its plugin jars; an
``.alp`` authored that way is real AnyLogic markup and therefore a valid donor
for element shapes that the user's own models do not contain.

Usage:
    python tools/probe_jar_alp.py ROOT
Writes ``probe/jar_alp_scan.txt`` and extracts to ``probe/jar_alp/``.
"""

from __future__ import annotations

import io
import os
import sys
import zipfile

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT_DIR, "probe")
EXTRACT = os.path.join(PROBE, "jar_alp")
OUT = os.path.join(PROBE, "jar_alp_scan.txt")

NEEDLES = [
    "<Events>",
    "<Event>",
    "CDATA[Downtime]",
    "CDATA[Event]",
    "<Mode>TIMEOUT",
    "CYCLIC",
    "<Downtimes>",
]


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    root = argv[1]
    if not os.path.isdir(EXTRACT):
        os.makedirs(EXTRACT)
    lines = []
    jars = 0
    alps = 0
    for base, _dirs, files in os.walk(root):
        for name in files:
            if not name.lower().endswith(".jar"):
                continue
            path = os.path.join(base, name)
            jars += 1
            try:
                archive = zipfile.ZipFile(path)
            except Exception as error:  # noqa: BLE001 - report and continue
                lines.append("!! cannot open %s: %s" % (path, error))
                continue
            with archive:
                for entry in archive.namelist():
                    if not entry.lower().endswith(".alp"):
                        continue
                    alps += 1
                    data = archive.read(entry)
                    text = data.decode("utf-8", "replace")
                    target = os.path.join(
                        EXTRACT, "%s__%s" % (name, entry.replace("/", "_"))
                    )
                    with io.open(target, "wb") as handle:
                        handle.write(data)
                    hits = [(n, text.count(n)) for n in NEEDLES]
                    hits = [pair for pair in hits if pair[1]]
                    summary = ", ".join("%s x%d" % pair for pair in hits) or "no needles"
                    lines.append(
                        "%s :: %s | %d chars | %s" % (path, entry, len(text), summary)
                    )
    lines.insert(0, "jars=%d alp entries=%d" % (jars, alps))
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("wrote %s (%d lines)" % (OUT, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
