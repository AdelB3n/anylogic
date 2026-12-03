"""Find every ``.alp`` on this machine that carries ``<Events>`` / ``<Event>`` markup.

``Event`` is a core graphical element, so - unlike a PML block - it has no
``library.xml`` declaration. Its serialization has to come from a file AnyLogic
itself wrote, which is what this probe locates. It also reports which files
mention ``Downtime`` instances or the pool-side downtime parameters, so the
attestation gates in ``build_pmldonor1.py`` can name a real donor file.

Usage:
    python tools/probe_event_markup.py
Writes ``probe/event_markup.txt`` (locations + verbatim ``<Events>`` blocks).
"""

from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PROBE = os.path.join(PROJECT, "probe")

ROOTS = [
    os.path.join(os.environ.get("USERPROFILE", ""), "Downloads"),
    PROJECT,
    os.path.join(os.environ.get("USERPROFILE", ""), "Documents"),
    os.path.join(os.environ.get("USERPROFILE", ""), ".AnyLogicPLE"),
    r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins",
]

NEEDLES = ("<Events>", "<Event>", "<Downtime", "downtimeSource", "downtimes", "<Downtimes>")
SKIP = ("\\.git\\", "\\probe\\", "\\node_modules\\")


def alp_files():
    seen = set()
    for root in ROOTS:
        if not os.path.isdir(root):
            continue
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
            if any(token in folder + os.sep for token in SKIP):
                continue
            for name in files:
                if name.lower().endswith(".alp"):
                    path = os.path.join(folder, name)
                    key = path.lower()
                    if key not in seen:
                        seen.add(key)
                        yield path


def read_alp(path):
    try:
        with io.open(path, "rb") as handle:
            data = handle.read()
    except OSError as error:
        return None, "read error: %s" % error
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding), None
        except UnicodeDecodeError:
            continue
    return None, "undecodable"


def main():
    lines = []
    total = 0
    for path in alp_files():
        text, error = read_alp(path)
        if error:
            continue
        total += 1
        hits = ["%s=%d" % (needle, text.count(needle)) for needle in NEEDLES if text.count(needle)]
        if not hits:
            continue
        lines.append("%s\n    %s" % (path, "  ".join(hits)))
        for match in re.finditer(r"<Events>.*?</Events>", text, re.S):
            block = match.group(0)
            lines.append("    --- <Events> block, %d chars ---" % len(block))
            for row in block.splitlines():
                lines.append("    " + row.rstrip())
    header = ["scanned %d .alp file(s)" % total, ""]
    out = "\n".join(header + lines) or "no <Events> markup found"
    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    io.open(os.path.join(PROBE, "event_markup.txt"), "w", encoding="utf-8", newline="\n").write(out)
    print(out[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
