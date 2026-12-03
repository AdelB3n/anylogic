"""Build the TelaioTech S.p.A. AS-IS discrete-event model (AnyLogic 8.9.10, PML).

This is the deliverable builder: it writes a populated `.alp` for the custom-T720
flow described in the assignment (`TelaioTech_Assignment`, 28 slides + the VSM
workbook) and specified block-by-block in
`04_AnyLogic/AnyLogic_model_specification.md`.

Where the markup comes from
---------------------------
* `templates/PmlDonor1/PmlDonor1.alp` is the markup donor for Source, Queue,
  Service, SelectOutput, Sink, ResourcePool, Downtime, Schedule and Event.
  Blocks are cloned out of it as raw text: `<Name>`, `<Id>`, `<X>/<Y>` and the
  parameter values are rewritten, everything else is copied byte for byte.
* `Split` and `Combine` have no donor anywhere on this machine, so their
  `<Parameters>` list is generated from the installed descriptor
  (`ProcessModelingLibrary.jar -> library.xml`), which is also what the donor's
  own parameter lists were checked against. Their element skeleton is the same
  shape as the cloned blocks (ReplicationFlag / CollectionType / ...).

Scope
-----
AS-IS plant only: one shift Mon-Fri 08:00-12:00 and 13:00-17:00, twelve-month
horizon, one order every 5 effective working hours (408 orders/year), the eleven
production stages of the VSM, the FAT rework loop with the 29/42/13/10/6 split,
the packaging redo, the painting-booth failures and the cycle-based routine
maintenance.

Every number is annotated with where it comes from: `FACT` is stated by the
assignment, `A<n>` is a row of `knowledge/TELAIOTECH_ASSUMPTIONS_A1_A13.md`.

Usage
-----
    python tools/build_telaiotech.py                 # write the model
    python tools/build_telaiotech.py --check         # validate and report only
    python tools/build_telaiotech.py --sequential    # no Split/Combine fallback

Output: `<target>/TelaioTech_ASIS.alp`, next to the existing empty
`TelaiotechProject.alp` which is left untouched (and backed up if it is ever
the file being written).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DONOR_ALP = os.path.join(REPO, "templates", "PmlDonor1", "PmlDonor1.alp")
TARGET_DIR = (r"C:\Users\ShkoupPc\Documents\management engineering BG\OM"
              r"\TelaioTech_Assignment\New Model\TelaiotechProject")
TARGET_ALP = os.path.join(TARGET_DIR, "TelaioTech_ASIS.alp")

LIBRARY_JAR = (r"C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins"
               r"\com.anylogic.process_modeling_library_8.9.10.202609231424"
               r"\lib\ProcessModelingLibrary.jar")

MODEL_NAME = "TelaioTech_ASIS"
MODEL_PACKAGE = "telaiotech_asis"
PML = "com.anylogic.libraries.processmodeling"

# Monday 2026-11-30, the start date the donor schedule was verified against.
START_DATE_MS = 1795996800000
HORIZON_H = 8760.0                      # R6: 12 months
SEED = 12345                            # spec s.8 E1

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def read_text(path):
    with open(path, "r", encoding="utf-8-sig") as fh:
        return fh.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


class Ids:
    """Monotonic id generator inside the skeleton's own id space."""

    def __init__(self, first):
        self.next = first
        self.seen = set()

    def __call__(self):
        self.next += 7
        lid = str(self.next)
        while lid in self.seen:
            self.next += 7
            lid = str(self.next)
        self.seen.add(lid)
        return lid


def code_value(text):
    return ('<Value Class="CodeValue"><Code><![CDATA[%s]]></Code></Value>' % text)


def code_unit_value(text, unit="HOUR"):
    return ('<Value Class="CodeUnitValue"><Code><![CDATA[%s]]></Code>'
            '<Unit Class="TimeUnits"><![CDATA[%s]]></Unit></Value>' % (text, unit))


def param(name, value=None):
    if value is None:
        return '<Parameter><Name><![CDATA[%s]]></Name></Parameter>' % name
    return ('<Parameter><Name><![CDATA[%s]]></Name>%s</Parameter>'
            % (name, value))


# ---------------------------------------------------------------------------
# descriptor: the parameter skeleton of a PML class, straight out of the jar
# ---------------------------------------------------------------------------


def descriptor_parameters(class_name):
    """Return the class's `Parameter` variable names in declared order."""
    with zipfile.ZipFile(LIBRARY_JAR) as zf:
        root = ET.fromstring(zf.read("library.xml"))
    for entry in root.iter("ActiveObjectClassEntry"):
        cls = entry.find("ActiveObjectClass")
        if cls is None:
            continue
        name = cls.findtext("Name") or ""
        if name.strip() != class_name:
            continue
        out = []
        for var in cls.findall("Variables/Variable"):
            if (var.get("Class") or "Parameter") == "Parameter":
                out.append((var.findtext("Name") or "").strip())
        return out
    raise SystemExit("class %r not found in the library descriptor" % class_name)


def descriptor_generics(class_name):
    with zipfile.ZipFile(LIBRARY_JAR) as zf:
        root = ET.fromstring(zf.read("library.xml"))
    for entry in root.iter("ActiveObjectClassEntry"):
        cls = entry.find("ActiveObjectClass")
        if cls is None or (cls.findtext("Name") or "").strip() != class_name:
            continue
        return [g.findtext("Id").strip() for g in cls.findall(".//GenericParameter")]
    raise SystemExit("class %r not found in the library descriptor" % class_name)

def donor_blocks(donor_text):
    out = {}
    for m in re.finditer(r"<EmbeddedObject>.*?</EmbeddedObject>", donor_text, re.S):
        raw = m.group(0)
        nm = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", raw)
        out[nm.group(1)] = raw
    return out


def donor_events(donor_text):
    out = {}
    for alt in ("Event", "Schedule"):
        for m in re.finditer(r"<%s>.*?</%s>" % (alt, alt), donor_text, re.S):
            raw = m.group(0)
            nm = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", raw)
            if nm:
                out[nm.group(1)] = raw
    return out


def reidentify(raw, ids):
    return re.sub(r"<Id>\d+</Id>", lambda m: "<Id>%s</Id>" % ids(), raw)


def rename_first(raw, old, new):
    needle = "<Name><![CDATA[%s]]></Name>" % old
    if needle not in raw:
        raise SystemExit("donor block %r: name element not found" % old)
    return raw.replace(needle, "<Name><![CDATA[%s]]></Name>" % new, 1)


def move_to(raw, x, y):
    return re.sub(r"<X>-?\d+</X><Y>-?\d+</Y>",
                  "<X>%d</X><Y>%d</Y>" % (x, y), raw, count=1)


SKIPPED_PARAMS = []


def set_params(raw, values):
    """Set/clear parameters of one cloned block, by name.

    A donor block need not carry every parameter its class declares - the
    Downtime blocks in `PmlDonor1` carry only the ones the builder set. A name
    that is absent is recorded in `SKIPPED_PARAMS` instead of being inserted at a
    guessed position: adding a parameter in the wrong place is the exact defect
    that rebounds a whole parameter list (queues_resources_routing.md s.3).
    """
    for name, value in values.items():
        pattern = (r"<Parameter>\s*<Name><!\[CDATA\[%s\]\]></Name>.*?</Parameter>"
                   % re.escape(name))
        repl = param(name, value).replace("\\", "\\\\")
        raw, n = re.subn(pattern, repl, raw, count=1, flags=re.S)
        if n != 1:
            SKIPPED_PARAMS.append(name)
    return raw


def set_cdata_text(raw, tag, value):
    pattern = r"<%s><!\[CDATA\[.*?\]\]></%s>" % (tag, tag)
    raw, n = re.subn(pattern, "<%s><![CDATA[%s]]></%s>" % (tag, value, tag),
                     raw, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("cdata element %r not found" % tag)
    return raw


def set_code_unit(raw, tag, code, unit="HOUR"):
    """Replace the body of a `<tag Class="CodeUnitValue">` element."""
    pattern = r'<%s Class="CodeUnitValue">.*?</%s>' % (tag, tag)
    repl = ('<%s Class="CodeUnitValue"><Code><![CDATA[%s]]></Code>'
            '<Unit Class="TimeUnits"><![CDATA[%s]]></Unit></%s>'
            % (tag, code, unit, tag))
    raw, n = re.subn(pattern, repl, raw, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("code-unit element %r not found" % tag)
    return raw


# ---------------------------------------------------------------------------
# classes without a donor: parameter list generated from the descriptor
# ---------------------------------------------------------------------------

BLOCK_SHELL = """<EmbeddedObject>
					<Id>{id}</Id>
					<Name><![CDATA[{name}]]></Name>
					<X>{x}</X><Y>{y}</Y>
					<Label><X>-10</X><Y>-15</Y></Label>
					<PublicFlag>false</PublicFlag>
					<PresentationFlag>true</PresentationFlag>
					<ShowLabel>true</ShowLabel>
					<ActiveObjectClass>
						<PackageName><![CDATA[{pml}]]></PackageName>
						<ClassName><![CDATA[{cls}]]></ClassName>
					</ActiveObjectClass>
					<GenericParameterSubstitute>
{generics}
					</GenericParameterSubstitute>
					<Parameters>
{params}
					</Parameters>
					<ReplicationFlag>false</ReplicationFlag>
					<Replication Class="CodeValue">
						<Code><![CDATA[100]]></Code>
					</Replication>
					<CollectionType>ARRAY_LIST_BASED</CollectionType>
					<InitialLocationType>XYZ</InitialLocationType>
					<XCode Class="CodeValue">
						<Code><![CDATA[0]]></Code>
					</XCode>
					<YCode Class="CodeValue">
						<Code><![CDATA[0]]></Code>
					</YCode>
					<ZCode Class="CodeValue">
						<Code><![CDATA[0]]></Code>
					</ZCode>
					<ColumnCode Class="CodeValue">
						<Code><![CDATA[0]]></Code>
					</ColumnCode>
					<RowCode Class="CodeValue">
						<Code><![CDATA[0]]></Code>
					</RowCode>
					<LocationNameCode Class="CodeValue">
						<Code><![CDATA[""]]></Code>
					</LocationNameCode>
					<InitializationType>SPECIFIED_NUMBER</InitializationType>
					<InitializationDatabaseTableQuery>
						<Id>{qid}</Id>
						<TableReference>
						</TableReference>
					</InitializationDatabaseTableQuery>
					<InitializationDatabaseType>ONE_AGENT_PER_DATABASE_RECORD</InitializationDatabaseType>
					<QuantityColumn>
					</QuantityColumn>
				</EmbeddedObject>"""

GENERIC_REF = """						<GenericParameterSubstituteReference>
							<PackageName><![CDATA[{pml}]]></PackageName>
							<ClassName><![CDATA[{cls}]]></ClassName>
							<ItemName><![CDATA[{gid}]]></ItemName>
						</GenericParameterSubstituteReference>"""


def composed_block(class_name, name, x, y, values, ids):
    """A block whose markup is composed from the descriptor, not cloned.

    Only `Split` and `Combine` need this: no `.alp` on this machine contains
    either class, so there is no donor to copy. The parameter list is taken from
    the installed descriptor in declared order - the same rule the donor's own
    lists satisfy.
    """
    params = descriptor_parameters(class_name)
    unknown = set(values) - set(params)
    if unknown:
        raise SystemExit("%s: unknown parameter(s) %s" % (class_name, sorted(unknown)))
    body = "\n".join("\t\t\t\t\t\t" + param(p, values.get(p)) for p in params)
    generics = "\n".join(
        GENERIC_REF.format(pml=PML, cls=class_name, gid=gid)
        for gid in descriptor_generics(class_name))
    return BLOCK_SHELL.format(
        id=ids(), name=name, x=x, y=y, pml=PML, cls=class_name,
        generics=generics, params=body, qid=ids())


# ---------------------------------------------------------------------------
# 1. Model parameters - every tunable number of the AS-IS case, in one place
# ---------------------------------------------------------------------------
# FACT = stated by the assignment, A<n> = row of the assumptions register.
PARAMS = [
    # name, java type, default, provenance
    ("interarrivalRate", "double", "408.0/8760.0",
     "R9: one order every 5 effective working hours = 408/year over 8760 clock hours"),
    ("pDataComplete", "double", "0.18",
     "spec s.4: order data incomplete in 18% of the releases (loop, A6)"),
    ("pKitComplete", "double", "0.54", "spec s.4: kit complete in 54% of the checks"),
    ("pRework", "double", "0.15",
     "R3/FACT: 15% of the machines get at least one FAT rework (A4)"),
    ("pRepeatPackaging", "double", "0.12", "spec s.4: 12% of the shipments are repacked"),
    ("boothFailures", "int", "0", "counter: unplanned painting-booth failures observed"),
    ("boothMaintenances", "int", "0", "counter: routine maintenance interventions observed"),
    ("boothCycles", "int", "0", "counter: painting cycles since the last maintenance"),
    ("shippedCount", "int", "0", "counter: orders that reached the sink"),
    ("tEntry", "java.util.ArrayDeque<Double>", "new java.util.ArrayDeque<Double>()",
     "FIFO of release instants; the only object-typed parameter of the model"),
    ("sumLeadTime", "double", "0.0",
     "running sum of (exit time - release time), in model hours"),
]

# ---------------------------------------------------------------------------
# 2. Resources - the 35 declared people plus the booth (spec s.3, A5, A8)
# ---------------------------------------------------------------------------
# name, capacity, follows workShift, downtime blocks, provenance
POOLS = [
    ("planner", 1, True, None, "planning: openOrder + verifyOrder + shortage (A8)"),
    ("warehouseOperators", 2, True, None, "material check (A2)"),
    ("machiningOperators", 6, True, None, "frame preparation"),
    ("paintingBooth", 1, True, "{ maintenanceCycles, failureRepair }",
     "the constraint of the case; failures + cycle-based maintenance (spec s.6)"),
    ("painter", 1, True, None,
     "A4: the booth is automatic but needs loading; one operator assumed"),
    ("preassemblyOperators", 5, True, None, "module pre-assembly + leak rework (A8)"),
    ("assemblers", 10, True, None, "final assembly + mechanical rework (A8)"),
    ("electricians", 4, True, None, "electrical wiring + wiring rework (A8)"),
    ("automationTechs", 2, True, None, "software parameterisation + rework (A8)"),
    ("testers", 2, True, None, "FAT + documentation rework (A8)"),
    ("logisticsOperators", 2, True, None, "shipment"),
    ("maintenanceTechnician", 1, False, None,
     "spec s.1.1: no shift, restoration started during the shift may run past 17:00"),
]

# ---------------------------------------------------------------------------
# 3. The process - spec s.4, one Service block per stage
# ---------------------------------------------------------------------------
# A Service block is Seize -> Delay -> Release in one element, which is exactly
# one production stage with its labor pool.
#
# Every stage suspends at the end of the shift and re-seizes a free unit when the
# shift starts again (see build_service). That is the only way the shift in
# spec s.1.1 constrains capacity: if the entity is *not* suspended, a 68 h
# assembly task runs to completion at night with nobody at the bench, the pool is
# never charged its declared work content, and the plant produces far above the
# capacity that s.3 says it has. The E1 run proved this: the booth (capacity 1,
# suspended) held exactly the specified 8 h per order and showed 97 % occupancy,
# while `electrical` - 4 electricians, uniform(36,52) = 44 h per machine, 222 %
# load according to the benchmark - reported 66 % occupancy with a flat queue at
# 2 and let 232 machines/year through a stage that can physically do 185.
# name, pool, delay expression, x, y, preemption policy, note
DEFAULT_PREEMPTION = "PP_SEIZE_ANY_RESOURCE"

SERVICES = [
    ("openOrder", "planner", "triangular( 0.5, 1, 1.5 )", 200, 80, None,
     "ERP order opening"),
    ("verifyOrder", "planner", "triangular( 2, 3, 4 )", 340, 80, None,
     "technical verification"),
    ("checkMaterial", "warehouseOperators", "triangular( 6, 10, 14 )", 480, 80, None,
     "kit check; 1.46 passes per machine on average (A2)"),
    ("shortage", "planner", "uniform( 2, 6 )", 480, 200, None,
     "shortage management"),
    ("framePrep", "machiningOperators", "triangular( 14, 18, 22 )", 900, 40, None,
     "machining of the frame"),
    ("painting", "paintingBooth", "uniform( 6, 10 )", 1040, 40, "PP_SEIZE_ANY_RESOURCE",
     "the booth suspends at shift end, which is what adds the extra cycle (A10)"),
    ("modulePrep", "preassemblyOperators", "triangular( 24, 30, 36 )", 900, 160, None,
     "parallel branch: module pre-assembly"),
    ("finalAssembly", "assemblers", "triangular( 56, 68, 80 )", 1180, 220, None,
     "final assembly after the AND join"),
    ("electrical", "electricians", "uniform( 36, 52 )", 1320, 220, None,
     "mean 44 h: the constraint of the plant"),
    ("software", "automationTechs", "triangular( 6, 8, 10 )", 1460, 220, None,
     "software parameterisation"),
    ("fat", "testers", "triangular( 14, 18, 22 )", 1600, 220, None,
     "factory acceptance test, repeated after every rework (A5)"),
    ("reworkWiring", "electricians", "triangular( 6, 9, 12 )", 2020, 100, None,
     "29 of the 100 non-conformities"),
    ("reworkMechanical", "assemblers", "triangular( 8, 12, 16 )", 2020, 220, None,
     "42 of the 100 non-conformities"),
    ("reworkSoftware", "automationTechs", "uniform( 3, 7 )", 2020, 340, None,
     "13 of the 100 non-conformities"),
    ("reworkLeaks", "preassemblyOperators", "triangular( 4, 6, 8 )", 2020, 440, None,
     "10: pneumatic / hydraulic leaks"),
    ("reworkDocs", "testers", "uniform( 3, 5 )", 2020, 540, None,
     "6: test documentation"),
    ("shipment", "logisticsOperators", "triangular( 8, 12, 16 )", 1740, 440, None,
     "packing and shipment"),
]

# name, condition expression, x, y, note
SELECTS = [
    ("dataComplete", "uniform() < pDataComplete", 340, 200,
     "order-data loop: 18% go back to openOrder (A6)"),
    ("kitComplete", "uniform() < pKitComplete", 620, 80,
     "46% need shortage management first"),
    ("fatPassed", "uniform() < pRework", 1740, 220,
     "15% of the machines go to rework"),
    ("rwWiring", "uniform() < 0.29", 1880, 100, "29/100 wiring or labelling"),
    ("rwMechanical", "uniform() < 0.42/0.71", 1880, 220,
     "42/100 mechanical, conditional on not being wiring"),
    ("rwSoftware", "uniform() < 0.13/0.29", 1880, 340,
     "13/100 software parameter, conditional"),
    ("rwLeaks", "uniform() < 0.10/0.16", 1880, 440,
     "10/100 leak, else the remaining 6/100 documentation"),
    ("packagingOk", "uniform() < pRepeatPackaging", 1600, 440,
     "12% are packed again"),
]

# ---------------------------------------------------------------------------
# 4. Element builders
# ---------------------------------------------------------------------------
VAR_TEMPLATE = """<Variable Class="Parameter">
					<Id>{id}</Id>
					<Name><![CDATA[{name}]]></Name>
					<X>{x}</X><Y>{y}</Y>
					<Label><X>10</X><Y>0</Y></Label>
					<PublicFlag>false</PublicFlag>
					<PresentationFlag>true</PresentationFlag>
					<ShowLabel>true</ShowLabel>
					<Properties SaveInSnapshot="true" ModificatorType="STATIC">
						<Type><![CDATA[{jtype}]]></Type>
						<UnitType><![CDATA[NONE]]></UnitType>
						<SdArray>false</SdArray>
						<DefaultValue Class="CodeValue">
							<Code><![CDATA[{default}]]></Code>
						</DefaultValue>
						<ParameterEditor>
							<Id>{eid}</Id>
							<EditorContolType>TEXT_BOX</EditorContolType>
							<MinSliderValue><![CDATA[0]]></MinSliderValue>
							<MaxSliderValue><![CDATA[100]]></MaxSliderValue>
							<DelimeterType>NO_DELIMETER</DelimeterType>
						</ParameterEditor>
					</Properties>
				</Variable>"""

CONNECTOR_TEMPLATE = """<Connector>
					<Id>{id}</Id>
					<Name><![CDATA[connector{n}]]></Name>
					<X>0</X><Y>0</Y>
					<Label><X>10</X><Y>0</Y></Label>
					<PublicFlag>false</PublicFlag>
					<PresentationFlag>true</PresentationFlag>
					<ShowLabel>false</ShowLabel>
					<SourceEmbeddedObjectReference><PackageName><![CDATA[{pkg}]]></PackageName><ClassName><![CDATA[Main]]></ClassName><ItemName><![CDATA[{src}]]></ItemName></SourceEmbeddedObjectReference>
					<SourceConnectableItemReference><PackageName><![CDATA[{pml}]]></PackageName><ClassName><![CDATA[{srccls}]]></ClassName><ItemName><![CDATA[{sport}]]></ItemName></SourceConnectableItemReference>
					<TargetEmbeddedObjectReference><PackageName><![CDATA[{pkg}]]></PackageName><ClassName><![CDATA[Main]]></ClassName><ItemName><![CDATA[{dst}]]></ItemName></TargetEmbeddedObjectReference>
					<TargetConnectableItemReference><PackageName><![CDATA[{pml}]]></PackageName><ClassName><![CDATA[{dstcls}]]></ClassName><ItemName><![CDATA[{dport}]]></ItemName></TargetConnectableItemReference>
					<Points><Point><X>{x1}</X><Y>{y1}</Y></Point><Point><X>{x2}</X><Y>{y2}</Y></Point></Points>
				</Connector>"""


class Model:
    """Collects the elements of `Main` and remembers where each one sits."""

    def __init__(self, ids):
        self.ids = ids
        self.blocks = []          # raw markup of every EmbeddedObject
        self.variables = []
        self.schedules = []
        self.events = []
        self.where = {}           # block name -> (class name, x, y)

    def add_block(self, raw, name, class_name, x, y):
        self.blocks.append(raw)
        self.where[name] = (class_name, x, y)

    def connectors(self, routes, pkg):
        out = []
        for i, (src, sport, dst, dport) in enumerate(routes, 1):
            if src not in self.where:
                raise SystemExit("route %d: unknown source block %r" % (i, src))
            if dst not in self.where:
                raise SystemExit("route %d: unknown target block %r" % (i, dst))
            scls, sx, sy = self.where[src]
            dcls, dx, dy = self.where[dst]
            out.append(CONNECTOR_TEMPLATE.format(
                id=self.ids(), n=i, pkg=pkg, pml=PML,
                src=src, srccls=scls, sport=sport,
                dst=dst, dstcls=dcls, dport=dport,
                x1=sx + 45, y1=sy + 20, x2=dx, y2=dy + 20))
        return "\n".join(out)


def build_pool(name, capacity, shift, downtime, template, ids, x, y):
    raw = reidentify(template, ids)
    raw = rename_first(raw, "boothPool", name)
    raw = move_to(raw, x, y)
    values = {
        "capacityDefinitionType": code_value("self.CAPACITY_SCHEDULE_ON_OFF" if shift
                                             else "self.CAPACITY_DIRECT"),
        "capacity": code_value(str(capacity)),
        "capacityOnValue": code_value(str(capacity)),
        "capacityScheduleOnOff": code_value("workShift") if shift else None,
        "downtimeList": code_value(downtime) if downtime else None,
        "forceStatisticsCollection": code_value("true"),
    }
    return set_params(raw, values)


def build_service(name, pool, delay, x, y, policy, template, ids, on_exit=None):
    raw = reidentify(template, ids)
    raw = rename_first(raw, "servicePause", name)
    raw = move_to(raw, x, y)
    values = {
        "seizeFromOnePool": code_value("true"),
        "resourcePool": code_value(pool),
        "resourceQuantity": code_value("1"),
        "maximumCapacity": code_value("true"),
        "delayTime": code_unit_value(delay),
        # the shift in spec s.1.1 only binds if the task is suspended when the
        # unit becomes unavailable, and resumes on a free unit next shift. Without
        # this pair a 44-68 h delay completes overnight with no crew and the stage
        # stops being a constraint (see the comment above SERVICES).
        "taskPreemptionPolicy": code_value("self.%s" % (policy or DEFAULT_PREEMPTION)),
        "suspendResumeEntities": code_value("true"),
        # the donor's probe hooks are removed: this is the real model, and its
        # observability comes from the counters and the weekly event instead
        "onEnterDelay": None,
        "onExit": code_value(on_exit) if on_exit else None,
        "onTaskSuspended": None,
        "onTaskResumed": None,
    }
    return set_params(raw, values)




def descriptor_ports(class_name):
    with zipfile.ZipFile(LIBRARY_JAR) as zf:
        root = ET.fromstring(zf.read("library.xml"))
    for entry in root.iter("ActiveObjectClassEntry"):
        cls = entry.find("ActiveObjectClass")
        if cls is None or (cls.findtext("Name") or "").strip() != class_name:
            continue
        return [(p.findtext("Name") or "").strip() for p in cls.findall(".//Port")]
    raise SystemExit("class %r not found in the library descriptor" % class_name)


SOURCE_ON_EXIT = "tEntry.addLast(time());"

SINK_ON_ENTER = """if (!tEntry.isEmpty()) { sumLeadTime = sumLeadTime + (time() - tEntry.removeFirst()); }
shippedCount = shippedCount + 1;
if (shippedCount % 25 == 0) { traceln("  shipped #" + shippedCount + " at t=" + Math.round(time()) + " h"); }"""

MAINTENANCE_DOWNTIME = {
    "activityType": code_value("self.ACTIVITY_MAINTENANCE"),
    "triggerType": code_value("self.TRIGGER_CYCLIC"),
    "cyclesToOccurrence": code_value("uniform_discr(1, 3)"),
    "cyclesToFirstOccurrence": code_value("uniform_discr(1, 3)"),
    "taskType": code_value("self.TASK_DELAY"),
    "taskDuration": code_unit_value("0.5"),
    "taskDelayResource": code_value("maintenanceTechnician"),
    "mayPreempt": code_value("false"),
    # `onDowntimeTriggered` is an ACTION parameter: its value is a body of Java
    # statements, not a condition. An expression such as `(x = x + 1) > 0` is
    # rejected by ECJ ("The left-hand side of an assignment must be a variable"
    # / "Syntax error on token \">\", invalid AssignmentOperator"), so the
    # counter is bumped with a plain statement.
    "onDowntimeTriggered": code_value("boothMaintenances++;"),
}

FAILURE_DOWNTIME = {
    "activityType": code_value("self.ACTIVITY_FAILURE"),
    "triggerType": code_value("self.TRIGGER_CYCLIC"),
    # "one stoppage every 3 months" (A11) expressed in cycles, because 8.9.10's
    # Downtime declares exactly two triggers - TRIGGER_CYCLIC and
    # TRIGGER_SCHEDULE - and no elapsed-time trigger. The booth paints about
    # 408/4 = 102 machines per quarter, so 102 cycles is the same rate.
    "cyclesToOccurrence": code_value("102"),
    "cyclesToFirstOccurrence": code_value("102"),
    "taskType": code_value("self.TASK_DELAY"),
    "taskDuration": code_unit_value("2"),
    "taskDelayResource": code_value("maintenanceTechnician"),
    # action parameter -> statements only (see MAINTENANCE_DOWNTIME above)
    "onDowntimeTriggered": code_value("boothFailures++;"),
}

KPI_ACTION = """double meanLT = shippedCount > 0 ? sumLeadTime / shippedCount : 0.0;
double months = Math.max(time(), 1.0) / 730.5;
traceln("=== TELAIOTECH AS-IS  t=" + Math.round(time()) + " h = " + String.format("%.1f", time() / 24.0) + " calendar days");
traceln("  released=" + orderRelease.count() + " shipped=" + shippedCount + " wip=" + (orderRelease.count() - shippedCount));
traceln("  released/month=" + String.format("%.2f", orderRelease.count() / months) + " throughput/month=" + String.format("%.2f", shippedCount / months));
traceln("  leadTime mean=" + String.format("%.1f", meanLT) + " h = " + String.format("%.2f", meanLT / 24.0) + " calendar days");
traceln("  util% planning=" + String.format("%.1f", 100 * planner.utilization()) + " warehouse=" + String.format("%.1f", 100 * warehouseOperators.utilization()) + " machining=" + String.format("%.1f", 100 * machiningOperators.utilization()) + " booth=" + String.format("%.1f", 100 * paintingBooth.utilization()));
traceln("  util% preassembly=" + String.format("%.1f", 100 * preassemblyOperators.utilization()) + " assembly=" + String.format("%.1f", 100 * assemblers.utilization()) + " electrical=" + String.format("%.1f", 100 * electricians.utilization()) + " software=" + String.format("%.1f", 100 * automationTechs.utilization()) + " test=" + String.format("%.1f", 100 * testers.utilization()));
traceln("  booth: failures=" + boothFailures + " maintenances=" + boothMaintenances + " cycles=" + boothCycles);
traceln("  queue: planning=" + openOrder.queueSize() + " warehouse=" + checkMaterial.queueSize() + " machining=" + framePrep.queueSize() + " booth=" + painting.queueSize() + " preassembly=" + modulePrep.queueSize() + " assembly=" + finalAssembly.queueSize() + " electrical=" + electrical.queueSize() + " test=" + fat.queueSize());"""

ROUTES_PARALLEL = [
    ("orderRelease", "out", "openOrder", "in"),
    ("openOrder", "out", "verifyOrder", "in"),
    ("verifyOrder", "out", "dataComplete", "in"),
    ("dataComplete", "outT", "openOrder", "in"),
    ("dataComplete", "outF", "checkMaterial", "in"),
    ("checkMaterial", "out", "kitComplete", "in"),
    ("kitComplete", "outT", "splitParallel", "in"),
    ("kitComplete", "outF", "shortage", "in"),
    ("shortage", "out", "checkMaterial", "in"),
    ("splitParallel", "out", "framePrep", "in"),
    ("splitParallel", "outCopy", "modulePrep", "in"),
    ("framePrep", "out", "painting", "in"),
    ("painting", "out", "joinAssembly", "in1"),
    ("modulePrep", "out", "joinAssembly", "in2"),
    ("joinAssembly", "out", "finalAssembly", "in"),
    ("finalAssembly", "out", "electrical", "in"),
    ("electrical", "out", "software", "in"),
    ("software", "out", "fat", "in"),
    ("fat", "out", "fatPassed", "in"),
    ("fatPassed", "outT", "rwWiring", "in"),
    ("fatPassed", "outF", "shipment", "in"),
    ("rwWiring", "outT", "reworkWiring", "in"),
    ("rwWiring", "outF", "rwMechanical", "in"),
    ("rwMechanical", "outT", "reworkMechanical", "in"),
    ("rwMechanical", "outF", "rwSoftware", "in"),
    ("rwSoftware", "outT", "reworkSoftware", "in"),
    ("rwSoftware", "outF", "rwLeaks", "in"),
    ("rwLeaks", "outT", "reworkLeaks", "in"),
    ("rwLeaks", "outF", "reworkDocs", "in"),
    ("reworkWiring", "out", "fat", "in"),
    ("reworkMechanical", "out", "fat", "in"),
    ("reworkSoftware", "out", "fat", "in"),
    ("reworkLeaks", "out", "fat", "in"),
    ("reworkDocs", "out", "fat", "in"),
    ("shipment", "out", "packagingOk", "in"),
    ("packagingOk", "outT", "shipment", "in"),
    ("packagingOk", "outF", "shipped", "in"),
]

# Fallback used by --sequential: the two branches are walked one after the other
# instead of forked and joined. Same work content and same resource load, but the
# order waits for the modules instead of overlapping with them.
SKELETON_ALP = os.path.join(TARGET_DIR, "TelaiotechProject.alp")
END_DATE_MS = START_DATE_MS + int(HORIZON_H * 3600000)
ID_BASE = 1796312620000

# The skeleton was created without any Process Modeling Library block, so it
# declares only the markup descriptors. A model that *contains* PML blocks must
# also declare the PML library, otherwise AnyLogic reports "Missing dependency:
# com.anylogic.libraries.processmodeling", every block field (orderRelease,
# maintenanceCycles, ...) fails to resolve, and the model does not compile.
#
# Version 8.0.5 is what the library itself declares in its own library.xml
# (plugins\com.anylogic.process_modeling_library_8.9.10.*\lib\
# ProcessModelingLibrary.jar) and what the donor - which round-tripped through
# the IDE - carries, so it is the value AnyLogic expects to read here.
PML_LIBRARY_REF = (
    "\t<RequiredLibraryReference>\n"
    "\t\t<LibraryName><![CDATA[com.anylogic.libraries.processmodeling]]>"
    "</LibraryName>\n"
    "\t\t<VersionMajor>8</VersionMajor>\n"
    "\t\t<VersionMinor>0</VersionMinor>\n"
    "\t\t<VersionBuild>5</VersionBuild>\n"
    "    </RequiredLibraryReference>"
)


def build_model(sequential=False):
    """Return the text of the finished `.alp`."""
    donor = read_text(DONOR_ALP)
    blocks = donor_blocks(donor)
    extras = donor_events(donor)
    text = read_text(SKELETON_ALP)

    ids = Ids(ID_BASE)
    m = Model(ids)

    # --- parameters: every number of the case, editable in one place
    for i, (name, jtype, default, _note) in enumerate(PARAMS):
        m.variables.append(VAR_TEMPLATE.format(
            id=ids(), name=name, x=-200, y=30 + 46 * i,
            jtype=jtype, default=default, eid=ids()))

    # --- the R5 working calendar, cloned from the donor (Mon-Fri, 08-12 / 13-17)
    sched = reidentify(extras["workShift"], ids)
    sched = move_to(sched, 60, 300)
    m.schedules.append(sched)

    # --- weekly KPI probe (also the runtime evidence that the model is alive)
    ev = reidentify(extras["weeklyTick"], ids)
    ev = rename_first(ev, "weeklyTick", "kpiProbe")
    ev = move_to(ev, 400, 300)
    ev = set_code_unit(ev, "Timeout", "168")
    ev = set_code_unit(ev, "RecurrenceCode", "168")
    ev = set_cdata_text(ev, "Action", KPI_ACTION)
    m.events.append(ev)

    # --- the two Downtime blocks of the painting booth (spec s.6, A10, A11)
    #
    # Composed from the descriptor rather than cloned: the donor's Downtime
    # blocks carry an `onTerminate` parameter that the 8.9.10 class does not
    # declare, so they are not a trustworthy template for this element.
    m.blocks.append(composed_block("Downtime", "maintenanceCycles", 300, 620,
                                   MAINTENANCE_DOWNTIME, ids))
    m.blocks.append(composed_block("Downtime", "failureRepair", 520, 620,
                                   FAILURE_DOWNTIME, ids))

    # --- resources
    for i, (name, cap, shift, downtime, _note) in enumerate(POOLS):
        x, y = 60 + 170 * (i % 4), 700 + 110 * (i // 4)
        m.add_block(build_pool(name, cap, shift, downtime,
                               blocks["boothPool"], ids, x, y),
                    name, "ResourcePool", x, y)

    # --- order release and shipment
    src = reidentify(blocks["source1"], ids)
    src = rename_first(src, "source1", "orderRelease")
    src = move_to(src, 60, 80)
    src = set_params(src, {
        "arrivalType": code_value("self.INTERARRIVAL_TIME"),
        "interarrivalTime": code_unit_value("exponential( interarrivalRate )"),
        "onExit": code_value(SOURCE_ON_EXIT),
    })
    m.add_block(src, "orderRelease", "Source", 60, 80)

    snk = reidentify(blocks["sink1"], ids)
    snk = rename_first(snk, "sink1", "shipped")
    snk = move_to(snk, 1460, 440)
    snk = set_params(snk, {"onEnter": code_value(SINK_ON_ENTER)})
    m.add_block(snk, "shipped", "Sink", 1460, 440)

    # --- the seventeen production stages
    for name, pool, delay, x, y, policy, _note in SERVICES:
        hook = "boothCycles = boothCycles + 1;" if name == "painting" else None
        m.add_block(build_service(name, pool, delay, x, y, policy,
                                  blocks["servicePause"], ids, on_exit=hook),
                    name, "Service", x, y)

    # --- the eight decision points
    for name, cond, x, y, _note in SELECTS:
        m.add_block(build_select(name, cond, x, y, blocks["routeRework"], ids),
                    name, "SelectOutput", x, y)

    # --- fork and AND-join (the only two blocks with no donor on this machine)
    if not sequential:
        m.add_block(composed_block("Split", "splitParallel", 760, 80,
                                   {"numberOfCopies": code_value("1")}, ids),
                    "splitParallel", "Split", 760, 80)
        m.add_block(composed_block("Combine", "joinAssembly", 1180, 100,
                                   {"combineMode": code_value("self.ENTITY1")}, ids),
                    "joinAssembly", "Combine", 1180, 100)

    routes = ROUTES_SEQUENTIAL if sequential else ROUTES_PARALLEL
    injection = (
        "\n<Variables>\n" + "\n".join(m.variables) + "\n</Variables>\n"
        "<Connectors>\n" + m.connectors(routes, MODEL_PACKAGE) + "\n</Connectors>\n"
        "<Events>\n" + "\n".join(m.events) + "\n</Events>\n"
        "<Schedules>\n" + "\n".join(m.schedules) + "\n</Schedules>\n"
        "<EmbeddedObjects>\n" + "\n".join(m.blocks) + "\n</EmbeddedObjects>\n")

    out = re.sub(r"<CurrentLevel>\d+</CurrentLevel>",
                 lambda mo: mo.group(0) + injection, text, count=1)
    if injection not in out:
        raise SystemExit("could not find the injection point in the skeleton")

    # --- model settings (spec s.1, s.8 E1)
    out = out.replace("<ModelTimeUnit><![CDATA[Minute]]></ModelTimeUnit>",
                      "<ModelTimeUnit><![CDATA[Hour]]></ModelTimeUnit>")
    out = out.replace("TelaiotechProject", MODEL_NAME)
    out = out.replace("telaiotechproject", MODEL_PACKAGE)
    out = out.replace("<![CDATA[Never]]>", "<![CDATA[Stop at specified time]]>")
    out = out.replace("<FinalTime><![CDATA[100.0]]></FinalTime>",
                      "<FinalTime><![CDATA[%s]]></FinalTime>" % HORIZON_H)
    out = out.replace("<InitialDate><![CDATA[1796256000000]]></InitialDate>",
                      "<InitialDate><![CDATA[%d]]></InitialDate>" % START_DATE_MS)
    out = out.replace("<FinalDate><![CDATA[1798934400000]]></FinalDate>",
                      "<FinalDate><![CDATA[%d]]></FinalDate>" % END_DATE_MS)
    out = out.replace("realTimeScaled", "virtualTime")
    out = re.sub(r"<SeedValue>\d+</SeedValue>",
                 "<SeedValue>%d</SeedValue>" % SEED, out)

    # --- declare the Process Modeling Library (see PML_LIBRARY_REF)
    out, decls = re.subn(
        r"(<RequiredLibraryReference>\s*<LibraryName><!\[CDATA\["
        r"com\.anylogic\.libraries\.modules\.markup_descriptors\]\]></LibraryName>"
        r".*?</RequiredLibraryReference>)",
        lambda mo: mo.group(1) + "\n" + PML_LIBRARY_REF,
        out, count=1, flags=re.S)
    if decls != 1:
        raise SystemExit("could not find the markup-descriptor library "
                         "reference in the skeleton")
    return out


# Fallback used by --sequential: the two branches are walked one after the other
# instead of being forked and joined. Same work content and same resource load,
# but the order waits for the modules instead of overlapping with them.
ROUTES_SEQUENTIAL = [
    r for r in ROUTES_PARALLEL
    if r[0] not in ("splitParallel", "joinAssembly")
    and r[2] not in ("splitParallel", "joinAssembly")
] + [
    ("kitComplete", "outT", "framePrep", "in"),
    ("framePrep", "out", "painting", "in"),
    ("painting", "out", "modulePrep", "in"),
    ("modulePrep", "out", "finalAssembly", "in"),
]


# ---------------------------------------------------------------------------
# 5. Structural gate - every check that can be made without running AnyLogic
# ---------------------------------------------------------------------------


def validate(text, sequential=False):
    problems = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return ["XML does not parse: %s" % exc]

    main = root.find("./Model/ActiveObjectClasses/ActiveObjectClass")
    if main is None:
        return ["no active object class"]
    main_id = (main.findtext("Id") or "").strip()

    ids = [(e.text or "").strip() for e in root.iter("Id")]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        problems.append("duplicate ids: %s" % ", ".join(dupes[:10]))

    blocks = main.findall("./EmbeddedObjects/EmbeddedObject")
    # read the descriptor once per class, not once per block
    class_names = {(b.find("./ActiveObjectClass/ClassName").text or "").strip()
                   for b in blocks}
    declared_of = {c: descriptor_parameters(c) for c in class_names}
    ports_of = {c: descriptor_ports(c) for c in class_names}
    names = []
    for b in blocks:
        names.append((b.findtext("Name") or "").strip())
    dup_names = sorted({n for n in names if names.count(n) > 1})
    if dup_names:
        problems.append("duplicate block names: %s" % ", ".join(dup_names))

    # every parameter a block carries must be declared by its class
    #
    # The *order* is deliberately not enforced: the Downtime and SelectOutput
    # blocks in the donor carry their parameters in an order that differs from
    # the descriptor yet load and run (the donor round-tripped through the IDE),
    # so position is not a contract the library enforces. What is enforced is
    # that no block names a parameter its class does not declare - that is what
    # silently rebounds a parameter list.
    for b in blocks:
        block_name = (b.findtext("Name") or "?").strip()
        cls = (b.find("./ActiveObjectClass/ClassName").text or "").strip()
        declared = declared_of[cls]
        got = [(p.findtext("Name") or "").strip()
               for p in b.findall("./Parameters/Parameter")]
        for g in got:
            if g not in declared:
                problems.append("%s: parameter %r is not declared by %s"
                                % (block_name, g, cls))
                break
        dup_params = sorted({g for g in got if got.count(g) > 1})
        if dup_params:
            problems.append("%s: duplicated parameters %s"
                            % (block_name, ", ".join(dup_params)))

    # a hook parameter ("on*") receives an *action*: statements, not a condition
    #
    # AnyLogic copies such a value into a method body. The second compile wrote
    # `(boothMaintenances = boothMaintenances + 1) > 0` there, which ECJ parses
    # as an assignment statement and then rejects on the `>`:
    #   The left-hand side of an assignment must be a variable
    #   Syntax error on token ">", invalid AssignmentOperator
    # A Java expression statement must be an assignment, an increment or a call,
    # so a statement list always ends with `;` or with the `}` of a block.
    for b in blocks:
        block_name = (b.findtext("Name") or "?").strip()
        for p in b.findall("./Parameters/Parameter"):
            name = (p.findtext("Name") or "").strip()
            code = p.find("./Value/Code")
            value = (code.text or "").strip() if code is not None else ""
            if not value or not name.startswith("on"):
                continue
            if not value.endswith((";", "}")):
                problems.append("%s: action parameter %r is not a statement "
                                "list: %r" % (block_name, name, value[:60]))

    # every Service must suspend at the end of the shift and re-seize a free unit
    #
    # This is what makes the shift in spec s.1.1 a capacity constraint. The first
    # E1 run omitted it on 12 of the 13 stages: the delay kept running after the
    # crew went home, so `electrical` (4 people, 44 h per machine, 222 % load in
    # the benchmark) reported 66 % occupancy, its queue never grew, and the plant
    # shipped 232 machines/year through a stage that can do 185. Only `painting`
    # carried the flag, and it was also the only stage that behaved as specified.
    for b in blocks:
        cls = (b.find("./ActiveObjectClass/ClassName").text or "").strip()
        if cls != "Service":
            continue
        block_name = (b.findtext("Name") or "?").strip()
        params = {(p.findtext("Name") or "").strip(): p
                  for p in b.findall("./Parameters/Parameter")}

        def param_code(pname):
            p = params.get(pname)
            if p is None:
                return ""
            code = p.find("./Value/Code")
            return (code.text or "").strip() if code is not None else ""

        if param_code("suspendResumeEntities") != "true":
            problems.append("%s: Service does not suspend at shift end, so the "
                            "shift does not constrain its capacity" % block_name)
        if not param_code("taskPreemptionPolicy"):
            problems.append("%s: Service has no task preemption policy, so a "
                            "suspended task cannot re-seize a unit" % block_name)

    # every library a block comes from must be declared as a required library
    #
    # This is the check that the first build was missing: the skeleton declared
    # only the markup descriptors, the PML blocks were written anyway, and
    # AnyLogic failed with "Missing dependency: com.anylogic.libraries.
    # processmodeling" plus one unresolved symbol per block field.
    declared_libs = {(e.findtext("LibraryName") or "").strip()
                     for e in root.findall("./Model/RequiredLibraryReference")}
    used_libs = {(b.findtext("./ActiveObjectClass/PackageName") or "").strip()
                 for b in blocks} - {""}
    for lib in sorted(used_libs - declared_libs):
        problems.append("%s is used by the blocks but not declared in "
                        "RequiredLibraryReference" % lib)

    # every connector must land on a declared port of a declared block
    by_name = {}
    for b in blocks:
        by_name[(b.findtext("Name") or "").strip()] = \
            (b.find("./ActiveObjectClass/ClassName").text or "").strip()
    for c in main.findall("./Connectors/Connector"):
        for side in ("Source", "Target"):
            ref = c.find("./%sEmbeddedObjectReference" % side)
            item = (ref.findtext("ItemName") or "").strip() if ref is not None else ""
            port_ref = c.find("./%sConnectableItemReference" % side)
            port = (port_ref.findtext("ItemName") or "").strip() if port_ref is not None else ""
            if item not in by_name:
                problems.append("connector %s: block %r not found"
                                % (c.findtext("Name"), item))
                continue
            if port not in ports_of[by_name[item]]:
                problems.append("connector %s: %s has no port %r"
                                % (c.findtext("Name"), by_name[item], port))

    if sequential:
        if "splitParallel" in by_name or "joinAssembly" in by_name:
            problems.append("sequential build still contains a fork/join block")
    else:
        for required in ("splitParallel", "joinAssembly"):
            if required not in by_name:
                problems.append("missing block %r" % required)

    # experiment target and horizon
    exp = root.find("./Model/Experiments/SimulationExperiment")
    if exp is None:
        problems.append("no simulation experiment")
    else:
        if (exp.get("ActiveObjectClassId") or "") != main_id:
            problems.append("experiment does not target the root class")
        stop = exp.findtext("./ModelTimeProperties/StopOption") or ""
        if "specified time" not in stop:
            problems.append("experiment StopOption is %r" % stop)
        final = exp.findtext("./ModelTimeProperties/FinalTime") or ""
        if abs(float(final) - HORIZON_H) > 1e-6:
            problems.append("experiment horizon is %s h" % final)
        if (exp.findtext("./RandomNumberGenerationType") or "") != "fixedSeed":
            problems.append("experiment is not using a fixed seed")
    return problems


# ---------------------------------------------------------------------------
# 6. Command line
# ---------------------------------------------------------------------------


def describe(text):
    root = ET.fromstring(text)
    main_cls = root.find("./Model/ActiveObjectClasses/ActiveObjectClass")
    blocks = main_cls.findall("./EmbeddedObjects/EmbeddedObject")
    kinds = {}
    for b in blocks:
        kind = (b.find("./ActiveObjectClass/ClassName").text or "").strip()
        kinds[kind] = kinds.get(kind, 0) + 1
    print("model      : %s (time unit %s)"
          % (MODEL_NAME, root.findtext("./Model/ModelTimeUnit")))
    print("blocks     : %d -> %s"
          % (len(blocks), ", ".join("%s x%d" % kv for kv in sorted(kinds.items()))))
    print("connectors : %d"
          % len(main_cls.findall("./Connectors/Connector")))
    print("parameters : %d   resources: %d   stages: %d"
          % (len(PARAMS), len(POOLS), len(SERVICES)))
    print("horizon    : %s h from %s, seed %s"
          % (root.findtext("./Model/Experiments/SimulationExperiment"
                           "/ModelTimeProperties/FinalTime"),
             root.findtext("./Model/Experiments/SimulationExperiment"
                           "/ModelTimeProperties/InitialDate"),
             root.findtext("./Model/Experiments/SimulationExperiment/SeedValue")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="build in memory, validate, write nothing")
    parser.add_argument("--sequential", action="store_true",
                        help="walk the two sub-assembly branches in series "
                             "instead of forking and joining them")
    args = parser.parse_args(argv)

    text = build_model(sequential=args.sequential)
    describe(text)
    problems = validate(text, sequential=args.sequential)
    if problems:
        print("\nGATE: FAIL")
        for p in problems:
            print("  - %s" % p)
        return 2
    print("\nGATE: PASS - well formed, ids and names unique, every block's "
          "parameter list follows the library declaration, every connector "
          "resolves to a declared port, experiment targets the root class")
    if args.check:
        print("(--check: nothing written)")
        return 0
    if os.path.exists(TARGET_ALP):
        shutil.copy2(TARGET_ALP, TARGET_ALP + ".bak")
        print("backup     : %s.bak" % TARGET_ALP)
    write_text(TARGET_ALP, text)
    print("written    : %s (%d bytes)" % (TARGET_ALP, os.path.getsize(TARGET_ALP)))
    return 0


def build_select(name, condition, x, y, template, ids):
    raw = reidentify(template, ids)
    raw = rename_first(raw, "routeRework", name)
    raw = move_to(raw, x, y)
    values = {
        "conditionIsProbabilistic": code_value("false"),
        "condition": code_value(condition),
        "choiceIsVolatile": code_value("true"),
    }
    return set_params(raw, values)


if __name__ == "__main__":
    sys.exit(main())

