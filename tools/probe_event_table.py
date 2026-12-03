"""Tabulate every ``<Event>`` in the installed examples as one line per event.

The ``<Event>`` skeleton is cloned from a donor, but two fields still need their
semantics pinned down before the weekly tick can be written:

* ``<OccurrenceAtTime>`` - whether the first occurrence uses ``<OccurrenceDate>``
  + ``<OccurrenceTime>`` (calendar) or just ``<OccurrenceTime>`` (model time);
* ``<Timeout>`` - whether a cyclic (``Mode="cyclic"``) event uses it at all.

Usage:
    python tools/probe_event_table.py
Writes ``probe/event_table.txt``: one aligned row per event plus a tally of the
distinct ``(OccurrenceAtTime, Mode)`` combinations with example values.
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


def field(body, tag):
    """Value of ``<tag>`` inside an event body, with its unit when present."""
    match = re.search(r"<%s[^>]*>(.*?)</%s>" % (tag, tag), body, re.S)
    if match is None:
        return "-"
    chunk = match.group(1)
    unit = re.search(r"<Unit Class=\"[^\"]+\"><!\[CDATA\[(.*?)\]\]></Unit>", chunk)
    code = re.search(r"<Code><!\[CDATA\[(.*?)\]\]></Code>", chunk, re.S)
    if code:
        text = code.group(1).strip().replace("\n", " ")
        return "%s %s" % (text, unit.group(1) if unit else "")
    return chunk.strip().replace("\n", " ")


def main():
    rows = []
    combos = {}
    files = 0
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
            if "<Events>" not in text:
                continue
            short = os.path.basename(name)
            for match in re.finditer(r"<Event>.*?</Event>", text, re.S):
                body = match.group(0)
                name_hit = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", body)
                props = re.search(r"<Properties([^>]*)>", body)
                attrs = props.group(1).strip() if props else ""
                at_time = field(body, "OccurrenceAtTime")
                mode = re.search(r'Mode="([^"]*)"', attrs)
                mode = mode.group(1) if mode else "-"
                combos.setdefault((mode, at_time), []).append(
                    "%s/%s: timeout=%s occurrence=%s date=%s recurrence=%s"
                    % (short[:34], (name_hit.group(1) if name_hit else "?")[:18],
                       field(body, "Timeout"), field(body, "OccurrenceTime"),
                       field(body, "OccurrenceDate"), field(body, "RecurrenceCode")))
                rows.append("%-40s %-22s %-12s %-6s %8s %-14s %-14s %-16s %-14s"
                            % ((name_hit.group(1) if name_hit else "?")[:40], short[:22],
                               mode, at_time, attrs.replace("TriggerType=", "")[:8],
                               field(body, "Timeout"), field(body, "OccurrenceTime"),
                               field(body, "RecurrenceCode"), field(body, "OccurrenceDate")))

    out = ["scanned %d .alp file(s); %d event(s)" % (files, len(rows)), "",
           "=== (Mode, OccurrenceAtTime) tally ==="]
    for key in sorted(combos):
        out.append("%-30s %3d" % (str(key), len(combos[key])))
    out.append("")
    out.append("=== samples ===")
    for key in sorted(combos):
        out.append("-- %s --" % (key,))
        out.extend(combos[key][:4])
    out.append("")
    out.append("=== one row per event ===")
    out.extend(rows[:400])

    if not os.path.isdir(PROBE):
        os.makedirs(PROBE)
    text = "\n".join(out)
    io.open(os.path.join(PROBE, "event_table.txt"), "w",
            encoding="utf-8", newline="\n").write(text)
    print(text[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
