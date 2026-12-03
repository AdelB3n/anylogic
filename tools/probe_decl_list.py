"""Read the installed PML descriptor and print the exact declaration of chosen classes.

The point is not curiosity. `app`/`tools` may only write `.alp` markup whose shape was
observed. For the classes with a donor in `templates/` that means the donor file; for the
classes without one (Split, Combine) the fallback the repository allows is the library
declaration itself - which is only usable if the ordered variable list and the port names
are read out of `library.xml` rather than remembered.

    python tools/probe_decl_list.py            # all classes of interest
    python tools/probe_decl_list.py Source     # one class
"""
import sys
import zipfile
import xml.etree.ElementTree as ET

JAR = (r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins"
       r"\com.anylogic.process_modeling_library_8.9.10.202609231424"
       r"\lib\ProcessModelingLibrary.jar")
TARGETS = ["Source", "Queue", "Service", "SelectOutput", "Sink", "ResourcePool",
           "Downtime", "Split", "Combine"]
VALUE_CLASSES = {"Parameter", "PlainVariable", "Variable"}


def text_of(el, tag):
    child = el.find(tag)
    return "" if child is None or child.text is None else child.text.strip()


def describe(class_el):
    name = text_of(class_el, "Name")
    print("\n" + "=" * 66)
    print("CLASS %s  Id=%s" % (name, text_of(class_el, "Id")))
    print("=" * 66)

    for gp in class_el.findall(".//GenericParameter"):
        print("  generic  id=%-16s name=%-12s label=%s"
              % (text_of(gp, "Id"), text_of(gp, "Name"),
                 text_of(gp, "GenericParameterLabel")))

    for port in class_el.findall(".//Port"):
        print("  port     id=%-16s name=%s"
              % (text_of(port, "Id"), text_of(port, "Name")))

    order = []
    for var in class_el.findall("Variables/Variable"):
        cls = var.get("Class") or "Parameter"
        if cls not in VALUE_CLASSES:
            continue
        props = var.find("Properties")
        vtype = "" if props is None else text_of(props, "Type")
        order.append((cls, text_of(var, "Name"), vtype))

    print("  variables (%d, in declared order):" % len(order))
    for i, (cls, vname, vtype) in enumerate(order, 1):
        print("    %2d  %-13s %-42s %s" % (i, cls, vname, vtype))


def main(argv):
    wanted = argv[1:] or TARGETS
    with zipfile.ZipFile(JAR) as zf:
        raw = zf.read("library.xml")
    root = ET.fromstring(raw)
    for entry in root.iter("ActiveObjectClassEntry"):
        class_el = entry.find("ActiveObjectClass")
        if class_el is None:
            continue
        if text_of(class_el, "Name") in wanted:
            describe(class_el)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
