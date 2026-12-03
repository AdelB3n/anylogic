# AnyLogic implementation cookbook

Practical patterns for the generator. Every pattern states where its evidence comes from and whether it has
been demonstrated. **No pattern here may be used to write XML that was not first observed in a real
`.alp`** (`CLINE_RULES.md` section 4-5).

Evidence vocabulary (see `README.md`): `Verified from templates`, `Verified in AnyLogic`,
`Verified from the library declaration`, `Verified from generated Java`, `Unverified`.

The schema itself is not restated here - `catalog/STRUCTURE.md` is the contract. This file is "which
blocks, wired how, with which values".

---

## P1. Single-path process with a resource

**Use case.** One arrival stream, one queue, one server group, one exit. The default shape for any
"customers arrive, wait, get served, leave" specification.

**Required blocks** (`Verified from templates`, `JOB SHOP` + `smallfactory`): `Source`, `Queue`, `Seize`,
`Delay`, `Release`, `Sink`, `ResourcePool`. Note `Service` does **not** exist in this library
(`catalog/STRUCTURE.md` section 13), so the service is the Seize/Delay/Release triple.

**Configuration.**

| Block | Parameter | Value |
|---|---|---|
| `Source` | `arrivalType` | a `CodeValue` expression, e.g. an interarrival draw |
| `Source` | entity type | `EntityCodeValue` pointing at the agent class created |
| `Queue` | capacity | explicit number, never left to a default that hides a bottleneck |
| `Seize` | `capacity` | 1 (or the pool size) |
| `Seize` | `maximumCapacity` | `true` - keeps the wait line in `Queue` (`queues_resources_routing.md` s.1) |
| `ResourcePool` | capacity | number of servers in the group |
| `Delay` | `delayTime` | distribution expression, `CodeUnitValue` if the unit must be explicit |
| `Release` | resource | the same `ResourcePool` the `Seize` acquired |

**Connections** (`Verified from templates`, `catalog/STRUCTURE.md` section 6):
`Source.out -> Queue.in`, `Queue.out -> Seize.in`, `Seize.out -> Delay.in`, `Delay.out -> Release.in`,
`Release.out -> Sink.in`.

**Java.** None required. If a KPI needs a per-entity timestamp, that is P13.

**Expected behaviour.** Every created agent leaves through `Sink`; queue length returns to zero between
arrivals when utilisation < 1; resource utilisation satisfies `rho` from
`simulation_fundamentals.md` section 4.

**Validation.** Agent conservation (created = sunk + in system); `Sink` count > 0; utilisation plausible;
no block with a permanently blocked `out`.

**Failure modes.** (a) `Seize` with an unbounded wait list empties the `Queue` and breaks queue-length
KPIs; (b) `Release` pointing at a different pool than `Seize` never frees the resource - utilisation stays
at 1 and the system deadlocks; (c) `Source` with a `Double` value where a `CodeValue` expression was
intended, producing a constant interarrival silently.

---

## P2. Conveyor flow

**Use case.** Material handling between two points without a server: parts travel on a conveyor.

**Required blocks** (`Verified from templates`, `smallfactory`: 4 blocks, 3 connectors): `Source`, `Queue`,
`Conveyor`, `Sink`.

**Connections.** `Source.out -> Queue.in`, `Queue.out -> Conveyor.in`, `Conveyor.out -> Sink.in`.

**Ports.** `Conveyor` has exactly `in` and `out` (`catalog/STRUCTURE.md` section 6).

**Failure modes.** Treating a conveyor as a delay and expecting a resource to be acquired - it has no
resource; and inventing a `Conveyor.out2`, which is not in the vocabulary.

---

## P3. Job shop: several stations, resources and transport

**Use case.** Parts visit several stations, each with its own resource pool, and are moved between them.

**Required blocks** (`Verified from templates`, `JOB SHOP`: 5 classes, 16 blocks, 11 connectors, 3
`ResourcePool`s): `Source`, `Queue`, `Seize`, `Delay`, `Release`, `MoveTo`, `RackStore`, `RackPick`,
`Sink`, plus one `ResourcePool` per station.

**Connections.** Per station `Queue -> Seize -> Delay -> Release`; between stations `MoveTo`
(`MoveTo.in`, `MoveTo.out`); storage at a station via `RackStore` / `RackPick` (`in`/`out`).

**Observed structure worth copying** (`Verified from templates`): `smallfactory` writes a connector with
the *receiver* on the `Source` side (`Queue.in <- Source.out`), while `JOB SHOP` writes the emitter on the
`Source` side (`Source.out -> MoveTo.in`). Both are legal: **a connector means "these two ports meet", not
"flow goes this way"** (`catalog/STRUCTURE.md` section 6).

**Failure modes.** (a) duplicate connector names - the documented defect that produced five
`Duplicate name` errors, prevented by the unique-block-name gate; (b) a connector naming a block that was
renamed afterwards, because `<ItemName>` is resolved **by name**; (c) a `MoveTo` whose destination is a
`RackStore` that is already full - no capacity is checked by the connector.

---

## P4. Pedestrian flow

**Use case.** People walk through a space: airport terminal, station, shop floor with walking time.

**Required blocks** (`Verified from templates`, `Airoport`: 2 classes, 8 blocks, 8 connectors, time unit
**Minute**): `PedSource`, `PedService`, `PedWait`, `PedGoTo`, `PedSink`.

**Ports** (`catalog/STRUCTURE.md` section 6): `PedSource.out`; `PedService.in`/`out`;
`PedWait.in`/`out`; `PedGoTo.in`/`out`; `PedSink.in`.

**Configuration notes.** The pedestrian library needs a physical space (a level and markup in the
presentation). `Airoport` carries that presentation; a generated pedestrian model should clone the
template rather than draw a space from scratch (`animation_and_visualization.md` section 4).

**Connections.** `PedSource.out -> PedService.in`, and so on; `PedGoTo` needs a target (a node or area),
which is presentation-level configuration, not a connector.

**Status.** `Verified from templates` for the structure; `Unverified` for generation - no pedestrian model
has been generated here.

**Failure modes.** Mixing `Ped*` blocks with process-library blocks in one flow (no observed connector
between the two families); placing a `PedGoTo` with no target; forgetting the space, which builds but
produces no walkable area.

---

## P5. Pedestrian branching

**Use case.** Pedestrians choose between two destinations (gates, security lines).

**Required blocks** (`Verified from templates`, `Airoport`): `PedSelectOutput`, exactly **1** instance in
the whole library.

**Ports.** `in`, `out1`, `out2` - the closed vocabulary (`catalog/STRUCTURE.md` section 6). There is no
`out3` in this library.

**Status.** `Unverified` beyond the observed instance: the exit *conditions* configured in `Airoport` have
not been studied for this base.

---

## P6. Conditional routing with `SelectOutput` (process library)

**Use case.** Shortest-queue routing, priority branching, balking.

**Status.** `Verified in AnyLogic` for the two instances in `generated/Supermarket/` - gate G1 passed on
2026-12-03 (81 of 299 agents, 27.1 %, no exception). `catalog/STRUCTURE.md` section 13 still records
`SelectOutput` as **absent from `templates/`**, so those blocks are hand-authored against the library
declaration, allowed only by the exception in `CLINE_RULES.md` section 5. Verified is a property of the
experiment, not of the recipe: a new instance must be run before its route can be believed.

**Library identity** (`Verified from the library declaration`, `ProcessModelingLibrary.jar ->
library.xml`): class `<Id>` `1273570417359`, `<Generic>true</Generic>`, generic parameter id
`1412336242931`, ports `in` (`1273570424181`), `outT` (`1273570461036`), `outF` (`1273570474900`), and
nine variables - one `PlainVariable` (`conditionValue`) plus eight `Parameter`s.

**Parameter list, exactly and in order:**

```
conditionIsProbabilistic, condition, probability, onAtEnter, choiceIsVolatile,
onEnter, onExitTrue, onExitFalse
```

**Mandatory values for any state-reading or random condition:**

| Parameter | Value | Why |
|---|---|---|
| `conditionIsProbabilistic` | `false` | the condition is a decision, not a probability draw |
| `condition` | `CodeValue` expression over `agent` | the routing rule |
| `choiceIsVolatile` | `true` | suppresses the second evaluation (defect 4) |

**Failure modes.** Defect 3 (a `PlainVariable` in `<Parameters>` rebounds the whole list, so the block
falls back to `probability = 0.5` and sends everyone down `outT`) and defect 4 (non-volatile condition
aborts the run). Both are documented with the exact error text in `queues_resources_routing.md` section 3.

**G1 is closed; `app validate` is not.** G1 proved the markup works at run time. What is still missing is a
donor: a genuine `SelectOutput` in `templates/` would move the pattern to `Verified from templates` and let
`python -m app validate` pass on the supermarket, which it currently cannot (`specifications/supermarket.md`
D3). One `.alp` containing the block is still the cheapest remaining step - see `VALIDATED_PATTERNS.md`
section E.

---

## P7. Model parameters on the root class

**Use case.** Every number of the model in one editable place.

**Structure** (`Verified from templates`, `catalog/STRUCTURE.md` section 3):

```
<Variables>
  <Variable Class="Parameter">
    <Id>1684800634904</Id>
    <Name><![CDATA[AdEffectiveness]]></Name>
    <Properties SaveInSnapshot="true" ModificatorType="STATIC">
      <Type><![CDATA[double]]></Type>
      <UnitType><![CDATA[NONE]]></UnitType>
      <DefaultValue Class="CodeValue"><Code><![CDATA[0.01]]></Code></DefaultValue>
    </Properties>
  </Variable>
</Variables>
```

**Three traps** (`Verified from templates`, same section): there is **no** class-level `<Parameter>` tag;
the type lives in `Properties/Type`; the default lives in `Properties/DefaultValue` and uses the same value
encoding as block parameters.

**Status.** `Verified from templates` (10 declarations across the library).

---

## P8. Agent population with replication

**Use case.** N independent agents (consumers, households, equipment units).

**Structure** (`Verified from templates`, `market`, `catalog/STRUCTURE.md` section 7): an
`<EmbeddedObject>` whose `ActiveObjectClass` points at a model-local class, with
`ReplicationFlag = true`, `Replication` a `CodeValue`, `CollectionType = ARRAY_LIST_BASED`.

**Trap.** `ReplicationFlag` decides whether the element is a population; `Replication` is present with a
default of `100` even when the flag is `false`, so reading the value alone misclassifies every block as a
population of 100.

**Status.** `Verified from templates`; generation `Unverified`.

---

## P9. Statechart-driven agent behaviour

**Use case.** An agent whose behaviour depends on its state (consumer adoption, equipment condition).

**Structure** (`Verified from templates`, `market`, `WOM`; `catalog/STRUCTURE.md` section 8): a set of
`StatechartElement` entries inside `<StatechartElements>`, referenced through `<StatechartReference>`.
There is **no `<Statechart>` tag**. States, transitions and the chart frame are all `StatechartElement`
entries distinguished by their inner structure.

**Status.** Structure `Verified from templates` (2 references in the entire library); semantics
`Unverified` - book chapter 7 has not been studied (`statecharts_and_agent_behavior.md`).

**Failure modes.** Inventing a `<State>` or `<Transition>` tag; assuming a composite or history state is
representable because the book describes it - no donor here contains one.

---

## P10. Experiment configuration

**Use case.** Every model.

**Structure** (`Verified from templates`, `catalog/STRUCTURE.md` section 10): `SimulationExperiment` with
`ActiveObjectClassId` pointing at the root class `<Id>`, `RandomNumberGenerationType = fixedSeed`,
`SeedValue`, and `ModelTimeProperties` with `StopOption` and `FinalTime`.

**Rules.**

- `ActiveObjectClassId` must match a real class id - it is a level-1 gate.
- `FinalTime` is in the model's `<ModelTimeUnit>`; changing the unit without rescaling it changes the
  horizon silently.
- **`StopOption` must be read by full XML path, never by tag name** (`Verified from templates`,
  2026-12-03). Every `.alp` in `templates/` contains **two** nodes called `StopOption`:

  | XPath | Value | Files |
  |---|---|---|
  | `/AnyLogicWorkspace/Model/RunConfiguration/ModelTimeProperties/StopOption` | `Stop at specified time` | 7 of 7 (six templates plus `Airoport.original.alp`) |
  | `/AnyLogicWorkspace/Model/Experiments/SimulationExperiment/ModelTimeProperties/StopOption` | `Never` (5 of 6) or `Stop at specified date` (`smallfactory`) | 6 of 6 |

  A tag-name search therefore returns two opposite answers per file, and section 10 of
  `catalog/STRUCTURE.md` reports only the second one. **The `Experiments/SimulationExperiment` node is
  the one that governs a `Simulation` run** (`Verified from generated Java`, 2026-12-03): AnyLogic
  compiles that value into a `setStopTime(...)` call inside `Simulation.setupEngine`, and with `Never`
  it emits no stop condition at all, while the `RunConfiguration` value goes into a separate
  `RunConfiguration` class that `Simulation.java` and `Main.java` never reference. Evidence, and the
  caveat that no clock has yet been watched, is in `SHIFT_AWARE_PROCESSING.md` section 5.1. Until a
  run confirms it, the generator still writes neither node.
- `<FinalTime>` alone does not make a long horizon reachable. `Verified from generated Java`: with the
  editor default, `Simulation.setupEngine` emits `setRealTimeMode(true)` and `setRealTimeScale(1.0)`,
  and every `.alp` on this machine resolves to `ExecutionMode = realTimeScaled`. A 8 760-hour horizon
  at scale 1.0 is a year of wall clock. An experiment that is meant to be run needs execution mode
  "as fast as possible" as well - the XML for that setting has no donor yet.
- Only `SimulationExperiment` exists in this library. Parameter-variation, calibration and optimisation
  experiments are described in `Manual-derived` (manual p.119-131, 182-186) but have **no donor here** -
  `Unverified`.

---

## P11. Cloning a block

**Use case.** Every generated block.

**Procedure** (`Verified from templates`, `catalog/STRUCTURE.md` sections 4, 11).

1. Pick a donor instance of the same class from `templates/`.
2. Copy the `<EmbeddedObject>` **together with** its `<GenericParameterSubstitute>` - "a clone without it
   is not a legal instance". `GenericParameterSubstituteReference` and `TableReference` occur at an
   identical rate in every template for exactly this reason.
3. Give it a **unique `<Id>`** and a **unique `<Name>`** inside its class.
4. Set only parameters whose encoding was observed (`CodeValue`, `CodeUnitValue`, `Double`,
   `EntityCodeValue`). A parameter left with only `<Name>` is *unset*; do not invent a value.
5. Re-point connectors by editing all four reference elements - blocks are referenced **by name**.

**Gate that must pass afterwards.** well formed / unique ids / unique block names / references resolve /
ports legal / experiment target (`catalog/STRUCTURE.md` section 14).

---

## P12. Entity timestamps for lead time (no `TimeMeasure*` available)

**Use case.** "How long did a customer spend in the system" without the `TimeMeasureStart` /
`TimeMeasureEnd` blocks, which this library does not contain (`catalog/STRUCTURE.md` section 13).

**Book precedent** (`Book-derived`, book p.47): each entity measures its time in the system by taking a
timestamp at entry and comparing it with the current time at exit. That is the mechanism to implement,
not a library block.

**Implementation.** A variable on the entity class (or a `CodeValue` in `Source.onExit` writing the entry
time) plus a `Delay.onExit` / `Sink.onEnter` action that accumulates the difference. Both hooks exist in
this library (`onExit` on `Source` and `Delay`, `catalog/STRUCTURE.md` section 5).

**Status.** `Verified from templates` since 2026-12-03 for the **hook markup**, `Unverified` for
generation. The earlier statement that "no template configures a hook" was wrong: four action hooks
carry Java code in two templates, read directly out of the files:

| File | Block | Hook | Code |
|---|---|---|---|
| `Airoport.alp` | `PedSource.pedSource` | `onExit` | `isBusiness(ped);` |
| `Airoport.alp` | `PedGoTo.pedGoToEnd` | `onExit` | `if ped.Business:` (multi-line body) |
| `JOB SHOP.alp` | `RackStore.StoreRawMaterial` | `onExit` | `if( self.queueSize() == 0 )  unloadingDelay.stopDelayForAll();` |
| `JOB SHOP.alp` | `Delay.unloadingDelay` | `onEnter` | `sourcePalette.inject(16);` |

So `onEnter` / `onExit` code **is** cloneable, and it is cloneable in two block families. Two
cautions the new evidence adds: one of the four is multi-line, so a single-line `<Code>` copy
assumption is wrong, and none of the four is a `TimeMeasure`-style accumulate-difference pattern, so
the *content* of P12 is still unproven even though its *container* is now observed. Hooks on
`Service` that matter for the shift work (`On task suspended`, `On task resumed`,
`On task terminated`) are described in `SHIFT_AWARE_PROCESSING.md` section 2 and have no donor yet.

---

## P13. Blocked plan instead of a workaround

**Use case.** The specification needs a block class the library does not contain.

**Behaviour** (`Verified from templates` in code: `app/planner.py`, `scripts/New-ModelFromTemplate.ps1`):
the planner sets `plan.blocked`, writes `PLAN.md` containing
`BLOCKED - the library cannot express the whole specification` plus the unmapped requirement, and exits
**2**. Nothing is written into `generated/<model>/` except the plan.

**Why this is the correct pattern** (`Book-derived`, book p.6): workarounds are ugly and their source is the
inability to express the phenomenon within the chosen language at the required abstraction level. A blocked
plan is the honest engineering answer to that situation.

**Do not** replace a blocked plan with a hand-written block unless the four conditions of `CLINE_RULES.md`
section 5 hold (no donor on the machine, declaration quoted from `library.xml`, exact parameter list, and a
gate that re-reads the file), and a named human gate is left open.

---

## P14. Telling an empty `.alp` from a populated one

**Use case.** A project was reported as "built" and exists at the expected path. Before any claim
about it - a donor, a generated model, a colleague's file - check that it contains a model. A file
that compiles proves nothing: an empty project builds cleanly.

**Three checks, in order of cost** (all `Verified in AnyLogic`/`Verified from generated Java`,
2026-12-03, on `templates/PmlDonor1/PmlDonor1.alp`):

| # | Check | Empty shell looks like | Populated model looks like |
|---|---|---|---|
| 1 | `python tools/alp_inspect.py <file>` | `Main :: blocks=0`, `(no EmbeddedObjects)`, `(no Connectors)` | `blocks=N` plus a parameter dump per block |
| 2 | `RequiredLibraryReference` list | no `com.anylogic.libraries.processmodeling` | `processmodeling` present as soon as one process-library block exists (`smallfactory`, `JOB SHOP`) |
| 3 | `.AnyLogicPLE\Workspace8.8\<model>.alp_BUILD\src.generated\<pkg>\Main.java` | `class Main extends Agent` with `_STATECHART_COUNT_xjal = 0`, one `level`, no block fields | one field per block, `_createPersistentElementsBP0_xjal()` body non-empty |

**Why check 2 is the cheapest tell.** AnyLogic adds the process-library reference by itself when the
first PML block is dropped. Its absence is a stronger statement than any text search for element
names, because it cannot be produced by any name that was simply spelled differently.

**What this also gives.** The generated sources under `.alp_BUILD\src.generated\` are a free read of
what the engine will be told at start-up: `setStopTime`, `setRealTimeMode`, `setStartDate`,
`setTimeUnit`. That is how the `StopOption` question in P10 was settled without a run. It cannot show
what the clock did afterwards, so it never substitutes for `Verified in AnyLogic`.

**Do not** infer "the model is fine" from a successful build. `Generate build sources "<model>.alp"`
in `.AnyLogicPLE\Workspace8.8\.metadata\.log` records a compile, not content.

---

## P15. Shift-aware processing - a Service on a working calendar

**Use case.** The plant works one shift, and an operation that does not finish by 17:00 must stop and
resume next morning. This is the single most consequential pattern in this repository: get it wrong and
the model silently works 24 hours a day (`troubleshooting.md` S1).

**Required elements** (`Verified in AnyLogic`, 17 instances, two 8 760 h runs):

1. one `Schedule` element on the root class - `workShift`, Mon-Fri 08:00-12:00 and 13:00-17:00;
2. one `ResourcePool` per department that **names** it: `capacityDefinitionType =
   self.CAPACITY_SCHEDULE_ON_OFF`, `capacityScheduleOnOff = workShift`, `capacityOnValue = <headcount>`;
3. one `Service` per stage with the suspension pair (below).

**The pair, on every `Service`** (and identically on `Seize`):

| Parameter | Value | Default | Effect of leaving the default |
|---|---|---|---|
| `suspendResumeEntities` | `true` | `true`, but hidden for the non-suspending policies | agent is not suspended inside the block |
| `taskPreemptionPolicy` | `self.PP_SEIZE_ANY_RESOURCE` | `self.PP_NO_PREEMPTION` | the delay runs to completion past the shift end |

**Wiring.** `Source.out -> Service.in -> ... -> Sink.in`; each `Service` names its pool in
`resourceSets`. A `Queue` in front of a `Service` is optional - `maximumCapacity = true` makes the
`Service` queue the agent itself, so an explicit `Queue` is only needed when the specification asks for
a visible buffer.

**Why the pair is not optional** (`Verified in AnyLogic`, two runs one parameter apart):

| | 1 of 17 Services suspended | 17 of 17 suspended |
|---|---|---|
| `electrical` utilisation | 66.5 % | 93.3 % |
| `electrical` queue | flat at 2 all year | 0 -> 49 monotone |
| throughput, machines/year | 232 | 166 |
| `finalAssembly` utilisation (68 h task) | 31.3 % | 77.2 % |

The distortion is proportional to `delay / shift-block length`, so the longest operations are the ones
that reveal it. An operation shorter than one shift block is unaffected - which is why a model can look
half-right and still be wrong.

**Configuration traps.**

- The suspension switches live in the **Service**, not in the `ResourcePool`. Putting the schedule on
  the pool only makes the unit unavailable; it does not stop the operation.
- Leaving `taskMayPreemptOtherTasks` unset is fine (default `true`); do **not** set it to `false` to
  "protect" long jobs - that reintroduces the 24-hour plant.
- `suspendResumeEntities` is `true` by default, so the *policy* is the parameter that actually
  decides; both are written anyway, because the default is invisible in the file.
- The resumed operation's clock behaviour (remaining time vs restart) is still `Unverified`
  (`SHIFT_AWARE_PROCESSING.md` 8.4).

**Gate.** a `Service` in a model with a schedule that lacks either parameter is a build error
(`tools/build_telaiotech.py`, `validate()`).

---

## P16. Fork and AND-join

**Use case.** One order becomes two sub-assemblies that are processed in parallel and joined before the
next stage. This is the only pattern in this repository whose markup had **no donor at all** when it was
first written; it is now `Verified in AnyLogic` (two full runs, 232 and 166 joins, never a deadlock).

**Required blocks** (`Verified from the working project`): `Split` 1, `Combine` 1.

**Ports.** `Split`: `in`, `out`, `outCopy`. `Combine`: `in1`, `in2`, `out`.

**Connections.**

```
<stage before> .out     -> split.in
split.out               -> <branch A first block>.in
split.outCopy           -> <branch B first block>.in
<branch A last block>.out -> join.in1
<branch B last block>.out -> join.in2
join.out                -> <stage after>.in
```

**Mandatory parameter values.**

| Block | Parameter | Value | Why |
|---|---|---|---|
| `Split` | `numberOfCopies` | `1` | one extra entity: emits on `out` **and** `outCopy` |
| `Combine` | `combineMode` | `self.ENTITY1` | the joined agent is the first arrival, so any variable written on the order at release survives (this is what a lead-time timestamp needs) |

**Generic substitutes.** `Split` needs **2**, `Combine` needs **3**. Copy them with the block.

**Failure modes.**

- `outCopy` with no destination: the copy is stranded, the join waits forever, and the run stalls
  without an exception. This is the symptom the `--sequential` no-fork fallback exists for; check for it
  before rewriting the model in series.
- `combineMode = self.NEW_ENTITY` creates a third agent with no history: every per-entity KPI written at
  release is lost at the join.
- A copy that is a different entity type needs `newEntity` set, which is unset here.

**What the run proves and does not.** `Verified in AnyLogic`: the fork fed both branches and every
`Combine` release matched a `Sink` arrival (232 = 232 in run A, 166 = 166 in run B, so no agent was
duplicated or lost at the join). It does not prove any timing property of the join, and it says nothing
about `Batch`, `Unbatch`, `Match` or `Assembler`, which have no instance here.

## P17. Cycle-triggered maintenance and failures (`Downtime`)

**Use case.** "The booth is maintained every 1-3 processing cycles" or "the line stops once every three
months". Both are `Downtime` on a pool; the only difference is which trigger.

**Required elements** (`Verified in AnyLogic`, 225-226 events/year over two runs): one or more
`Downtime` blocks on the class, and a `ResourcePool` whose `downtimeSource` stays at its default
`DOWNTIME_LIST` ("list of Downtime blocks - new modern way").

**Configuration, cycle trigger:**

```
activityType          self.ACTIVITY_MAINTENANCE     (or ACTIVITY_FAILURE)
triggerType           self.TRIGGER_CYCLIC
cyclesToOccurrence    uniform_discr(1, 3)          (or a number)
cyclesToFirstOccurrence  uniform_discr(1, 3)
taskDuration          0.5   (HOUR, as a CodeUnitValue)
taskType              self.TASK_DELAY
onDowntimeTriggered   boothMaintenances++;          <- a STATEMENT, not a condition
```

**Configuration, calendar trigger:** `triggerType = self.TRIGGER_SCHEDULE` plus a `schedule`.
There is **no elapsed-time trigger** - if the requirement is "every 2 190 hours", convert it
(`408 machines/year / 4 = 102 cycles`) or attach a schedule, and say which.

**Do the arithmetic before the run.** Two interactions make the event count surprising:

1. **Suspension adds cycles.** With the P15 pair on, an 8 h operation on 4 h shift blocks is suspended at
   nearly every boundary, so the cycle counter advances roughly twice per unit of work. Measured: 226
   maintenance events for 238 paintings where `uniform_discr(1,3)` alone predicts about 119.
2. **A cycle trigger scales with volume, a time trigger does not.** A model that ships fewer machines
   than planned will fire fewer cycle-triggered failures, so "6 failures instead of 4" can be a
   consequence of a throughput gap rather than a wrong interval.

**Failure modes.** (a) a boolean expression in `onDowntimeTriggered` - four compile errors, none naming
the parameter (`troubleshooting.md` T2); (b) `taskDuration` written without a unit; (c) expecting
`Failure` to exist - the class is `Downtime` and there is no `Failure` in PML 8.9.10.

---

## P18. Periodic console probe and KPI instrumentation

**Use case.** A one-year run in which the only available output channel is the run console. Without a
periodic probe, a single final block cannot show whether the system ever reached a steady state, and
almost every deviation in this repository was diagnosed from a *series*, not a final number.

**Required elements** (`Verified in AnyLogic`, 52 firings per year): one `Event`, `TriggerType="timeout"`,
`Mode="cyclic"`, `Timeout` = `RecurrenceCode` = the probe interval (`168` HOUR = one week),
`<Action>` a statement list that prints raw counters with `traceln(...)`.

**What to print, and why each line exists** (the whole point is that each line is a *test*):

| Line | What it detects when it is wrong |
|---|---|
| `released` and `released/month` | the arrival expression or the horizon - nothing downstream matters if this is off |
| `shipped` and `throughput/month` | the capacity ceiling; compare with `installed hours / work content` |
| `wip = released - shipped` | an unbounded backlog, i.e. an oversaturated system rather than a steady state |
| `leadTime mean` in hours **and** calendar days | a unit error, and together with `wip` the Little's-law check |
| `util%` per constrained pool | work content not being charged (`troubleshooting.md` S1) |
| `queue` length per pool | a flat queue in front of a stage loaded above 100 % (S3) |
| event counters (maintenance, failures, cycles) | trigger type and cycle counting (S5) |

**Two instrumentation rules**, both learned by failing:

1. **A timestamp belongs on the entity, not in a shared queue.** `tEntry.addLast(...)` at the source and
   `removeFirst()` at the sink pair the oldest release with the next exit, which is only correct for a
   strictly FIFO flow. With a fork/join, a rework loop or independent servers the pairing is a
   permutation, and Little's law exposes it: run B reported WIP 245 against `lambda x W` = 54.7
   (`troubleshooting.md` S4).
2. **Print counters, not conclusions.** `String.format` on a ratio is fine; deciding in the probe that
   "utilisation looks healthy" is not, because the probe then hides the series the next reader needs.

**Cheap extra**: a trace every 25th exit (`shippedCount % 25 == 0`) gives a second, independent series
of timestamps in the log, which is what made it possible to see that run A's shipping rate was rising
even while its cumulative mean barely moved.

**Failure modes.** A probe whose `<Action>` is an expression; an interval written without a unit; a probe
that reads a block field the library was not declared for - the compile error then points at the
`Event`, not at the missing library (`troubleshooting.md` T1).

---

## What this cookbook deliberately does not cover



- `Batch`, `Unbatch`, `Match`, `Assembler`, `Hold`, `Wait`, `TimeMeasureStart`, `TimeMeasureEnd`,
  `StatisticsContinuous`, `StatisticsDiscrete`, `ResourceUnit`, `ResourceAttractor`, `ResourceAttach`,
  `ResourceDetach`, `SelectOutput5`, `Enter`, `Exit`: **no instance in this repository**, so any pattern
  would be invented. Use `PML_BLOCK_REFERENCE.md` section 6 as the list of what to acquire next.
- System dynamics markup: no template contains any.
- Multi-method models: representable in principle, never observed here.

### Correction 2026-12-03 (second) - seven of those classes now have a working instance

The bullet list above used to include `Split`, `Combine`, `Schedule`, `Event`, `Service`, `SelectOutput`
and `Downtime`. All seven are now `Verified in AnyLogic` through `TelaioTech_ASIS.alp`: 17 `Service`,
8 `SelectOutput`, 1 `Split`, 1 `Combine`, 2 `Downtime`, 1 `Schedule`, 1 `Event`, compiled and run for
8 760 model hours twice. Their patterns are P15-P18 above and their serializations are
`PML_BLOCK_REFERENCE.md`. The file itself is therefore the donor for those classes on this machine -
`DONOR_ACQUISITION_GUIDE.md` section 0 records the status change.

What has not changed: a *new* instance of any of them still has to be run before its behaviour is
`Verified in AnyLogic`. Verified is a property of the experiment, not of the recipe (P6 says the same
about `SelectOutput`).

### Correction 2026-12-03 - "absent from the library" is wrong; the right phrase is "absent from the templates"

The list above said "absent from the library". The installed library descriptor
(`ProcessModelingLibrary.jar -> library.xml`, 87 040 lines) declares, at class-entry level, `Source`,
`Sink`, `Delay`, `Queue`, `SelectOutput`, `SelectOutput5`, `Hold`, `Match`, `Split`, `Combine`,
`Assembler`, `MoveTo`, `ResourcePool`, `Seize`, `Release`, **`Service`**, `ResourceSendTo`,
`ResourceTaskStart`, `ResourceTaskEnd`, **`Downtime`**, `Enter`, `Exit`, `Batch`, `Unbatch`,
`Dropoff`, `Pickup`, `RestrictedAreaStart/End`, **`TimeMeasureStart`**, **`TimeMeasureEnd`**,
`ResourceAttach`, `ResourceDetach`, `RackSystem`, `RackStore`, `RackPick`, `Conveyor`, `PMLSettings`,
**`Wait`**, `SelectOutputIn`, `SelectOutputOut`, `PlainTransfer`, `InputBlock`, `OutputBlock`.

Three consequences, none of which changes the rule that no XML may be invented:

1. The blocker is a **missing donor**, not a missing capability. One real `.alp` containing the
   classes is enough to make them cloneable - see `DONOR_ACQUISITION_GUIDE.md`.
2. There is **no class named `Failure`** in PML 8.9.10. The element is `Downtime`, and `ResourcePool`
   parameter `downtimeSource` chooses between "List of Downtime blocks - new modern way" (the
   default) and "ResourcePool properties - simplified legacy way" (line 29448 of the descriptor).
   `.clinerules` 4.4 and `catalog/STRUCTURE.md` section 13 both say `Failure`; read `Downtime`.
3. `Schedule`, `Event` and the statistics elements are **core AnyLogic elements**, not PML classes:
   `com/anylogic/objectmodel/elements/graphical/schedule/` and `.../graphical/event/`. They are
   captured from a project the same way, but a search for their class name inside
   `ProcessModelingLibrary.jar` will always come back empty and proves nothing.

One entry of the original list also changes status: **action code** (`onEnter`, `onExit`, ...) is
configured in four hooks across two templates (table in P12), so the markup is cloneable; what is
still unproven is a `TimeMeasure`-style accumulate-difference body. No template uses `Schedule`,
`Service`, `Downtime`, `SelectOutput` or `Event` as a block, so those five have no donor at all.
Stage 2B (2026-12-03) inspected the project that was supposed to change exactly this:
`templates/PmlDonor1/PmlDonor1.alp` contains zero elements, so all five are still without a donor
(`DONOR_ACQUISITION_GUIDE.md` section 15).

## Related

- `catalog/STRUCTURE.md` - the schema these patterns are written against
- `queues_resources_routing.md` - the routing rules and defects in full
- `MODEL_DESIGN_CHECKLIST.md` / `MODEL_VALIDATION_CHECKLIST.md` - the checklists
