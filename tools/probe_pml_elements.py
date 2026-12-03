"""Dump the AnyLogic-declared shape of the ``Downtime`` block and the ``Event`` element.

The builder may not invent markup (``.clinerules`` 4.8), so before writing a
``Downtime`` or an ``Event`` into ``PmlDonor1.alp`` this probe asks the installed
AnyLogic 8.9.10 where that markup is *declared*:

* ``ProcessModelingLibrary.jar -> library.xml`` carries the ``Downtime``
  ``ActiveObjectClass`` with its ``<Variables>`` - i.e. the exact set of
  ``<Parameter>`` names an ``<EmbeddedObject>`` has to carry.
* the same file carries ``ResourcePool``'s variables, which is where the
  reference to a placed ``Downtime`` lives.
* every ``.alp`` on this machine is scanned for real ``<Downtime>`` / ``<Events>``
  instances, because a serialized example beats a declaration.

Writes ``probe/*.txt`` and prints a one-line summary per section.

Usage:
    python tools/probe_pml_elements.py
"""

from __future__ import annotations

import io
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AL = r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition"
OUT = os.path.join(ROOT, "probe")

SCAN_ROOTS = (r"C:\Users\ShkoupPc\Downloads", r"C:\Users\ShkoupPc\Documents", AL)

# Instances of the two things that are missing from the model, plus the
# attribute names AnyLogic is known to use for an event's trigger.
TOKENS = ("<Downtime", "<Events>", "<Event>", "<Event ", "TriggerType",
          "downtimeSource", "downtimes")


def write(name, text):
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    path = os.path.join(OUT, name)
    io.open(path, "w", encoding="utf-8", newline="\n").write(text)
    print("%-28s %6d chars" % (name, len(text)))
    return path


def alp_files():
    found = []
    for root in SCAN_ROOTS:
        for dirpath, _, filenames in os.walk(root):
            for filename in filenames:
                if filename.lower().endswith(".alp"):
                    found.append(os.path.join(dirpath, filename))
    return found


def scan_instances():
    """Which real ``.alp`` files ever write a Downtime block or an Event?"""
    lines = []
    for path in alp_files():
        try:
            text = io.open(path, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            lines.append("UNREADABLE %s (%s)" % (path, exc))
            continue
        hits = ["%s=%d" % (t, text.count(t)) for t in TOKENS if t in text]
        if hits:
            lines.append("%s\n    %s" % (path, "  ".join(hits)))
    return "\n".join(lines) or "(none of the %d .alp files contains any of %s)" % (
        len(alp_files()), ", ".join(TOKENS))


def jar_named(filename):
    for dirpath, _, filenames in os.walk(os.path.join(AL, "plugins")):
        if filename in filenames:
            return os.path.join(dirpath, filename)
    raise SystemExit("jar not found: %s" % filename)


def library_xml():
    jar = jar_named("ProcessModelingLibrary.jar")
    with zipfile.ZipFile(jar) as archive:
        for name in archive.namelist():
            if name.endswith("library.xml"):
                return jar, name, archive.read(name).decode("utf-8", "replace")
    raise SystemExit("library.xml missing from %s" % jar)


def class_block(text, name):
    """The ``<ActiveObjectClass>`` of ``library.xml`` whose ``Name`` is ``name``."""
    pattern = r'<ActiveObjectClass\b[^>]*\bName="%s"[^>]*>.*?</ActiveObjectClass>' % name
    match = re.search(pattern, text, re.S)
    if match is None:
        return None
    return match.group(0)


def declared_parameters(block):
    """``(name, type, default)`` for every ``Class="Parameter"`` variable."""
    rows = []
    for var in re.finditer(r'<Variable\b[^>]*>.*?</Variable>', block, re.S):
        raw = var.group(0)
        if 'Class="Parameter"' not in raw:
            continue
        name = re.search(r'<Name><!\[CDATA\[(.*?)\]\]></Name>', raw)
        type_name = re.search(r'<Type><!\[CDATA\[(.*?)\]\]></Type>', raw)
        default = re.search(r'<DefaultValue[^>]*>(.*?)</DefaultValue>', raw, re.S)
        rows.append((name.group(1) if name else "?",
                     type_name.group(1) if type_name else "?",
                     re.sub(r"\s+", " ", default.group(1)).strip() if default else ""))
    return rows


def main():
    jar, entry, text = library_xml()
    print("library.xml: %s :: %s" % (jar, entry))

    write("alp_downtime_event_scan.txt", scan_instances())

    for name in ("Downtime", "ResourcePool"):
        block = class_block(text, name)
        if block is None:
            write("%s_class.xml" % name.lower(), "<missing>")
            continue
        write("%s_class.xml" % name.lower(), block)
        rows = declared_parameters(block)
        table = "\n".join("%-34s %-30s %s" % row for row in rows)
        write("%s_params.txt" % name.lower(),
              "%d parameters\n\n%s\n" % (len(rows), table))

    # Where does the Event element come from? AnyLogic documents it as an
    # object-model element, so its declaration has to sit in an objectmodel jar.
    hits = []
    for dirpath, _, filenames in os.walk(os.path.join(AL, "plugins")):
        for filename in filenames:
            if "objectmodel" not in filename or not filename.endswith(".jar"):
                continue
            path = os.path.join(dirpath, filename)
            with zipfile.ZipFile(path) as archive:
                for entry_name in archive.namelist():
                    if re.search(r"event", entry_name, re.I) and entry_name.endswith(
                            (".xml", ".properties", ".txt")):
                        hits.append("%s :: %s" % (filename, entry_name))
    write("objectmodel_event_resources.txt", "\n".join(hits) or "(none)")


if __name__ == "__main__":
    main()
