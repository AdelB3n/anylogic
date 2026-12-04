# PML block reference - the serialized facts

Companion to `catalog/STRUCTURE.md` (which is the *generated* schema contract) and to
`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` (which is *which blocks, wired how*). This file is the third
thing: **the exact parameter list, port names and value encodings of each Process Modeling Library
block that this repository has a real, working instance of.**

Why it exists: until 2026-12-03 the library contained no `Service`, `SelectOutput`, `Split`,
`Combine`, `Downtime`, `Schedule` or `Event`, so those blocks could only be composed from
`library.xml` and were marked `Unverified`. `TelaioTech_ASIS.alp` now contains all of them, compiled
and ran 8 760 model hours twice. That file is the donor for these classes
(`DONOR_ACQUISITION_GUIDE.md` section 0). Everything below was read out of it, or out of the
installed library descriptor, or both.

| Source | What it gives | Label used below |
|---|---|---|
| `..\TelaioTech_Assignment\New Model\TelaiotechProject\TelaioTech_ASIS.alp` (324 776 B, sha256 `F77DD6C74D8ED34A...`) | real instances: parameter order, value encoding, ports, connectors | `Verified from the working project` |
| same file, run twice to t = 8 760 h, seasons 2026-12-03 | that the markup does what the class says | `Verified in AnyLogic` |
| `plugins\com.anylogic.process_modeling_library_8.9.10.*\lib\ProcessModelingLibrary.jar` -> `library.xml` (3 270 413 B, 87 040 lines) | which classes and parameters exist at all, defaults, quoted descriptions | `Verified from the library declaration` |
| `templates\` (6 projects) + `catalog\STRUCTURE.md` | the classes that existed before this project | `Verified from templates` |

Two rules that have not changed:

1. A parameter left with only `<Name>` is **unset**. Writing a value into it without having observed
   that encoding is inventing XML. This file lists the encodings that have been observed.
2. Cloning copies the `<EmbeddedObject>` **and** its `<GenericParameterSubstitute>`. The substitute
   is the link to the library's parameter set; a clone without it is not a legal instance
   (`catalog/STRUCTURE.md` section 4).

---

## 1. Block classes: what exists, what has an instance here

`Verified from the library declaration`, class entries in `library.xml`. The middle column is what
matters when planning a model: a class can exist in the library and still have no donor.

| Class | In library 8.0.5 | Real instance available in this repository |
|---|---|---|
| `Source` | yes | `templates/smallfactory`, `JOB SHOP`, `PmlDonor1`, TelaioTech |
| `Sink` | yes | same |
| `Queue` | yes | same |
| `Delay` | yes | same |
| `Seize` / `Release` | yes | `JOB SHOP` |
| `ResourcePool` | yes | `JOB SHOP`, `PmlDonor1`, TelaioTech |
| `MoveTo`, `RackStore`, `RackPick` | yes | `JOB SHOP` |
| `Conveyor` | yes | `smallfactory` |
| **`Service`** | yes | **TelaioTech, 17 instances, run twice** |
| **`SelectOutput`** | yes | **TelaioTech, 8 instances, run twice; `generated/Supermarket` (gate G1)** |
| **`Split`** | yes | **TelaioTech, 1 instance (`splitParallel`), run twice** |
| **`Combine`** | yes | **TelaioTech, 1 instance (`joinAssembly`), run twice** |
| **`Downtime`** | yes | **TelaioTech, 2 instances, run twice** |
| **`Schedule`** (model element, not a block) | yes | **TelaioTech, 1 (`workShift`) + `PmlDonor1`** |
| **`Event`** | yes | **TelaioTech, 1 (`kpiProbe`) + `PmlDonor1`** |
| `TimeMeasureStart` / `TimeMeasureEnd` | yes | **none** - `Unverified` |
| `Hold`, `Wait`, `Match`, `Batch`, `Unbatch`, `Assembler` | yes | **none** - `Unverified` |
| `ResourceAttach`, `ResourceDetach`, `ResourceSendTo`, `ResourceTaskStart/End` | yes | none |
| `SelectOutput5`, `SelectOutputIn`, `SelectOutputOut`, `PlainTransfer`, `Enter`, `Exit`, `Dropoff`, `Pickup`, `RestrictedAreaStart/End`, `RackSystem`, `PMLSettings`, `InputBlock`, `OutputBlock` | yes | none |
| `PedSource`, `PedService`, `PedWait`, `PedGoTo`, `PedSelectOutput`, `PedSink` | pedestrian library | `templates/Airoport` only |

There is **no class named `Failure`** in PML 8.9.10. The element is `Downtime`; every document that
says `Failure` must be read as `Downtime` (`SHIFT_AWARE_PROCESSING.md` section 7).

---

## 2. The envelope, and the four value encodings

Every block is one `<EmbeddedObject>` that is a direct child of `<EmbeddedObjects>`
(`catalog/STRUCTURE.md` section 4):

```xml
<EmbeddedObject>
  <Id>1796312620763</Id>                                   unique in the whole workspace
  <Name><![CDATA[splitParallel]]></Name>                   unique per class; connectors resolve by THIS
  <X>760</X><Y>80</Y>
  <Label><X>-10</X><Y>-15</Y></Label>
  <PublicFlag>false</PublicFlag><PresentationFlag>true</PresentationFlag><ShowLabel>true</ShowLabel>
  <ActiveObjectClass>
    <PackageName><![CDATA[com.anylogic.libraries.processmodeling]]></PackageName>
    <ClassName><![CDATA[Split]]></ClassName>
  </ActiveObjectClass>
  <GenericParameterSubstitute>
    <GenericParameterSubstituteReference>
      <PackageName>...</PackageName><ClassName><![CDATA[Split]]></ClassName>
      <ItemName><![CDATA[1412336242938]]></ItemName>       one entry per generic parameter of the class
    </GenericParameterSubstituteReference>
  </GenericParameterSubstitute>
  <Parameters>
    <Parameter><Name><![CDATA[numberOfCopies]]></Name>
               <Value Class="CodeValue"><Code><![CDATA[1]]></Code></Value></Parameter>
    <Parameter><Name><![CDATA[newEntity]]></Name></Parameter>   <- unset, and that is legal
  </Parameters>
  <ReplicationFlag>false</ReplicationFlag>
  <Replication Class="CodeValue"><Code><![CDATA[100]]></Code></Replication>
  <CollectionType>ARRAY_LIST_BASED</CollectionType>
</EmbeddedObject>
```

**Generic substitute counts** (`Verified from the working project`, re-measured 2026-12-04 over the whole
repository). Getting this shape wrong is how a clone silently becomes an illegal instance. There are
**two** different quantities and conflating them costs a build:

- every block instance carries **exactly one** `<GenericParameterSubstitute>` wrapper - 43 of 43 block
  instances in `TelaioTech_ASIS.alp`, 10 of 10 in `templates/PmlDonor1`, 18 of 18 in `templates/JOB SHOP`,
  23 of 23 in `generated/Supermarket`;
- inside that single wrapper the number of `<GenericParameterSubstituteReference>` children varies by
  class **and by instance**, so read it off the block you are cloning.

`TelaioTech_ASIS.alp` is **not in this repository** - it lives in
`..\TelaioTech_Assignment\New Model\TelaiotechProject\` (324 776 B, 8 block classes, 43 instances).

| Class | instances in `TelaioTech_ASIS.alp` | `<GenericParameterSubstitute>` | `<...Reference>` children | `ItemName` |
|---|---|---|---|---|
| `ResourcePool` | 12 | 1 | 1 | `1412336243135` |
| `Service` | 17 | 1 | 1 | `1412336243141` |
| `SelectOutput` | 8 | 1 | 1 | `1412336242931` |
| `Downtime` | 2 | 1 | 1 | `1412336243196` |
| `Split` | 1 | 1 | **2** | `1412336242938`, `1412336242939` |
| `Combine` | 1 | 1 | **3** | `1412336242935`, `1412336242936`, `1412336242937` |
| `Seize` | 0 here | 1 | 1 | `1412336243147` - measured in `templates/JOB SHOP/JOB SHOP.alp`, block `seizeCNC`, Id `1684938191676` |

`Source`, `Sink`, `Queue` and `Delay` each measure 1 wrapper with 1 reference (`1412336242928`,
`1412336242929`, `1412336242932`, `1412336242930`).

**The `ItemName` is not a constant.** It is an identity minted when the block was created in that project,
so it survives a library version change but not a project change: the three `ResourcePool`s in
`templates/JOB SHOP` carry four distinct `ItemName`s (`1412336243135`, `1684858435622`, `1684864418077`,
`1684937960944`) - the pools added in a later editing session were given new identities, and one of those
instances carries two references. Copy the wrapper from the block you are cloning; never type an
`ItemName`, and never assume one reference per instance.

The `Split` shape, read out of `TelaioTech_ASIS.alp` lines 7768-7779, is one wrapper holding two
references:

```xml
<GenericParameterSubstitute>
  <GenericParameterSubstituteReference>
    <PackageName><![CDATA[com.anylogic.libraries.processmodeling]]></PackageName>
    <ClassName><![CDATA[Split]]></ClassName>
    <ItemName><![CDATA[1412336242938]]></ItemName>
  </GenericParameterSubstituteReference>
  <GenericParameterSubstituteReference>
    ... <ItemName><![CDATA[1412336242939]]></ItemName> ...
  </GenericParameterSubstituteReference>
</GenericParameterSubstitute>
```

Two documentation errors worth recording, both caught by re-reading the file rather than the notes:

1. An earlier revision of the TelaioTech implementation notes said "three (resp. two) generic
   substitutes" for `Split` and `Combine`. The file says **2 references for `Split` and 3 for
   `Combine`**, which is also the order a fork-then-join needs (one in, two out; two in, one out).
2. The table above was headed "entries in `<GenericParameterSubstitute>`" while counting the
   references *inside* it, so it read as "two wrappers" for `Split`. Corrected 2026-12-04: the wrapper
   count is 1 for every class measured, and it is the reference count that varies.

The file is the authority, and the only way to read it correctly is to parse `<EmbeddedObject>` /
`<ActiveObjectClass><ClassName>` and count `<GenericParameterSubstituteReference>` - a grep for the
class name counts connectors, references and block definitions together (76 hits for `Service` in a
file with 17 `Service` blocks).

**Value encodings observed** (`Verified from the working project`):

| Encoding | Shape | When |
|---|---|---|
| `CodeValue` | `<Value Class="CodeValue"><Code><![CDATA[expr]]></Code></Value>` | booleans, numbers, enums as `self.CONSTANT`, any Java expression |
| `CodeUnitValue` | `<Value Class="CodeUnitValue"><Code>expr</Code><Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit></Value>` | any duration, **always state the unit** |
| `Double` | `<Value Class="Double">...` | observed in `templates/`, not produced by the generators here |
| `EntityCodeValue` | `<Value Class="EntityCodeValue">...` | an entity type (`Source`'s created agent class) |

**Two traps** (`Verified in AnyLogic`, defect 3 and T2):

- a `PlainVariable` may never appear inside `<Parameters>`; the block rejects the whole list and
  silently falls back to library defaults;
- an `on*` parameter is an **action**, so its value is a statement list ending in `;`, never a bare
  boolean expression.

Enums are written as `self.<CONSTANT>` - `self.CAPACITY_SCHEDULE_ON_OFF`,
`self.PP_SEIZE_ANY_RESOURCE`, `self.TRIGGER_CYCLIC`, `self.ACTIVITY_MAINTENANCE`,
`self.ENTITY1`. `Verified in AnyLogic`: these compile and take effect; there is no need for the
numeric constant.

---

## 3. The blocks, one section each

### 3.1 `ResourcePool` - capacity and how a shift is attached

`Verified from the working project` (`planner`), 1 generic substitute `1412336243135`:

```
type                          (unset -> default agent type)
capacityDefinitionType        self.CAPACITY_SCHEDULE_ON_OFF
capacity                      1
capacityBasedOnAttractors     (unset)
capacitySchedule              (unset)          <- the off/on variant does not use this
capacityScheduleOnOff         workShift        <- the NAME of a Schedule element in the same class
capacityOnValue               1
shiftGroupSchedules / shiftGroupSizes / shiftGroupsPlan   (unset)
destroyExcessUnits            (unset)
...
```

**This is the answer to "how does a Schedule reach a pool".** The schedule is not passed as an object
reference; the pool names it in `capacityScheduleOnOff`, and
`capacityDefinitionType = self.CAPACITY_SCHEDULE_ON_OFF` selects which schedule field is read.
`capacityOnValue` is how many units are present while the schedule says "on". `Verified in AnyLogic`:
`planner` has capacity 1 on `workShift` Mon-Fri and reports 0 % at weekends, about 99 % in the week.

**Consequence that is easy to miss**: the pool is only *available* inside the shift. Whether a
running operation is interrupted at shift end is decided in the **Service/Seize**, not here
(section 3.6). `endOfShiftTaskMayPreemptOtherTasks` on the pool defaults to `true` and is left at its
default in the working model.

### 3.2 `Source`

Instances in `templates/smallfactory`, `JOB SHOP`, `PmlDonor1`, TelaioTech. The working project uses:

```
arrivalType   a CodeValue expression, e.g. exponential( interarrivalRate )
              with interarrivalRate = 408.0/8760.0
onExit        tEntry.addLast(time());          <- action, so a statement list
```

Two notes from this project:

- `exponential(x)` takes the **rate**, so a 5-working-hour mean is `exponential(1.0/5.0)` and the
  calendar-hour form of 408-per-year demand is `exponential(408.0/8760.0)` (`MODELING_RULES.md` 6.5).
- The Source has a schedule-gated arrival mode, but no parameter set for it is verified here. The
  working model therefore draws on the **calendar** and lets off-shift orders queue
  (`TELAIOTECH_ASIS_IMPLEMENTATION.md` section 5, row A1). Using that mode would be `Unverified`.

### 3.3 `Sink`

```
onEnter   the accumulate-and-count block, e.g.
          if (!tEntry.isEmpty()) { sumLeadTime = sumLeadTime + (time() - tEntry.removeFirst()); }
          shippedCount = shippedCount + 1;
```

`Verified in AnyLogic`: fires once per arriving agent. `troubleshooting.md` S4 explains why the shared
deque in that example is the wrong instrument once the flow is not strictly FIFO.

### 3.4 `Queue`, `Delay`

`Verified from templates`: `Queue` has `capacity` and `maximumCapacity`; `Delay` has `delayTime` as
`CodeUnitValue` (unit `HOUR`) or `CodeValue`. Both predate this project and are covered by cookbook
P1 and P3; nothing to add here.

### 3.5 `Seize` / `Release`

`Verified from templates` (`JOB SHOP`): `Seize` carries the same priorities/preemption table as
`Service` (library line 34488) and the same `suspendResumeEntities`. `Release` names the pool it
frees; the pair must name the **same pool**, or the resource is never returned and utilisation pins at
1 (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P1, failure mode b).

**Donor, measured 2026-12-04**: `templates/JOB SHOP/JOB SHOP.alp` contains exactly one `Seize` -
`seizeCNC`, Id `1684938191676`, one substitute wrapper with one reference,
`ItemName 1412336243147`, `seizeFromOnePool` unset and `resourceSets = { { CNC } }`. That is the block
to clone for any model that seizes explicitly instead of letting `Service` do it. The TelaioTech model
itself has **0** `Seize` blocks - all 17 operations are `Service`.

### 3.6 `Service` - the block this project settled

`Verified from the library declaration` (class entry line 40526) and `Verified in AnyLogic`
(17 instances, two runs to 8 760 h).

**Ports**: `in`, `out`, `outPreempted`, `outTimeout`. **Generic substitute**: one wrapper, one
reference (`1412336243141`) - measured on 17 of 17 instances, which is also what makes the table above
readable as "1" for every class that is not a fork or a join.

**Parameter list** - roughly 40 entries, and the order matters because it must equal the class's
declaration order. The verified contiguous run is:

```
queueCapacity, maximumCapacity, delayTime, sendResources, destinationType, destinationNode,
destinationAttractor, movingGoHome, entityLocationQueue, entityLocationDelay, priority,
taskMayPreemptOtherTasks, taskPreemptionPolicy, terminatedTasksEnter, suspendResumeEntities,
wrapUpTaskPolicyType, wrapUpTaskPriority, wrapUpTaskPreemptionPolicy, customizeResourceChoice,
resourceChoiceCondition, resourceSelectionMode, resourceRating, resourceComparison,
enableTimeout, timeout, enablePreemption, restoreEntityLocationOnExit,
forceStatisticsCollection, wrapUpUsageState, onEnter, onExitTimeout, ...
```

It begins with the acquire/resource group (`resourceSets` and friends) and ends with the
`onTaskSuspended`, `onTaskResumed`, `onTaskTerminated`, `onExit` actions (library lines 42754, 42801,
42859). Do not re-derive the list: clone a `Service` from the working project and change values only.

A worked example of the value encoding - the four parameters that matter most:

```xml
<Parameter><Name><![CDATA[maximumCapacity]]></Name>
           <Value Class="CodeValue"><Code><![CDATA[true]]></Code></Value></Parameter>
<Parameter><Name><![CDATA[delayTime]]></Name><Value Class="CodeUnitValue">
           <Code><![CDATA[triangular( 0.5, 1, 1.5 )]]></Code>
           <Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit></Value></Parameter>
<Parameter><Name><![CDATA[taskPreemptionPolicy]]></Name>
           <Value Class="CodeValue"><Code><![CDATA[self.PP_SEIZE_ANY_RESOURCE]]></Code></Value></Parameter>
<Parameter><Name><![CDATA[suspendResumeEntities]]></Name>
           <Value Class="CodeValue"><Code><![CDATA[true]]></Code></Value></Parameter>
```

`maximumCapacity = true` makes the block queue the agent itself instead of holding it inside the
block, so an upstream `Queue` keeps carrying the queue-length KPI.

**Measured behaviour** (`Verified in AnyLogic`, both runs): section 4 and
`SHIFT_AWARE_PROCESSING.md`.

### 3.7 `SelectOutput`

`Verified in AnyLogic` in two places: `generated/Supermarket` (gate G1, 81 of 299 agents, 27.1 %) and
the eight instances of the working project.

**Ports**: `in`, `outT`, `outF`. **Generic substitute**: 1 (`1412336242931`).
**Parameter list, exactly and in order**:

```
conditionIsProbabilistic, condition, probability, onAtEnter, choiceIsVolatile, onEnter,
onExitTrue, onExitFalse
```

Mandatory for a condition over live state or a random draw: `conditionIsProbabilistic = false`,
`condition` a `CodeValue` expression, `choiceIsVolatile = true`. The working project uses a plain
probability for the purely random splits (18 % order-data loop, 54 % kit, 15 % FAT, 12 % repack) and
an expression plus `choiceIsVolatile` for the ones that read a value - the file carries 8
`choiceIsVolatile` entries, one per routing block.

### 3.8 `Split` - fork, no donor existed before this project

`Verified in AnyLogic`: `splitParallel` fed two branches for 8 760 h and never lost an agent.

**Ports**: `in`, `out`, `outCopy`. **Generic substitutes**: 1 wrapper with **2** references
(`1412336242938`, `1412336242939`; `TelaioTech_ASIS.alp` lines 7768-7779).
**Parameters, in order** (from the file):

```
numberOfCopies    1            <- 1 copy = the order forks into exactly two entities
newEntity         (unset)      <- unset means the copy is the same entity type
changeDimensions, length, width, height, locationType, locationX, locationY, ...   (unset)
```

`numberOfCopies = 1` means "one extra entity", so the block emits on `out` and on `outCopy`. If a
model with a fork appears to stall at the join, check first that the copy leaves through `outCopy` and
does not run into a dead end - a `Split` whose `outCopy` has no destination strands half the flow and
the AND join downstream waits forever. Not observed in this model: the builder's `--sequential`
fallback exists for exactly this symptom, and the run proved it is not needed.

### 3.9 `Combine` - AND join

`Verified in AnyLogic`: `joinAssembly` released 232 orders in run A and 166 in run B, always matching
the sink count, so the join never deadlocked.

**Ports**: `in1`, `in2`, `out`. **Generic substitutes**: 1 wrapper with **3** references
(`1412336242935`, `1412336242936`, `1412336242937`).
**Parameters, in order**:

```
combineMode       self.ENTITY1     <- the joined agent is entity 1 (not a new entity)
newEntity         (unset)
changeDimensions, length, width, height, ...   (unset)
```

`combineMode = self.ENTITY1` keeps the first arrival as the surviving agent, which is what a
lead-time timestamp written on the order at release needs. `self.NEW_ENTITY` would create a third agent
with no history.

### 3.10 `Downtime` - the only failure/maintenance element in PML 8.9.10

`Verified in AnyLogic` (two instances, 225-226 events per year) and
`Verified from the library declaration` (class entry line 47705). 1 wrapper with 1 reference
(`1412336243196`), measured on 2 of 2 instances.

**Parameters, in order** (from the file):

```
activityType              self.ACTIVITY_MAINTENANCE   (or ACTIVITY_FAILURE)
resetAllFailures          (unset)
resetFailures             (unset)
triggerType               self.TRIGGER_CYCLIC         (or TRIGGER_SCHEDULE)
schedule                  (unset)                     <- read when triggerType is TRIGGER_SCHEDULE
totalTimeToOccurrence     (unset)                     <- no elapsed-time trigger exists
timeStartsAfterTaskEnd    (unset)
workingTimeToOccurrence   (unset)
cyclesToOccurrence        uniform_discr(1, 3)         <- "Cycles between occurrences"
customFirstOccurrence     (unset)
totalTimeToFirstOccurrence, workingTimeToFirstOccurrence   (unset)
cyclesToFirstOccurrence   uniform_discr(1, 3)
distanceToFirstOccurrence, distanceToOccurrence            (unset)
taskType                  self.TASK_DELAY (or TASK_SETUP) ...
```

Three facts that decide how a specification maps onto it:

1. **There are only two triggers**: `TRIGGER_CYCLIC` and `TRIGGER_SCHEDULE` (class default cyclic).
   A requirement written as "one stoppage every 3 months" has **no** elapsed-time trigger; it must be
   converted into cycles (`408 machines/year / 4 = 102`) or into a schedule. State the conversion - a
   cycle-triggered failure scales with volume, a time-triggered one does not.
2. **A suspension adds a cycle.** Quoted: "Resource unit counts each cycle of servicing other agents
   of any type. Suspending servicing work because of preemption increases the number of cycles." So
   `cyclesToOccurrence` and the shift calendar interact, and the resulting count must be predicted
   before it is called wrong (`troubleshooting.md` S5).
3. `onDowntimeTriggered` is an **action** - a statement list, never a condition
   (`troubleshooting.md` T2).

A `Downtime` reaches a pool through the pool's `downtimeSource` parameter, whose default
`DOWNTIME_LIST` means "list of Downtime blocks - new modern way" (library line 29448); the legacy
alternative is `DOWNTIME_RESOURCE_POOL_PROPERTIES`.

### 3.11 `Schedule` - model element, not a block

`Verified from the working project` (`workShift`, Mon-Fri 08:00-12:00 and 13:00-17:00) and
`Verified in AnyLogic` (the plant is idle at weekends and at lunch in the probe series).

Serialized under `<Schedules>` at class level, and the intervals are **milliseconds**, not clock
strings:

```xml
<Schedules>
  <Schedule>
    <ScheduleV2>
      <Intervals>
        <Interval><Start>392400000</Start><End>406800000</End><Value>true</Value></Interval>
        ...
      </Intervals>
      <Exceptions></Exceptions>
    </ScheduleV2>
  </Schedule>
</Schedules>
```

`406800000 - 392400000 = 14 400 000 ms = 4 h` - one of the two daily shift blocks. **Do not derive
these numbers by hand**: clone a schedule that already works and shift the intervals. The origin of
the millisecond axis is not documented in the library descriptor and has not been established here
(`Unverified`). What *is* verified is that the resulting pattern behaves as a Mon-Fri double shift when
a pool names it in `capacityScheduleOnOff`.

### 3.12 `Event` - the periodic console probe

`Verified in AnyLogic`: fired 52 times over the year, one block of text each time.

```xml
<Events>
  <Event>
    <Id>1796312620175</Id><Name><![CDATA[kpiProbe]]></Name>
    <X>400</X><Y>300</Y>
    <Label><X>10</X><Y>0</Y></Label>
    <PublicFlag>false</PublicFlag><PresentationFlag>true</PresentationFlag><ShowLabel>true</ShowLabel>
    <Properties TriggerType="timeout" Mode="cyclic">
      <Timeout Class="CodeUnitValue"><Code><![CDATA[168]]></Code>
               <Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit></Timeout>
      <Rate Class="CodeUnitValue"><Code><![CDATA[1]]></Code>
            <Unit Class="RateUnits"><![CDATA[PER_MINUTE]]></Unit></Rate>
      <Id>1796312620182</Id>
      <OccurrenceAtTime>false</OccurrenceAtTime>
      <OccurrenceDate>1795996800000</OccurrenceDate>
      <OccurrenceTime Class="CodeUnitValue"><Code><![CDATA[0]]></Code>
                      <Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit></OccurrenceTime>
      <RecurrenceCode Class="CodeUnitValue"><Code><![CDATA[168]]></Code>
                      <Unit Class="TimeUnits"><![CDATA[HOUR]]></Unit></RecurrenceCode>
      <Condition><![CDATA[false]]></Condition>
    </Properties>
    <Action><![CDATA[ traceln(...); ]]></Action>
  </Event>
</Events>
```

Points worth copying: `TriggerType="timeout"` + `Mode="cyclic"` + `Timeout` = `RecurrenceCode` = the
probe interval; `<Action>` is a **statement list** (the same action rule as `on*`); `traceln(...)`
writes to the run console, which is the only channel a PLE run exposes to a reader.

This block is what makes every "is the queue non-stationary" question checkable *after* the run
(`troubleshooting.md` section 3). Put one in **every** model with a horizon longer than a few hours,
and make it print raw counters rather than formatted conclusions.

---

## 4. The suspension pair, in one place

The single most consequential configuration in this repository. `Verified from the library
declaration` and `Verified in AnyLogic`.

**On the `Service`** (and identically on `Seize`):

| Parameter | Value | Panel label | Default |
|---|---|---|---|
| `suspendResumeEntities` | `true` | "Auto suspend/resume agents" | `true` |
| `taskPreemptionPolicy` | `self.PP_SEIZE_ANY_RESOURCE` | "Task preemption policy" | `self.PP_NO_PREEMPTION` |

**On the `ResourcePool`**: leave `endOfShiftTaskMayPreemptOtherTasks = true` (default).

**Why both are needed.** The End-of-shift task (`ResourceUnitEndOfShiftTask`, library line 86495) can
only take a unit away from an entity whose own task is interruptible. `PP_NO_PREEMPTION` says "The
unit task cannot be interrupted by any high priority task", so the delay runs to completion past the
shift end. `suspendResumeEntities` is the flag that suspends the agent *inside* the block and resumes
it - and it is hidden for the three policies that never suspend.

**What the run proved** (`Verified in AnyLogic`, run B): the pair was added to 16 Services and nothing
else changed. Constraint utilisation 66.5 % -> 93.3 %, its queue 2 -> 49 and rising, throughput
232 -> 166 machines/year. Without the pair, a one-shift plant silently runs 24 hours a day and
over-reports output by 40 %. Full analysis: `SHIFT_AWARE_PROCESSING.md` sections 8-9.

**What is still not proven**: whether the resumed operation keeps its remaining time or restarts the
delay. Utilisation and throughput are consistent with either. The experiment that answers it is
`SHIFT_AWARE_PROCESSING.md` section 6 - one 12-hour operation, four log lines.

---

## 5. Ports, in one table

`Verified from the working project` and `catalog/STRUCTURE.md` section 6. Only these names exist; a
connector naming anything else was never observed here.

| Class | ports |
|---|---|
| `Source` | `out` |
| `Sink` | `in` |
| `Queue` | `in`, `out` |
| `Delay` | `in`, `out` |
| `Service` | `in`, `out`, `outPreempted`, `outTimeout` |
| `Seize` | `in`, `out`, `outTimeout` |
| `Release` | `in`, `out` |
| `SelectOutput` | `in`, `outT`, `outF` |
| `Split` | `in`, `out`, `outCopy` |
| `Combine` | `in1`, `in2`, `out` |
| `Conveyor` | `in`, `out` |
| `MoveTo` | `in`, `out` |
| `RackStore`, `RackPick` | `in`, `out` |
| `PedSource` | `out` |
| `PedSink` | `in` |
| `PedService`, `PedWait`, `PedGoTo` | `in`, `out` |
| `PedSelectOutput` | `in`, `out1`, `out2` |

A connector means "these two ports meet", not "flow goes this way"; `smallfactory` and `JOB SHOP`
write the same connector in opposite element order and both are legal (`catalog/STRUCTURE.md`
section 6).

---

## 6. Still no instance here (`Unverified`)

Do not hand-author these from the descriptor without the four conditions of `CLINE_RULES.md` section 5
and a named open gate:

`TimeMeasureStart`, `TimeMeasureEnd`, `Hold`, `Wait`, `Match`, `Batch`, `Unbatch`, `Assembler`,
`ResourceAttach`, `ResourceDetach`, `ResourceSendTo`, `ResourceTaskStart`, `ResourceTaskEnd`,
`SelectOutput5`, `Enter`, `Exit`, `PlainTransfer`, `Dropoff`, `Pickup`, `RestrictedAreaStart/End`,
`RackSystem`, and every system-dynamics element.

The cheapest way to remove an entry from this list is one small project built by hand in the IDE and
run once, exactly as `TelaioTech_ASIS.alp` removed seven of them.

## Related

- `catalog/STRUCTURE.md` - the generated schema contract this file does not replace
- `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` - which blocks, wired how, with failure modes
- `SHIFT_AWARE_PROCESSING.md` - the shift/preemption mechanism in full
- `troubleshooting.md` - the failures these serializations exist to avoid
- `DONOR_ACQUISITION_GUIDE.md` - how the donor that produced section 3 came to exist






