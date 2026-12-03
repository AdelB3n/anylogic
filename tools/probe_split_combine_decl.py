"""Dump the Split / Combine class declarations out of the installed library descriptor.

Purpose: the repository has verified markup for Source, Queue, Service, SelectOutput,
Sink, ResourcePool and Downtime (templates/PmlDonor1), but NOT for Split or Combine.
Before authoring either by hand, quote the declaration: class <Id>, generic parameter id,
port ids/names and the exact ordered variable list.

Output goes to stdout; run it redirected to a file.

    python tools/probe_split_combine_decl.py > _decl.txt
"""
import re
import sys
import zipfile

JAR = (r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins"
       r"\com.anylogic.process_modeling_library_8.9.10.202609231424"
       r"\lib\ProcessModelingLibrary.jar")
TARGETS = ("Split", "Combine", "Match", "Assembler", "TimeMeasureStart", "TimeMeasureEnd")


def main():
    with zipfile.ZipFile(JAR) as zf:
        name = [n for n in zf.namelist() if n.endswith("library.xml")][0]
        text = zf.read(name).decode("utf-8", "replace")
    print("descriptor entry:", name, "chars:", len(text))

    # Locate every declaration of the target names and print the surrounding element,
    # whatever the actual element nesting turns out to be.
    for target in TARGETS:
        for m in re.finditer(r">\s*%s\s*<" % target, text):
            start = text.rfind("<", 0, max(0, m.start() - 400))
            start = text.rfind("<", 0, m.start())
            # walk back to the opening tag of the enclosing class-ish element
            open_at = text.rfind("<Class", 0, m.start())
            if open_at < 0:
                continue
            end_at = text.find("</Class>", m.start())
            raw = text[open_at:end_at if end_at > 0 else m.start() + 4000]
            print("\n" + "#" * 70)
            print("# context for", target, "at char", m.start())
            print("#" * 70)
            print(raw[:2500])
            break
        else:
            print("\n(no declaration found for %s)" % target)
    return 0

    for raw in re.findall(r"<Class>.*?</Class>", text, re.S):
        m = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", raw)
        if not m or m.group(1) not in TARGETS:
            continue
        cls = m.group(1)
        cid = re.search(r"<Id>(.*?)</Id>", raw)
        print("\n" + "=" * 70)
        print("CLASS", cls, "Id=", cid.group(1) if cid else "?")
        print("=" * 70)
        # generic parameters
        for gp in re.finditer(r"<GenericParameter>.*?</GenericParameter>", raw, re.S):
            gid = re.search(r"<Id>(.*?)</Id>", gp.group(0))
            gnm = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", gp.group(0))
            print("  generic: id=%s name=%s" % (gid.group(1) if gid else "?",
                                                gnm.group(1) if gnm else "?"))
        # ports
        for p in re.finditer(r"<Port>.*?</Port>", raw, re.S):
            pid = re.search(r"<Id>(.*?)</Id>", p.group(0))
            pnm = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", p.group(0))
            print("  port: id=%s name=%s" % (pid.group(1) if pid else "?",
                                             pnm.group(1) if pnm else "?"))
        # ordered variables (parameters + plain)
        order = []
        for v in re.finditer(r"<(Parameter|PlainVariable|Variable)>(.*?)</\1>", raw, re.S):
            vn = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", v.group(2))
            order.append("%s:%s" % (v.group(1), vn.group(1) if vn else "?"))
        print("  variables (in order, %d):" % len(order))
        for i, v in enumerate(order):
            print("    %2d %s" % (i + 1, v))


if __name__ == "__main__":
    sys.exit(main())
