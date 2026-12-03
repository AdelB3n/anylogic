"""Dump complete XML blocks by tag name from one or more ``.alp`` files.

Because ``.alp`` markup is hand-formatted with tabs, a tag's extent is found by
matching the opening tag and counting nested occurrences of the same tag name,
not by regex over the whole file. Writes ``probe/blocks_<tag>.txt``.

Usage:
    python tools/probe_alp_blocks.py Downtime Event "C:\\path\\a.alp" "C:\\path\\b.alp"
"""

from __future__ import annotations

import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "probe")


def blocks(text, tag):
    """Yield every top-level ``<tag ...> ... </tag>`` block in document order."""
    open_re = re.compile(r"<" + tag + r"(?=[\s>/])")
    self_close_re = re.compile(r"<" + tag + r"(?=[\s>/])[^>]*/>")
    close_tag = "</" + tag + ">"
    produced = []
    position = 0
    while True:
        match = open_re.search(text, position)
        if not match:
            return produced
        start = match.start()
        if self_close_re.match(text, start):
            end = self_close_re.match(text, start).end()
            produced.append(text[start:end])
            position = end
            continue
        depth = 0
        scan = start
        while True:
            nxt_open = open_re.search(text, scan)
            nxt_close = text.find(close_tag, scan)
            if nxt_close == -1:
                return produced
            if nxt_open and nxt_open.start() < nxt_close:
                depth += 1
                scan = nxt_open.end()
                continue
            depth -= 1
            scan = nxt_close + len(close_tag)
            if depth == 0:
                produced.append(text[start:scan])
                position = scan
                break


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    tags = argv[1].split(",")
    chunks = []
    for path in argv[2:]:
        with io.open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        chunks.append("#" * 78)
        chunks.append("# %s (%d chars)" % (path, len(text)))
        for tag in tags:
            found = blocks(text, tag)
            chunks.append("# %s: %d block(s)" % (tag, len(found)))
            for index, block in enumerate(found):
                chunks.append("--- %s[%d], %d chars ---" % (tag, index, len(block)))
                chunks.append(block)
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    target = os.path.join(OUT, "blocks_%s.txt" % "_".join(tags))
    body = "\n".join(chunks)
    io.open(target, "w", encoding="utf-8", newline="\n").write(body)
    print("%s %d chars" % (os.path.basename(target), len(body)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
