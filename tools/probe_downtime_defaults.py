"""Print the declared default of the Downtime trigger/task enums.

A value left unset in an `.alp` falls back to the class default. Whether an
unset `triggerType` means "time based" (what the unplanned-failure Downtime
needs) or "cycle based" changes the model, so read it instead of assuming it.
"""
import sys
import zipfile
import xml.etree.ElementTree as ET

JAR = (r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins"
       r"\com.anylogic.process_modeling_library_8.9.10.202609231424"
       r"\lib\ProcessModelingLibrary.jar")

WANTED = {"triggerType", "taskType", "activityType", "mayPreempt", "usageState"}


def main():
    with zipfile.ZipFile(JAR) as zf:
        root = ET.fromstring(zf.read("library.xml"))
    for entry in root.iter("ActiveObjectClassEntry"):
        cls = entry.find("ActiveObjectClass")
        if cls is None or (cls.findtext("Name") or "").strip() != "Downtime":
            continue
        for var in cls.findall("Variables/Variable"):
            name = (var.findtext("Name") or "").strip()
            if name not in WANTED:
                continue
            props = var.find("Properties")
            vtype = props.findtext("Type") if props is not None else ""
            default = props.find("DefaultValue") if props is not None else None
            code = default.findtext("Code") if default is not None else None
            print("%-14s %-70s default=%s" % (name, (vtype or "").strip(), code))
        # enum constant lists
        for var in cls.findall("Variables/Variable"):
            if (var.findtext("Name") or "").strip().startswith("TRIGGER_"):
                print("enum constant:", (var.findtext("Name") or "").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
