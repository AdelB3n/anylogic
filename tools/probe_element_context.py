"""Print the markup around every real ``Downtime`` / ``Event`` occurrence.

``probe_pml_elements.py`` establishes *where* the tokens are; this probe prints
what they look like, so the builder can clone the shape instead of guessing it.
Writes ``probe/context.txt``.

Usage:
    python tools/probe_element_context.py
"""

from __future__ import annotations

import io
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AL = r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition"
OUT = os.path.join(ROOT, "probe")

TARGETS = [
    (r"C:\Users\ShkoupPc\Downloads\Exercise1_class.alp", "downtimeSource", 3000),
    (os.path.join(AL, r"plugins\com.anylogic.ui_8.9.10.202609231424\resources"
                       r"\templates\tugger.alp"), "downtimes", 3000),
    (os.path.join(ROOT, "templates", "PmlDonor1", "PmlDonor1.alp"), "downtimeSource", 800),
    (os.path.join(ROOT, "generated", "Supermarket", "Supermarket.alp"), "downtimeSource", 2500),
]

LIBRARY = os.path.join(AL, r"plugins\com.anylogic.process_modeling_library_"
                            r"8.9.10.202609231424\lib\ProcessModelingLibrary.jar")


def library_text():
    with zipfile.ZipFile(LIBRARY) as archive:
        return archive.read("library.xml").decode("utf-8", "replace")


def windows(text, token, span):
    out = []
    for match in re.finditer(re.escape(token), text):
        start = max(0, match.start() - span)
        end = min(len(text), match.end() + span)
        out.append(text[start:end])
    return out


def main():
    chunks = []
    for path, token, span in TARGETS:
        if not os.path.isfile(path):
            chunks.append("=== %s :: %s (missing)" % (path, token))
            continue
        text = io.open(path, encoding="utf-8", errors="replace").read()
        found = windows(text, token, span)
        for index, window in enumerate(found, start=1):
            chunks.append("=== %s :: %s #%d of %d (span %d)\n%s"
                          % (os.path.basename(path), token, index, len(found), span, window))

    text = library_text()
    for token in ("Downtime", "<LibraryItem"):
        found = windows(text, token, 1200) if token == "Downtime" else []
        if token == "Downtime":
            for index, window in enumerate(found, start=1):
                chunks.append("=== library.xml :: %s #%d of %d\n%s"
                              % (token, index, len(found), window))
    # the Downtime declaration: find its own <ActiveObjectClass> tag verbatim
    for match in re.finditer(r"<ActiveObjectClass\b[^>]*>", text):
        if "Downtime" in match.group(0):
            chunks.append("=== library.xml :: ActiveObjectClass tag\n%s" % match.group(0))

    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    body = "\n\n".join(chunks)
    io.open(os.path.join(OUT, "context.txt"), "w", encoding="utf-8",
            newline="\n").write(body)
    print("context.txt %d chars, %d sections" % (len(body), len(chunks)))


if __name__ == "__main__":
    main()
