"""Static inspector for AnyLogic ``.alp`` files.

Read-only helper used while hand-authoring the Supermarket model: it prints the
block inventory (library class, set and unset parameters) and connector port
bindings of an existing model, so new models can be assembled only from node
shapes that are already known to load in AnyLogic.

Usage:
    python tools/alp_inspect.py <model.alp> [--class Main]
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

ENVELOPE_CHILDREN = {
    "Id", "Name", "X", "Y", "Label", "PublicFlag", "PresentationFlag",
    "ShowLabel", "ActiveObjectClass", "GenericParameterSubstitute", "Parameters",
    "ReplicationFlag", "Replication", "CollectionType", "InitialLocationType",
    "XCode", "YCode", "ZCode", "ColumnCode", "RowCode", "LatitudeCode",
    "LongitudeCode", "LocationNameCode", "InitializationType",
    "InitializationDatabaseTableQuery", "InitializationDatabaseType",
    "QuantityColumn",
}


def text(node):
    return "" if node is None else (node.text or "").strip()


def value_repr(param):
    value = param.find("Value")
    if value is None:
        return "<unset>"
    cls = value.get("Class", "")
    code = text(value.find("Code"))
    unit = text(value.find("Unit"))
    return code + (f" [{unit}]" if unit else "") + f"  ({cls})"


def dump_blocks(active_class):
    holder = active_class.find("EmbeddedObjects")
    print(f"\n== blocks in class {text(active_class.find('Name'))} ==")
    if holder is None:
        print("  (no EmbeddedObjects)")
        return
    for index, block in enumerate(holder.findall("EmbeddedObject"), start=1):
        class_name = text(block.find("ActiveObjectClass/ClassName"))
        subst = text(block.find(
            "GenericParameterSubstitute/GenericParameterSubstituteReference/ItemName"))
        print(f"  [{index:02d}] {text(block.find('Name'))} :: {class_name}"
              f" :: subst={subst} :: x={text(block.find('X'))}"
              f" y={text(block.find('Y'))}")
        params = block.find("Parameters")
        if params is None:
            print("       (no Parameters element)")
        else:
            for param in params.findall("Parameter"):
                name = text(param.find("Name"))
                if param.find("Value") is not None:
                    print(f"       SET   {name} = {value_repr(param)}")
                else:
                    print(f"       unset {name}")
        extra = [c.tag for c in block
                 if c.tag not in ENVELOPE_CHILDREN]
        if extra:
            print("       extra children: " + ", ".join(sorted(set(extra))))



def dump_connectors(active_class):
    holder = active_class.find("Connectors")
    print(f"\n== connectors in class {text(active_class.find('Name'))} ==")
    if holder is None:
        print("  (no Connectors)")
        return
    for index, conn in enumerate(holder.findall("Connector"), start=1):
        src = conn.find("SourceEmbeddedObjectReference")
        src_port = conn.find("SourceConnectableItemReference")
        dst = conn.find("TargetEmbeddedObjectReference")
        dst_port = conn.find("TargetConnectableItemReference")
        print(f"  [{index:02d}] {text(conn.find('Name'))}: "
              f"{text(src.find('ItemName'))}.{text(src_port.find('ItemName'))}"
              f" ({text(src_port.find('ClassName'))})  ->  "
              f"{text(dst.find('ItemName'))}.{text(dst_port.find('ItemName'))}"
              f" ({text(dst_port.find('ClassName'))})")
        points = conn.findall("Points/Point")
        if points:
            print("        points: " + ", ".join(
                f"({text(p.find('X'))},{text(p.find('Y'))})" for p in points))


def dump_experiment(model):
    experiment = model.find("Experiments/SimulationExperiment")
    print("\n== experiment ==")
    if experiment is None:
        print("  (no SimulationExperiment)")
        return
    for child in experiment:
        if child.tag in {"Presentation", "Parameters"}:
            continue
        if child.tag == "ModelTimeProperties":
            print("  ModelTimeProperties:")
            for field in child:
                print(f"     {field.tag} = {text(field)}")
            continue
        print(f"  {child.tag} = {text(child)}")


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path = argv[0]
    wanted = argv[argv.index("--class") + 1] if "--class" in argv else "Main"

    root = ET.parse(path).getroot()
    model = root.find("Model")
    if model is None:
        print("not an .alp model file: no <Model> element")
        return 1

    print(f"FILE     : {path}")
    print(f"ROOT     : {root.tag}  attrs={root.attrib}")
    print(f"MODEL    : {text(model.find('Name'))}")
    print(f"PACKAGE  : {text(model.find('JavaPackageName'))}")
    print(f"TIMEUNIT : {text(model.find('ModelTimeUnit'))}")
    print(f"ENGINE   : {text(model.find('EngineVersion'))}")

    classes = model.findall("ActiveObjectClasses/ActiveObjectClass")
    print("\n== active object classes ==")
    for active_class in classes:
        objects = active_class.find("EmbeddedObjects")
        count = 0 if objects is None else len(objects.findall("EmbeddedObject"))
        print(f"  {text(active_class.find('Name'))} :: blocks={count}")

    for active_class in classes:
        if text(active_class.find("Name")) == wanted:
            dump_blocks(active_class)
            dump_connectors(active_class)

    dump_experiment(model)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
