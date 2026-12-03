"""Locate the ``Downtime`` declaration inside ``ProcessModelingLibrary.jar``.

``library.xml`` is one huge document, so a regex over the whole file is a poor
tool: this probe works line by line and writes ``probe/library_downtime.txt``
with (1) every line that mentions ``Downtime``, and (2) the ``<Variables>``
block of the class that declares it.

Usage:
    python tools/probe_library_downtime.py
"""

from __future__ import annotations

import io
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBRARY = (r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins"
           r"\com.anylogic.process_modeling_library_8.9.10.202609231424"
           r"\lib\ProcessModelingLibrary.jar")
OUT = os.path.join(ROOT, "probe")


def main():
    with zipfile.ZipFile(LIBRARY) as archive:
        text = archive.read("library.xml").decode("utf-8", "replace")
    lines = text.splitlines()
    chunks = ["library.xml: %d lines, %d chars" % (len(lines), len(text))]

    hits = [(i + 1, line.strip()) for i, line in enumerate(lines)
            if "Downtime" in line]
    chunks.append("\n== lines mentioning Downtime (%d) ==" % len(hits))
    for number, line in hits[:80]:
        chunks.append("%6d  %s" % (number, line[:400]))

    # The declaration itself: the enclosing ActiveObjectClass of the first
    # <Variable> whose Name is Downtime - i.e. the block that is opened before it.
    for index, line in enumerate(lines):
        if re.search(r'<Name><!\[CDATA\[Downtime\]\]></Name>', line):
            start = index
            for back in range(index, max(-1, index - 4000), -1):
                if "<ActiveObjectClass" in lines[back]:
                    start = back
                    break
            end = index
            for forward in range(index, min(len(lines), index + 4000)):
                if "</ActiveObjectClass>" in lines[forward]:
                    end = forward
                    break
            chunks.append("\n== declaration, lines %d-%d ==" % (start + 1, end + 1))
            chunks.extend(lines[start:end + 1])
            break

    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    body = "\n".join(chunks)
    io.open(os.path.join(OUT, "library_downtime.txt"), "w", encoding="utf-8",
            newline="\n").write(body)
    print("library_downtime.txt %d chars" % len(body))


if __name__ == "__main__":
    main()
