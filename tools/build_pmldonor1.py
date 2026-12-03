"""Assemble ``templates/PmlDonor1/PmlDonor1.alp`` from real AnyLogic-authored donors.

Stage 2C of ``knowledge/DONOR_ACQUISITION_GUIDE.md``. The donor model is *cloned*, not
invented: every ``<EmbeddedObject>``, ``<Schedule>`` and ``<Connector>`` written here is
copied out of a file AnyLogic itself wrote, and only the values the guide asks for are
substituted.

Donors (all AnyLogic-authored, verified 2026-12-03):

======================  ==========================================================
markup                  source
======================  ==========================================================
``Source``              ``Downloads/Exercise1_class.alp`` -> ``OrderArrival``
``Queue``               ``templates/smallfactory/smallfactory.alp`` -> ``queuebodies``
``Sink``                ``Downloads/Exercise1_class.alp`` -> ``Good`` / ``Scrap``
``ResourcePool``        ``Downloads/Exercise1_class.alp`` -> ``Assembler``
``Service``             ``Downloads/Exercise1_class.alp`` -> ``Assembly``
``SelectOutput``        ``Downloads/Exercise1_class.alp`` -> ``TestOK``
``<Schedules>``         ``Downloads/Exercise1_class.alp``
``<Connector>``         ``Downloads/Exercise1_class.alp``
``Downtime``            ``examples/basicmodels/Maintenance of a Coffee Machine.alp``
``<Events>``/``<Event>`` ``examples/models/Airline Fleet.alp`` -> ``purchase``
======================  ==========================================================

Both ``Downtime`` and ``<Event>`` were believed missing from this machine (an earlier
revision of this file refused to write them). That was wrong, and the correction is
worth recording because it unblocked the last two gates:

* A ``Downtime`` block is an ordinary ``<EmbeddedObject>`` whose ``<ClassName>`` is
  ``Downtime``. ``<Downtime`` never appears as a tag, which is why every earlier scan
  came back empty. The installed examples plugin alone carries 24 models that mention
  Downtime and two that instantiate it (``Maintenance of a Coffee Machine``,
  ``Station and Crane Maintenance``).
* An ``<Event>`` does carry a populated ``<Properties>`` body. 284 events across the
  examples plugin, 106 of them cyclic, serialize ``TriggerType``/``Mode`` as attributes
  and ``Timeout``/``Rate``/``OccurrenceAtTime``/``OccurrenceDate``/``OccurrenceTime``/
  ``RecurrenceCode``/``Condition`` as children. 26 of those cyclic events are
  ``OccurrenceAtTime=false`` - the "first occurrence at model time" form the weekly tick
  needs - so that value is donor-attested too, not guessed.
* ``<GenericParameterSubstitute>``'s ``ItemName 1412336243196`` is a library constant:
  it is byte-identical in the coffee model and in ``Station and Crane Maintenance``,
  so it is cloned verbatim instead of being replaced with an invented id.
* ``Downtime`` defaults come from ``library.xml``: ``activityType`` =
  ``self.ACTIVITY_MAINTENANCE``, ``triggerType`` = ``self.TRIGGER_CYCLIC``,
  ``taskType`` = ``self.TASK_DELAY``, ``customFirstOccurrence`` = false. The maintenance
  block therefore leaves ``activityType`` alone; only the repair block writes
  ``self.ACTIVITY_FAILURE``. Because ``customFirstOccurrence`` disables the trigger when
  no "to first occurrence" value accompanies it, every donor first-occurrence value and
  the flag itself are cleared, otherwise the block would never fire.

Element parameter names and enum constants are **not** guessed: they come from
``ProcessModelingLibrary.jar -> library.xml`` (``<ActiveObjectClass>/<Variables>`` with
``Class="Parameter"``), dumped with ``_e_params.py``. Notable corrections against the
guide's prose, both ``Verified from the library declaration``:

* ResourcePool "By availability schedule" is ``self.CAPACITY_SCHEDULE_ON_OFF`` and the
  field is ``capacityScheduleOnOff`` - not ``AVAILABILITY_SCHEDULE``.
* ``SelectOutput.conditionIsProbabilistic`` defaults to **true**, so it must be written
  explicitly as ``false``; ``choiceIsVolatile`` defaults to ``false`` and is written
  ``true``.
* Experiment "As fast as possible" is the ``virtualTime`` literal of
  ``ExecutionModeEnum`` (its only other value is ``realTimeScaled``). The string
  ``asFastAsPossible`` occurs in none of the 910 installed jars.
* An on/off schedule's value type is ``onOff``, **not** ``boolean``.
  ``schedule/ValueTypeEnum`` declares exactly ``double_``, ``integer`` and
  ``onOff``; an earlier build wrote ``boolean`` and AnyLogic refused to load the
  model with ``No enum constant ...ValueTypeEnum.boolean``. Graphical-element
  enums have no ``library.xml``, so the class files are the only oracle - which
  is why the gates below check literals against constants instead of against the
  builder's own intent (the gate that "passed" that bug asserted ``boolean``).

Deliberately **not** written: nothing of the guide's inventory is missing any more.
The eight blocks of guide section 10 plus the two downtimes and the weekly tick are
all emitted below, every one of them cloned from a donor that AnyLogic wrote.

Usage:
    python tools/build_pmldonor1.py [--check]

``--check`` validates the existing file without rewriting it.
"""

from __future__ import annotations

import io
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "templates", "PmlDonor1", "PmlDonor1.alp")
EX1 = r"C:\Users\ShkoupPc\Downloads\Exercise1_class.alp"
SF = os.path.join(ROOT, "templates", "smallfactory", "smallfactory.alp")

# The examples plugin that ships with the installation: hundreds of models AnyLogic
# itself wrote. It is the only oracle on this machine for a ``Downtime`` instance and
# for a populated ``<Event>``.
EXAMPLES = (r"C:\ProgramData\AnyLogic 8.9 Personal Learning Edition\eclipse\plugins"
            r"\com.anylogic.examples_8.9.10.202609231424")
COFFEE = os.path.join(EXAMPLES, "basicmodels", "Maintenance of a Coffee Machine",
                      "Maintenance of a Coffee Machine.alp")
AIRLINE = os.path.join(EXAMPLES, "models", "Airline Fleet", "Airline Fleet.alp")

PML = "com.anylogic.libraries.processmodeling"

# Monday 2026-11-30 00:00 - guide section 15.5: the schedule is Mon-Fri, so the run
# has to start on a Monday.
INITIAL_DATE_MS = 1795996800000
FINAL_TIME_H = "720.0"

# ``com.anylogic.objectmodel.jar`` ->
# ``com/anylogic/objectmodel/elements/graphical/schedule/ValueTypeEnum.class``
# in AnyLogic 8.9.10. This list is confirmed complete: there is no ``boolean``.
VALUE_TYPE_CONSTANTS = ("double_", "integer", "onOff")

# Enum fields the cloned <Schedule> carries. Each literal was confirmed present in
# the matching ``.../graphical/schedule/*Enum.class``; only ValueTypeEnum above was
# enumerated in full, so these are allowlists of verified values, not claims of
# exhaustiveness. ``Defines`` and ``ValueType`` have their own gates below.
SCHEDULE_ENUM_ALLOWLIST = {
    "RepresentationType": ("week",),
    "FirstDayOfWeek": ("monday",),
    "SnapToMode": ("START_TIME",),
    "TimeUnitsInterval": ("hours",),
}

# An element whose entire body is an identifier: the shape of an enum literal.
BARE_LITERAL = re.compile(r"<([A-Za-z0-9_]+)>([A-Za-z_][A-Za-z0-9_]{2,})</\1>")

# Guide section 5 and 9 values, in hours (the model time unit).
MAINTENANCE_CYCLES = "uniform_discr(1, 3)"
MAINTENANCE_DURATION_H = "0.5"
FAILURE_INTERVAL_H = "2190"   # three 730-hour months - assumption A11
FAILURE_DURATION_H = "2"
TICK_RECURRENCE_H = "168"
TICK_FIRST_OCCURRENCE_H = "0"
TICK_ACTION = 'traceln("week " + time());'

# Values that must not survive the clone, because they point at donor elements that do
# not exist here: the coffee model animates its downtime tasks through these hooks.
DOWNTIME_CLEARED = ("totalTimeToFirstOccurrence", "workingTimeToFirstOccurrence",
                    "cyclesToFirstOccurrence", "distanceToFirstOccurrence",
                    "customFirstOccurrence", "onStart", "onFinish")


class BuildError(Exception):
    """A donor did not contain markup this builder depends on."""


def read(path):
    if not os.path.isfile(path):
        raise BuildError("donor not found: %s" % path)
    return io.open(path, encoding="utf-8").read()


def donor_blocks(text):
    """Every ``<EmbeddedObject>`` of a donor file as (name, class, raw markup)."""
    found = []
    for match in re.finditer(r"<EmbeddedObject>.*?</EmbeddedObject>", text, re.S):
        raw = match.group(0)
        name = re.search(r"<Name><!\[CDATA\[(.*?)\]\]></Name>", raw)
        klass = re.search(r"<ClassName><!\[CDATA\[(.*?)\]\]></ClassName>", raw)
        found.append((name.group(1) if name else None,
                      klass.group(1) if klass else None,
                      raw))
    return found


def pick(blocks, name, klass):
    for got_name, got_class, raw in blocks:
        if got_name == name and got_class == klass:
            return raw
    raise BuildError("donor block %r of class %r not found" % (name, klass))


class Ids:
    """Monotonic id allocator inside the skeleton's own id range."""

    def __init__(self, start=1796294306000):
        self.value = start

    def next(self):
        self.value += 1
        return str(self.value)


def renumber(raw, ids):
    """Give every ``<Id>`` in a cloned fragment a fresh unique value."""
    return re.sub(r"<Id>\d+</Id>", lambda m: "<Id>%s</Id>" % ids.next(), raw)


def retag(raw, ids, name, x, y):
    raw = renumber(raw, ids)
    raw = re.sub(r"<Name><!\[CDATA\[.*?\]\]></Name>",
                 "<Name><![CDATA[%s]]></Name>" % name, raw, count=1)
    raw = re.sub(r"<X>-?\d+</X>", "<X>%d</X>" % x, raw, count=1)
    raw = re.sub(r"<Y>-?\d+</Y>", "<Y>%d</Y>" % y, raw, count=1)
    return raw


def _parameter(block, name):
    pattern = r"<Parameter>\s*<Name><!\[CDATA\[%s\]\]></Name>(.*?)</Parameter>" % re.escape(name)
    match = re.search(pattern, block, re.S)
    if match is None:
        raise BuildError("parameter %r not present in block" % name)
    return match, pattern


def set_value(block, name, code, unit=None, value_class=None):
    """Set a parameter to ``code``; keeps the donor's ``<Value>`` shape when it has one.

    A value that carries a ``<Unit>`` must be serialized as ``Class="CodeUnitValue"`` -
    AnyLogic distinguishes the two classes, and a ``CodeValue`` with a stray ``<Unit>``
    child is the kind of near-miss that loads in the parser but not in the model. So the
    class is derived from whether a unit was asked for unless the caller overrides it.
    """
    if value_class is None:
        value_class = "CodeUnitValue" if unit is not None else "CodeValue"
    match, _ = _parameter(block, name)
    body = match.group(1)
    if "<Value" in body:
        new_body = re.sub(r"<Code>.*?</Code>",
                          lambda m: "<Code><![CDATA[%s]]></Code>" % code,
                          body, count=1, flags=re.S)
        if unit is not None:
            if re.search(r"<Unit Class=\"TimeUnits\">", new_body):
                new_body = re.sub(r'(<Unit Class="TimeUnits"><!\[CDATA\[)[^\]]*(\]\]></Unit>)',
                                  lambda m: m.group(1) + unit + m.group(2),
                                  new_body, count=1)
            else:
                new_body = re.sub(r'<Value Class="CodeValue">',
                                  '<Value Class="CodeUnitValue">', new_body, count=1)
                new_body = new_body.replace(
                    "</Code>", "</Code><Unit Class=\"TimeUnits\"><![CDATA[%s]]></Unit>" % unit, 1)
    else:
        value = '<Value Class="%s"><Code><![CDATA[%s]]></Code>' % (value_class, code)
        if unit is not None:
            value += '<Unit Class="TimeUnits"><![CDATA[%s]]></Unit>' % unit
        value += "</Value>"
        new_body = body.rstrip() + value
    return block[:match.start(1)] + new_body + block[match.end(1):]


def clear_value(block, name):
    """Drop a donor ``<Value>`` so the library default applies again."""
    match, _ = _parameter(block, name)
    replacement = "<Parameter><Name><![CDATA[%s]]></Name></Parameter>" % name
    return block[:match.start()] + replacement + block[match.end():]


# ---------------------------------------------------------------------------
# the block inventory the guide asks for
# ---------------------------------------------------------------------------

# name, donor name, donor class, position
BLOCKS = [
    ("source1",        "OrderArrival",   "Source",       (60, 100)),
    ("queue1",         "queuebodies",    "Queue",        (200, 100)),
    ("serviceDefault", "Assembly",       "Service",      (340, 100)),
    ("servicePause",   "Assembly",       "Service",      (500, 100)),
    ("routeRework",    "TestOK",         "SelectOutput", (650, 100)),
    ("sink1",          "Good",           "Sink",         (790, 40)),
    ("sink2",          "Scrap",          "Sink",         (790, 160)),
    ("boothPool",      "Assembler",      "ResourcePool", (420, 250)),
    # guide 5a/5b: the two Downtime blocks the pool points at. Donor: the coffee machine
    # example, which is the only AnyLogic-authored model here that instantiates both a
    # maintenance and a failure/repair Downtime.
    ("maintenanceCycles", "removingCoffeeGrounds", "Downtime", (420, 340)),
    ("failureRepair",     "filterBreakage",        "Downtime", (420, 430)),
]

# The two Downtime blocks of guide section 5, in pool-reference order.
DOWNTIME_BLOCKS = ("maintenanceCycles", "failureRepair")

# The six connectors of guide section 10 step 4, as (from, fromPort, to, toPort).
CONNECTORS = [
    ("source1", "out", "queue1", "in"),
    ("queue1", "out", "serviceDefault", "in"),
    ("serviceDefault", "out", "servicePause", "in"),
    ("servicePause", "out", "routeRework", "in"),
    ("routeRework", "outT", "sink1", "in"),
    ("routeRework", "outF", "sink2", "in"),
]

# Availability schedule: Monday to Friday, 08:00-12:00 and 13:00-17:00, in the
# millisecond-of-week encoding the donor uses (day offset + ms into the day).
DAY_MS = 86400000
WORKING_INTERVALS = [(8 * 3600000, 12 * 3600000), (13 * 3600000, 17 * 3600000)]
WORKING_DAYS = [0, 1, 2, 3, 4]  # 0 = Monday, because FirstDayOfWeek is monday


# ---------------------------------------------------------------------------
# schedule and connectors
# ---------------------------------------------------------------------------

def build_schedule(ex1_text, ids):
    """Clone the donor ``<Schedule>`` and turn it into the Mon-Fri availability shift."""
    holder = re.search(r"<Schedules>.*?</Schedules>", ex1_text, re.S)
    if holder is None:
        raise BuildError("donor has no <Schedules> element")
    single = re.search(r"<Schedule>.*?</Schedule>", holder.group(0), re.S)
    if single is None:
        raise BuildError("donor <Schedules> holds no <Schedule>")

    raw = retag(single.group(0), ids, "workShift", 100, 300)
    swaps = [
        ("<Defines>CAPACITY_SCHEDULE</Defines>", "<Defines>AVAILABILITY_SCHEDULE</Defines>"),
        # on/off is ValueTypeEnum.onOff; "boolean" is not a constant of that enum
        ("<ValueType>integer</ValueType>", "<ValueType>onOff</ValueType>"),
        ("<DefaultValue>0</DefaultValue>", "<DefaultValue>false</DefaultValue>"),
    ]
    for old, new in swaps:
        if old not in raw:
            raise BuildError("donor schedule lacks %r" % old)
        raw = raw.replace(old, new)

    intervals = []
    for day in WORKING_DAYS:
        for start, end in WORKING_INTERVALS:
            intervals.append(
                "<Interval><Start>%d</Start><End>%d</End><Value>true</Value></Interval>"
                % (day * DAY_MS + start, day * DAY_MS + end))
    raw, count = re.subn(r"<Intervals>.*?</Intervals>",
                         "<Intervals>%s</Intervals>" % "".join(intervals),
                         raw, count=1, flags=re.S)
    if count != 1:
        raise BuildError("donor schedule has no <Intervals>")
    return "<Schedules>\n%s\n</Schedules>" % raw


def set_code_unit(raw, tag, code, unit):
    """Rewrite a ``<tag Class="CodeUnitValue">`` child of an event's ``<Properties>``."""
    block = ('<%s Class="CodeUnitValue"><Code><![CDATA[%s]]></Code>'
             '<Unit Class="TimeUnits"><![CDATA[%s]]></Unit></%s>' % (tag, code, unit, tag))
    new, count = re.subn(r"<%s Class=\"CodeUnitValue\">.*?</%s>" % (tag, tag),
                         block, raw, count=1, flags=re.S)
    if count != 1:
        raise BuildError("event has no <%s Class=\"CodeUnitValue\">" % tag)
    return new


def airline_event(text, name="purchase"):
    """The donor ``<Event>`` called ``name`` from the Airline Fleet model, verbatim."""
    for match in re.finditer(r"<Event>.*?</Event>", text, re.S):
        if "<Name><![CDATA[%s]]></Name>" % name in match.group(0):
            return match.group(0)
    raise BuildError("donor has no <Event> named %r" % name)


def build_events(airline_text, ids):
    """Clone the donor ``<Event>`` (cyclic, first occurrence at model time) for weeklyTick.

    The donor is ``Airline Fleet.alp`` -> ``purchase``: ``TriggerType="timeout"``,
    ``Mode="cyclic"``, ``OccurrenceAtTime=false``, ``OccurrenceTime`` = 0. Only the
    values the guide fixes are substituted - recurrence 1 MONTH -> 168 HOUR, first
    occurrence 0 MINUTE -> 0 HOUR, and the occurrence date, which is inert under
    ``OccurrenceAtTime=false`` but is set to the model's start date so nothing stale
    survives. ``Timeout`` and ``Rate`` are inert for a cyclic timeout trigger (every
    donor keeps its own leftovers there), so they stay exactly as AnyLogic wrote them.
    """
    raw = retag(airline_event(airline_text), ids, "weeklyTick", 100, 400)
    raw = set_code_unit(raw, "OccurrenceTime", TICK_FIRST_OCCURRENCE_H, "HOUR")
    raw = set_code_unit(raw, "RecurrenceCode", TICK_RECURRENCE_H, "HOUR")
    raw, count = re.subn(r"<OccurrenceDate>\d+</OccurrenceDate>",
                         "<OccurrenceDate>%d</OccurrenceDate>" % INITIAL_DATE_MS,
                         raw, count=1, flags=re.S)
    if count != 1:
        raise BuildError("donor <Event> has no <OccurrenceDate>")
    raw, count = re.subn(r"<Action>.*?</Action>",
                         "<Action><![CDATA[%s]]></Action>" % TICK_ACTION,
                         raw, count=1, flags=re.S)
    if count != 1:
        raise BuildError("donor <Event> has no <Action>")
    if "<OccurrenceAtTime>false</OccurrenceAtTime>" not in raw:
        raise BuildError("donor <Event> is not in OccurrenceAtTime=false form")
    return "<Events>\n%s\n</Events>" % raw


def _set_reference(raw, tag, package, klass, item):
    """Replace one ``<...Reference>`` of the connector prototype."""
    block = ("<%s><PackageName><![CDATA[%s]]></PackageName>"
             "<ClassName><![CDATA[%s]]></ClassName>"
             "<ItemName><![CDATA[%s]]></ItemName></%s>" % (tag, package, klass, item, tag))
    raw, count = re.subn(r"<%s>.*?</%s>" % (tag, tag), block, raw, count=1, flags=re.S)
    if count != 1:
        raise BuildError("connector prototype has no <%s>" % tag)
    return raw


def build_connectors(ex1_text, ids, package, positions):
    """Clone the donor ``<Connector>`` once per edge of the flowchart."""
    holder = re.search(r"<Connectors>.*?</Connectors>", ex1_text, re.S)
    if holder is None:
        raise BuildError("donor has no <Connectors> element")
    proto = re.search(r"<Connector>.*?</Connector>", holder.group(0), re.S)
    if proto is None:
        raise BuildError("donor <Connectors> holds no <Connector>")

    classes = {name: klass for name, _, klass, _ in BLOCKS}
    out = []
    for index, (src, src_port, dst, dst_port) in enumerate(CONNECTORS, start=1):
        raw = renumber(proto.group(0), ids)
        raw = re.sub(r"<Name><!\[CDATA\[.*?\]\]></Name>",
                     "<Name><![CDATA[connector%d]]></Name>" % index, raw, count=1)
        raw = _set_reference(raw, "SourceEmbeddedObjectReference", package, "Main", src)
        raw = _set_reference(raw, "SourceConnectableItemReference", PML, classes[src], src_port)
        raw = _set_reference(raw, "TargetEmbeddedObjectReference", package, "Main", dst)
        raw = _set_reference(raw, "TargetConnectableItemReference", PML, classes[dst], dst_port)
        sx, sy = positions[src]
        tx, ty = positions[dst]
        points = "".join("<Point><X>%d</X><Y>%d</Y></Point>" % p
                         for p in ((sx + 45, sy + 20), (tx, ty + 20)))
        raw, count = re.subn(r"<Points>.*?</Points>", "<Points>%s</Points>" % points,
                             raw, count=1, flags=re.S)
        if count != 1:
            raise BuildError("connector prototype has no <Points>")
        out.append(raw)
    return "<Connectors>\n%s\n</Connectors>" % "\n".join(out)


def library_reference(ex1_text):
    """The donor's own ``com.anylogic.libraries.processmodeling`` reference block."""
    for match in re.finditer(r"<RequiredLibraryReference>.*?</RequiredLibraryReference>",
                             ex1_text, re.S):
        if "processmodeling" in match.group(0):
            return match.group(0)
    raise BuildError("donor has no processmodeling library reference")

def build_block(donor_blocks_by_class, name, donor_name, klass, position, ids):
    """Clone one donor block and apply the guide's settings for it."""
    raw = pick(donor_blocks_by_class[klass], donor_name, klass)
    x, y = position
    raw = retag(raw, ids, name, x, y)

    if name == "source1":
        # guide 10.1: interarrival time, hours, mean = 1/lambda written as a division
        raw = set_value(raw, "arrivalType", "self.INTERARRIVAL_TIME")
        raw = set_value(raw, "interarrivalTime", "exponential( 1.0/5.0 )", unit="HOUR")
        # the donor pinned the first arrival to t=8 h; the guide does not, so drop
        # both overrides and let the library default (after one timeout) apply
        raw = clear_value(raw, "firstArrivalMode")
        raw = clear_value(raw, "firstArrivalTime")

    elif name == "queue1":
        # the smallfactory donor references its own markup node "node1"; there is no
        # such element here, so the reference has to go or the block dangles
        raw = clear_value(raw, "entityLocation")

    elif name == "serviceDefault":
        # guide 7.2: boothPool, one unit, triangular(6,10,14) h, no preemption
        raw = set_value(raw, "resourcePool", "boothPool")
        raw = set_value(raw, "resourceQuantity", "1")
        raw = set_value(raw, "delayTime", "triangular( 6, 10, 14 )", unit="HOUR")
        raw = set_value(raw, "taskPreemptionPolicy", "self.PP_NO_PREEMPTION")

    elif name == "servicePause":
        # guide 7.5-7.7: seize any resource (shift aware) + the four traceln hooks
        raw = set_value(raw, "resourcePool", "boothPool")
        raw = set_value(raw, "resourceQuantity", "1")
        raw = set_value(raw, "delayTime", "12", unit="HOUR")
        raw = set_value(raw, "taskPreemptionPolicy", "self.PP_SEIZE_ANY_RESOURCE")
        raw = set_value(raw, "suspendResumeEntities", "true")
        raw = set_value(raw, "onEnterDelay", 'traceln("enter " + time());')
        raw = set_value(raw, "onTaskSuspended", 'traceln("SUSPENDED " + time());')
        raw = set_value(raw, "onTaskResumed", 'traceln("RESUMED " + time());')
        raw = set_value(raw, "onExit", 'traceln("exit " + time());')

    elif name == "routeRework":
        # guide 8.2-8.3: condition, not probability; volatile so it decides once
        raw = set_value(raw, "conditionIsProbabilistic", "false")
        raw = set_value(raw, "condition", "uniform() < 0.08")
        raw = set_value(raw, "choiceIsVolatile", "true")
        # inert while conditionIsProbabilistic is false, but reset to the library
        # default so no donor value survives unexplained
        raw = set_value(raw, "probability", "0.5")

    elif name == "boothPool":
        # guide 6.2-6.4: availability schedule, capacity 1 when available
        raw = set_value(raw, "capacityDefinitionType", "self.CAPACITY_SCHEDULE_ON_OFF")
        raw = clear_value(raw, "capacitySchedule")
        raw = set_value(raw, "capacityScheduleOnOff", "workShift")
        raw = set_value(raw, "capacityOnValue", "1")
        # guide 6.5-6.6: "Specified by" stays the library default self.DOWNTIME_LIST
        # (the coffee model leaves downtimeSource unset too), and the block list is the
        # two Downtime blocks, written as the donor's brace list.
        raw = set_value(raw, "downtimeList",
                        "{ %s }" % ", ".join(DOWNTIME_BLOCKS))

    elif name in DOWNTIME_BLOCKS:
        # guide 5: only the trigger the guide names stays active; every other trigger
        # field, the first-occurrence override and the donor's animation hooks are
        # cleared back to the library defaults.
        for parameter in DOWNTIME_CLEARED:
            raw = clear_value(raw, parameter)
        for parameter in ("totalTimeToOccurrence", "workingTimeToOccurrence",
                          "cyclesToOccurrence", "distanceToOccurrence",
                          # the repair donor is a callback-task failure: plain delay here
                          "taskType", "priority", "mayPreempt"):
            raw = clear_value(raw, parameter)
        if name == "maintenanceCycles":
            # 5a: cycles between occurrences = uniform_discr(1,3), task 0.5 h,
            # activityType left at its ACTIVITY_MAINTENANCE default
            raw = set_value(raw, "cyclesToOccurrence", MAINTENANCE_CYCLES)
            raw = set_value(raw, "taskDuration", MAINTENANCE_DURATION_H, unit="HOUR")
        else:
            # 5b: a failure every 2190 h, repair 2 h
            raw = set_value(raw, "activityType", "self.ACTIVITY_FAILURE")
            raw = set_value(raw, "totalTimeToOccurrence", FAILURE_INTERVAL_H, unit="HOUR")
            raw = set_value(raw, "taskDuration", FAILURE_DURATION_H, unit="HOUR")

    return raw


# ---------------------------------------------------------------------------
# model-level settings (guide sections 2 and 11, plus the 15.5 corrections)
# ---------------------------------------------------------------------------

def patch_model(text, pml_reference):
    """Model time unit, experiment seed/stop/execution mode, library reference."""
    def swap(pattern, replacement, scope, label):
        new, count = re.subn(pattern, replacement, scope, count=1, flags=re.S)
        if count != 1:
            raise BuildError("expected %s not found" % label)
        return new

    # The skeleton may already carry Hour (guide step 2 done in the GUI); either
    # way the donor must end up in hours.
    text = swap(r"<ModelTimeUnit><!\[CDATA\[.*?\]\]></ModelTimeUnit>",
                "<ModelTimeUnit><![CDATA[Hour]]></ModelTimeUnit>",
                text, "<ModelTimeUnit>")

    head, marker, tail = text.partition("<Experiments>")
    if not marker:
        raise BuildError("skeleton has no <Experiments> section")
    tail = swap(r"<SeedValue>\d+</SeedValue>",
                "<SeedValue>12345</SeedValue>", tail, "<SeedValue>")
    tail = swap(r"<StopOption><!\[CDATA\[.*?\]\]></StopOption>",
                "<StopOption><![CDATA[Stop at specified time]]></StopOption>",
                tail, "experiment <StopOption>")
    tail = swap(r"<FinalTime><!\[CDATA\[.*?\]\]></FinalTime>",
                "<FinalTime><![CDATA[%s]]></FinalTime>" % FINAL_TIME_H,
                tail, "experiment <FinalTime>")
    tail = swap(r"<InitialDate><!\[CDATA\[\d+\]\]></InitialDate>",
                "<InitialDate><![CDATA[%d]]></InitialDate>" % INITIAL_DATE_MS,
                tail, "experiment <InitialDate>")
    # "As fast as possible" is ExecutionModeEnum.virtualTime. Its only other
    # literal is realTimeScaled, which would need 720 h of wall clock.
    tail = swap(r"<ExecutionMode><!\[CDATA\[.*?\]\]></ExecutionMode>",
                "<ExecutionMode><![CDATA[virtualTime]]></ExecutionMode>",
                tail, "experiment <ExecutionMode>")
    text = head + marker + tail

    return swap(r"</Model>", "\t" + pml_reference + "\n</Model>", text, "</Model>")


def assemble(skeleton, ex1_text, sf_text, coffee_text, airline_text):
    """Insert the events, connectors, schedule and ten blocks into Main."""
    package = re.search(r"<JavaPackageName><!\[CDATA\[(.*?)\]\]></JavaPackageName>", skeleton)
    if package is None:
        raise BuildError("skeleton has no <JavaPackageName>")
    package = package.group(1)

    ex1_blocks = donor_blocks(ex1_text)
    sf_blocks = donor_blocks(sf_text)
    coffee_blocks = donor_blocks(coffee_text)
    by_class = {
        "Source": ex1_blocks,
        "Service": ex1_blocks,
        "SelectOutput": ex1_blocks,
        "Sink": ex1_blocks,
        "ResourcePool": ex1_blocks,
        "Queue": sf_blocks,
        "Downtime": coffee_blocks,
    }

    ids = Ids()
    positions = {}
    blocks = []
    for name, donor_name, klass, position in BLOCKS:
        blocks.append(build_block(by_class, name, donor_name, klass, position, ids))
        positions[name] = position

    markup = "\n".join([
        build_connectors(ex1_text, ids, package, positions),
        # AnyLogic writes <Events> after <Connectors> and before <Schedules> in the models
        # that have all three (Border Checkpoint, Customer Support Center, Evacuation, ...),
        # so the insertion mirrors that order rather than inventing one.
        build_events(airline_text, ids),
        build_schedule(ex1_text, ids),
        "<EmbeddedObjects>\n%s\n</EmbeddedObjects>" % "\n".join(blocks),
    ])

    anchor = re.search(r"<CurrentLevel>\d+</CurrentLevel>", skeleton)
    if anchor is None:
        raise BuildError("skeleton has no <CurrentLevel> anchor")
    text = (skeleton[:anchor.end()] + "\n" + markup + "\n"
            + skeleton[anchor.end():])
    return patch_model(text, library_reference(ex1_text))


# ---------------------------------------------------------------------------
# validation gates
# ---------------------------------------------------------------------------

def single_markup(text, tag, label):
    """The single ``<tag>`` block of a model body, for tag-level comparison."""
    match = re.search(r"<%s>.*?</%s>" % (tag, tag), text, re.S)
    if match is None:
        raise BuildError("model has no single <%s> block (%s)" % (tag, label))
    return match.group(0)


def schedules_markup(text):
    """The single ``<Schedule>`` block of a model, for tag-level comparison."""
    match = re.search(r"<Schedule>.*?</Schedule>", text, re.S)
    if match is None:
        raise BuildError("model has no single <Schedule> block")
    return match.group(0)


def tag_names(markup):
    """Element names used inside a markup fragment."""
    return set(re.findall(r"<([A-Za-z0-9_]+)[ />]", markup))


def donor_schedule_tags():
    """Field names the donor's own schedule markup uses."""
    holder = re.search(r"<Schedules>.*?</Schedules>", read(EX1), re.S)
    if holder is None:
        raise BuildError("donor has no <Schedules> element")
    single = re.search(r"<Schedule>.*?</Schedule>", holder.group(0), re.S)
    if single is None:
        raise BuildError("donor <Schedules> holds no <Schedule>")
    return tag_names(single.group(0))


def donor_downtime_tags(donor_name):
    """Field names the coffee machine's own ``Downtime`` markup uses."""
    return tag_names(pick(donor_blocks(read(COFFEE)), donor_name, "Downtime"))


def donor_event_tags():
    """Field names the Airline Fleet ``<Event>`` markup uses."""
    return tag_names(airline_event(read(AIRLINE)))


def attested_literals():
    """(field, value) pairs that AnyLogic-authored markup on this machine writes."""
    found = set()
    for path in (EX1, SF, TARGET + ".bak", COFFEE, AIRLINE):
        if not os.path.isfile(path):
            continue
        try:
            found |= set(BARE_LITERAL.findall(
                io.open(path, encoding="utf-8", errors="replace").read()))
        except OSError:
            continue
    if not found:
        raise BuildError("no AnyLogic-authored file to attest literals against")
    return found


def validate(text):
    """Static proof that the file is structurally complete. Returns a report."""
    import xml.etree.ElementTree as ET

    report = []

    def gate(description, ok, detail=""):
        report.append((bool(ok), description, str(detail)))

    try:
        root = ET.fromstring(text)
        gate("XML parses as a document", True)
    except Exception as exc:
        gate("XML parses as a document", False, repr(exc))
        return report

    model = root.find("Model")
    gate("<Model> present", model is not None)
    if model is None:
        return report

    unit = (model.findtext("ModelTimeUnit") or "").strip()
    gate("ModelTimeUnit = Hour", unit == "Hour", unit)

    main = None
    for aoc in model.findall("ActiveObjectClasses/ActiveObjectClass"):
        if (aoc.findtext("Name") or "").strip() == "Main":
            main = aoc
    gate("Main active object class present", main is not None)
    if main is None:
        return report

    blocks = {}
    elements = {}
    for eo in main.findall("EmbeddedObjects/EmbeddedObject"):
        name = (eo.findtext("Name") or "").strip()
        blocks[name] = (eo.findtext("ActiveObjectClass/ClassName") or "").strip()
        elements[name] = eo
    gate("10 blocks placed in Main", len(blocks) == 10, ", ".join(sorted(blocks)))
    for name, _, klass, _ in BLOCKS:
        gate("block %s is a %s" % (name, klass), blocks.get(name) == klass,
             blocks.get(name, "<missing>"))

    connectors = main.findall("Connectors/Connector")
    gate("6 connectors", len(connectors) == 6, len(connectors))
    dangling = []
    for conn in connectors:
        for side in ("Source", "Target"):
            item = (conn.findtext("%sEmbeddedObjectReference/ItemName" % side) or "").strip()
            if item not in blocks:
                dangling.append("%s -> %r" % (side, item))
    gate("every connector endpoint resolves to a placed block", not dangling,
         "; ".join(dangling))

    schedules = main.findall("Schedules/Schedule")
    gate("1 Schedule element", len(schedules) == 1, len(schedules))
    if schedules:
        sched = schedules[0]
        gate("schedule is named workShift",
             (sched.findtext("Name") or "").strip() == "workShift")
        gate("schedule Defines = AVAILABILITY_SCHEDULE",
             (sched.findtext("ScheduleV2/Defines") or "").strip() == "AVAILABILITY_SCHEDULE",
             sched.findtext("ScheduleV2/Defines"))
        value_type = (sched.findtext("ScheduleV2/ValueType") or "").strip()
        gate("schedule ValueType is a ValueTypeEnum constant",
             value_type in VALUE_TYPE_CONSTANTS,
             "%s (declared: %s)" % (value_type or "<missing>",
                                    " ".join(VALUE_TYPE_CONSTANTS)))
        gate("schedule ValueType = onOff for an availability schedule",
             value_type == "onOff", value_type)
        intervals = sched.findall("ScheduleV2/Intervals/Interval")
        gate("10 intervals (Mon-Fri x 08-12 and 13-17)", len(intervals) == 10, len(intervals))

        # the schedule's other enums must be literals AnyLogic actually declares
        for tag, allowed in SCHEDULE_ENUM_ALLOWLIST.items():
            value = (sched.findtext("ScheduleV2/%s" % tag) or "").strip()
            gate("schedule %s = %s is a declared constant" % (tag, value or "<missing>"),
                 value in allowed, value)

        # a clone may not invent or drop fields: same field set as the donor
        ours = set(re.findall(r"<([A-Za-z0-9_]+)[ />]", schedules_markup(text)))
        theirs = donor_schedule_tags()
        gate("schedule carries exactly the donor's fields", ours == theirs,
             "extra %s / missing %s" % (sorted(ours - theirs) or "-",
                                        sorted(theirs - ours) or "-"))

        # the Mon-Fri intervals only land on the right days if the run starts on a
        # Monday and the donor's carried-over snap date sits on the same weekly grid
        gate("start date is a Monday",
             INITIAL_DATE_MS % DAY_MS == 0 and (INITIAL_DATE_MS // DAY_MS) % 7 == 4,
             "epoch day %d" % (INITIAL_DATE_MS // DAY_MS))
        snap = re.search(r"<SnapToDate>(\d+)</SnapToDate>", schedules_markup(text))
        if snap is None:
            gate("schedule snap date present", False, "<SnapToDate> missing")
        else:
            delta = abs(int(snap.group(1)) - INITIAL_DATE_MS)
            gate("snap date is a whole number of weeks from the start date",
                 delta % (7 * DAY_MS) == 0, "%d days" % (delta // DAY_MS))

    # ---- guide section 5: the two Downtime blocks -----------------------------
    def params_of(element):
        """name -> (code, unit) for every set parameter of an embedded block."""
        found = {}
        for param in element.findall("Parameters/Parameter"):
            param_name = (param.findtext("Name") or "").strip()
            value = param.find("Value")
            if value is None:
                found[param_name] = None
                continue
            found[param_name] = ((value.findtext("Code") or "").strip(),
                                 (value.findtext("Unit") or "").strip())
        return found

    downtime_blocks = [name for name in DOWNTIME_BLOCKS if blocks.get(name) == "Downtime"]
    gate("both Downtime blocks are Downtime instances", len(downtime_blocks) == 2,
         ", ".join(downtime_blocks) or "<missing>")

    expectations = {
        "maintenanceCycles": {
            "activityType": None,  # library default = self.ACTIVITY_MAINTENANCE
            "cyclesToOccurrence": (MAINTENANCE_CYCLES, ""),
            "taskDuration": (MAINTENANCE_DURATION_H, "HOUR"),
        },
        "failureRepair": {
            "activityType": ("self.ACTIVITY_FAILURE", ""),
            "totalTimeToOccurrence": (FAILURE_INTERVAL_H, "HOUR"),
            "taskDuration": (FAILURE_DURATION_H, "HOUR"),
        },
    }
    disabled = ("totalTimeToOccurrence", "workingTimeToOccurrence", "cyclesToOccurrence",
                "distanceToOccurrence", "totalTimeToFirstOccurrence",
                "workingTimeToFirstOccurrence", "cyclesToFirstOccurrence",
                "distanceToFirstOccurrence", "customFirstOccurrence",
                "onStart", "onFinish", "taskType", "priority", "mayPreempt")

    for name in downtime_blocks:
        values = params_of(elements[name])
        wanted = expectations[name]
        for parameter, expected in wanted.items():
            gate("%s.%s = %s" % (name, parameter,
                                 "library default (unset)" if expected is None else expected),
                 values.get(parameter) == expected,
                 "<unset>" if values.get(parameter) is None else values.get(parameter))
        leftover = [p for p in disabled if values.get(p) and p not in wanted]
        gate("%s leaves every other trigger/hook disabled" % name, not leftover,
             ", ".join("%s=%s" % (p, values[p]) for p in leftover[:4]))
        ours = tag_names(ET.tostring(elements[name], encoding="unicode"))
        theirs = donor_downtime_tags("removingCoffeeGrounds" if name == "maintenanceCycles"
                                     else "filterBreakage")
        gate("%s carries exactly the donor's fields" % name, ours == theirs,
             "extra %s / missing %s" % (sorted(ours - theirs) or "-",
                                        sorted(theirs - ours) or "-"))

    pool = params_of(elements["boothPool"]) if "boothPool" in elements else {}
    gate("boothPool.downtimeList points at both Downtime blocks",
         pool.get("downtimeList") ==
         ("{ %s }" % ", ".join(DOWNTIME_BLOCKS), ""), pool.get("downtimeList"))
    gate("boothPool.downtimeSource keeps the library default (self.DOWNTIME_LIST)",
         pool.get("downtimeSource") is None, pool.get("downtimeSource"))

    # ---- guide section 9: the weekly tick ------------------------------------
    events = main.findall("Events/Event")
    gate("1 Event element", len(events) == 1, len(events))
    order = [child.tag for child in main
             if child.tag in ("Connectors", "Events", "Schedules", "EmbeddedObjects")]
    gate("section order matches AnyLogic's (Connectors, Events, Schedules, EmbeddedObjects)",
         order == ["Connectors", "Events", "Schedules", "EmbeddedObjects"], ", ".join(order))
    if events:
        event = events[0]
        props = event.find("Properties")
        gate("event is named weeklyTick",
             (event.findtext("Name") or "").strip() == "weeklyTick",
             event.findtext("Name"))
        gate("event TriggerType = timeout",
             (props.get("TriggerType") if props is not None else "") == "timeout",
             props.get("TriggerType") if props is not None else "<no Properties>")
        gate("event Mode = cyclic",
             (props.get("Mode") if props is not None else "") == "cyclic",
             props.get("Mode") if props is not None else "<no Properties>")
        gate("event first occurrence is at model time (OccurrenceAtTime = false)",
             (props.findtext("OccurrenceAtTime") or "").strip() == "false",
             props.findtext("OccurrenceAtTime") if props is not None else "")
        gate("event first occurrence = 0 h",
             (props.findtext("OccurrenceTime/Code") or "").strip() == TICK_FIRST_OCCURRENCE_H
             and (props.findtext("OccurrenceTime/Unit") or "").strip() == "HOUR",
             "%s %s" % (props.findtext("OccurrenceTime/Code"),
                        props.findtext("OccurrenceTime/Unit")) if props is not None else "")
        gate("event recurrence = 168 h",
             (props.findtext("RecurrenceCode/Code") or "").strip() == TICK_RECURRENCE_H
             and (props.findtext("RecurrenceCode/Unit") or "").strip() == "HOUR",
             "%s %s" % (props.findtext("RecurrenceCode/Code"),
                        props.findtext("RecurrenceCode/Unit")) if props is not None else "")
        gate("event action is the weekly traceln",
             (event.findtext("Action") or "").strip() == TICK_ACTION,
             repr((event.findtext("Action") or "").strip()))
        gate("event occurrence date is the model start date (inert, but not stale)",
             (props.findtext("OccurrenceDate") or "").strip() == str(INITIAL_DATE_MS),
             props.findtext("OccurrenceDate") if props is not None else "")
        ours = tag_names(ET.tostring(event, encoding="unicode"))
        theirs = donor_event_tags()
        gate("event carries exactly the donor's fields", ours == theirs,
             "extra %s / missing %s" % (sorted(ours - theirs) or "-",
                                        sorted(theirs - ours) or "-"))

    experiment = model.find("Experiments/SimulationExperiment")
    gate("SimulationExperiment present", experiment is not None)
    if experiment is not None:
        gate("seed 12345", (experiment.findtext("SeedValue") or "").strip() == "12345",
             experiment.findtext("SeedValue"))
        times = experiment.find("ModelTimeProperties")
        stop = (times.findtext("StopOption") or "").strip() if times is not None else ""
        gate("experiment StopOption = Stop at specified time",
             stop == "Stop at specified time", stop)
        final = (times.findtext("FinalTime") or "").strip() if times is not None else ""
        gate("experiment FinalTime = 720 h", final in ("720", "720.0"), final)
        start = (times.findtext("InitialDate") or "").strip() if times is not None else ""
        gate("start date = Monday 2026-11-30", start == str(INITIAL_DATE_MS), start)
        mode = (experiment.findtext("PresentationProperties/ExecutionMode") or "").strip()
        gate("execution mode = virtualTime (as fast as possible)",
             mode == "virtualTime", mode)

    libraries = [(ref.findtext("LibraryName") or "").strip()
                 for ref in model.findall("RequiredLibraryReference")]
    gate("process-modeling library referenced", PML in libraries, ", ".join(libraries))

    ids_seen = re.findall(r"<Id>(\d+)</Id>", text)
    duplicates = sorted({i for i in ids_seen if ids_seen.count(i) > 1})
    gate("every <Id> value is unique", not duplicates, ", ".join(duplicates[:6]))
    gate("element ids stay in the skeleton's 1796294xxxxx range",
         all(i.startswith("1796294") for i in ids_seen))

    for hook in ('traceln("enter ', "SUSPENDED ", "RESUMED ", 'traceln("exit '):
        gate("action text %r present" % hook, hook in text)
    gate("rework condition uniform() < 0.08 present", "uniform() < 0.08" in text)
    gate("seize-any-resource policy present", "self.PP_SEIZE_ANY_RESOURCE" in text)

    # No donor identifier may survive in an expression or element reference: those
    # would resolve to blocks that do not exist in this model.
    codes = re.findall(r"<Code><!\[CDATA\[(.*?)\]\]></Code>", text, re.S)
    stale = sorted({c for c in codes
                    if re.search(r"\b(node1|Assemblerschedule|Assembler|Tester|"
                                 r"TestOK|Test2OK|OrderArrival|FinalPreparation)\b", c)})
    gate("no donor identifiers left behind in parameter values", not stale,
         " | ".join(stale[:4]))
    gate("no donor markup-node reference survives", "node1" not in text)

    # A <Value> that carries a <Unit> has to be Class="CodeUnitValue": the two classes are
    # distinct, and a CodeValue holding a Unit is a shape AnyLogic never writes. Checked on
    # the parsed tree - a regex over the raw text happily spans several values at once.
    mismatched = [value.get("Class") or "<no Class>"
                  for value in root.iter("Value")
                  if value.find("Unit") is not None
                  and (value.get("Class") or "") != "CodeUnitValue"]
    gate("every <Value> carrying a <Unit> is a CodeUnitValue", not mismatched,
         ", ".join(sorted(set(mismatched))) or "")
    empty_units = [value.get("Class") or "<no Class>"
                   for value in root.iter("Value")
                   if (value.get("Class") or "") == "CodeUnitValue"
                   and value.find("Unit") is None]
    gate("every CodeUnitValue actually carries a <Unit>", not empty_units,
         ", ".join(sorted(set(empty_units))) or "")

    # An identifier-shaped value that AnyLogic's own files never write is nearly
    # always a guessed enum constant - ``boolean`` is exactly what broke an earlier
    # build, and no AnyLogic-authored .alp on this machine contains it. Anything
    # exempted here has to be justified against a class file or a type contract.
    exceptions = {
        ("Defines", "AVAILABILITY_SCHEDULE"),  # schedule/DefinesEnum
        ("ValueType", "onOff"),                # schedule/ValueTypeEnum
        ("Value", "true"),                     # on/off interval payload
        ("DefaultValue", "false"),             # on/off default payload
    }
    unattested = sorted(set(BARE_LITERAL.findall(text)) - attested_literals() - exceptions)
    gate("every literal value is attested by AnyLogic or explicitly justified",
         not unattested, ", ".join("%s=%s" % pair for pair in unattested[:6]))
    return report


def summarise(report):
    width = max([len(d) for _, d, _ in report] or [0])
    for ok, description, detail in report:
        print("  [%s] %-*s  %s" % ("PASS" if ok else "FAIL", width, description, detail))
    return all(ok for ok, _, _ in report)


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def skeleton_text():
    """Pristine empty project, kept beside the target so re-runs are idempotent."""
    backup = TARGET + ".bak"
    current = read(TARGET)
    if "<EmbeddedObjects>" in current:
        if not os.path.isfile(backup):
            raise BuildError("target is already built and %s is missing" % backup)
        return read(backup)
    if not os.path.isfile(backup):
        shutil.copyfile(TARGET, backup)
        print("backup written: %s" % backup)
    return read(backup)


def main(argv):
    check_only = "--check" in argv
    try:
        skeleton = skeleton_text()
        if check_only:
            text = read(TARGET)
        else:
            text = assemble(skeleton, read(EX1), read(SF), read(COFFEE), read(AIRLINE))
            io.open(TARGET, "w", encoding="utf-8", newline="\n").write(text)
            print("wrote %s (%d bytes)" % (TARGET, len(text)))
    except BuildError as exc:
        print("BUILD FAILED: %s" % exc)
        return 2

    print("\nvalidation")
    try:
        report = validate(text)
    except BuildError as exc:
        print("VALIDATION FAILED: %s" % exc)
        return 2
    ok = summarise(report)
    print("\n%s" % ("ALL GATES PASS" if ok else "GATES FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

