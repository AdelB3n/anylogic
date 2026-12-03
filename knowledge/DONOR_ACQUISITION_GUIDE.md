# Donor acquisition guide - one AnyLogic project that unlocks the pipeline

Stage 2A deliverable (P2). Written 2026-12-03 for AnyLogic 8.9.10 Personal Learning Edition.

> ## STATUS CHANGE 2026-12-03 - the goal of this guide has been met, by a different project
>
> `..\TelaioTech_Assignment\New Model\TelaiotechProject\TelaioTech_ASIS.alp` (324 776 B) now contains,
> compiled and run for 8 760 model hours **twice**, every element this guide was written to acquire:
> `Service` (17), `SelectOutput` (8), `Split`, `Combine`, `Downtime` (2), `Schedule`, `Event`,
> `ResourcePool` (12), `Source`, `Sink`. It is the donor described in
> `knowledge/PML_BLOCK_REFERENCE.md`, which is now the file to read for these classes.
>
> **Do not build the project in sections 3-15 for those classes.** They are already `Verified in
> AnyLogic`; a second project would only add a file the pipeline must be told about.
>
> What is still worth building by hand, and why, in one project:
>
> | # | Element | Class | Blocks |
> |---|---|---|---|
> | 1 | `holdGate` | `Hold` | CONWIP gating in `TelaioTech_FUTURE.alp` |
> | 2 | `waitGate` | `Wait` | the same, with an explicit release |
> | 3 | `tmStart` / `tmEnd` | `TimeMeasureStart` / `TimeMeasureEnd` | native lead-time measurement, which would replace the defective deque instrumentation (`troubleshooting.md` S4) |
> | 4 | `batch1` / `unbatch1` | `Batch` / `Unbatch` | lot sizing in any future model |
> | 5 | `match1` | `Match` | pairing diverged entities |
> | 6 | `servicePause` | `Service` with a 12-hour delay and four logging hooks | closes gate **G5**: does a resume keep the remaining time or restart? Follow sections 3-8 as written, then `SHIFT_AWARE_PROCESSING.md` section 6 for the log lines. |
>
> The rest of this document stays as the step-by-step recipe for that smaller project, and as the record
> of why each element matters. Sections 1-2 and 9-15 (the guardrails, the verification steps and the
> failure history) still apply unchanged.

Everything here is done by **you, in the AnyLogic GUI**. Cline will not touch the file; it will only
read it afterwards. One project is enough - do not build several.


## 1. Why one project is enough

`catalog/STRUCTURE.md` section 13 lists 19 classes as absent from `templates/`. That list is true
of the six templates, not of the library: the installed `ProcessModelingLibrary.jar` declares
`Service`, `SelectOutput`, `TimeMeasureStart`, `TimeMeasureEnd`, `Wait`, `Hold`, `Batch`, `Split`,
`Combine`, `Match`, `Assembler` and `Downtime`. What the pipeline lacks is a **real AnyLogic-authored
`.alp`** containing them, because the generator clones donor markup and is forbidden to invent XML
(`.clinerules` 4.8).

The project below contains, in one file, everything the TelaioTech model needs and nothing else:

| # | Element | Class | Why |
|---|---|---|---|
| 1 | `workShift` | `Schedule` | Mon-Fri 08:00-12:00 and 13:00-17:00. The whole assignment calendar. |
| 2 | `boothPool` | `ResourcePool` | capacity driven by that schedule, so the shift is a property of a resource and not of a block |
| 3 | `maintenanceCycles` | `Downtime` | routine maintenance every `uniform_discr(1,3)` service cycles (A10) |
| 4 | `failureRepair` | `Downtime` | a failure every 3 months of calendar time, 2 h repair |
| 5 | `serviceDefault` | `Service` | the stock configuration - documents the trap |
| 6 | `servicePause` | `Service` | `Seize any resource`, i.e. shift-aware processing (P3) |
| 7 | `routeRework` | `SelectOutput` | the branch element the supermarket had to hand-author |
| 8 | `weeklyTick` | `Event` | a cyclic event, so `Event` stops being a missing class |
| 9 | `source1`, `queue1`, `sink1`, `sink2` | `Source`, `Queue`, `Sink`, `Sink` | only to keep the flowchart connected |

`Schedule` and `Event` are not PML blocks - they are core AnyLogic elements living in
`com/anylogic/objectmodel/elements/graphical/schedule/` and `.../graphical/event/`. They are
captured the same way, from the same file.

## 2. Before you start

1. Open AnyLogic 8.9.10 PLE. Do not open, edit or save any existing project in `templates/`.
2. **File > New > Model.** Name it `PmlDonor1`. Leave "Model time unit" for the next step if the
   wizard asks; if it does not ask, set it in the properties of `Main`.
3. In the **Projects** panel select `PmlDonor1 > Main`, open its **Properties** panel and set
   **Model time unit = Hours** (`.clinerules` 4.1: the TelaioTech line is in hours). Type
   `hours` in the search box at the top of the Properties panel if the field is not visible.
4. Leave the model time unit alone for the rest of the session. Every number below is in **hours**
   unless it is a time of day.

## 3. How to place an element (used by every step)

The palette at the left has a search box at its top. Type the element name, then **drag the
matching item onto the white `Main` diagram**. Do not double-click: a double-click adds the
element at a default position, which is legal but harder to connect afterwards.

After placing an element, click it once and use its **Properties** panel on the right. The labels
quoted below are the ones the panel shows - they were read out of the installed library
descriptor (`ProcessModelingLibrary.jar -> library.xml`), not guessed. If a label differs by a word
in your build, note it and tell me; the difference is worth recording.

## 4. Step 1 - the schedule (`workShift`)

1. Palette search: `Schedule`. Drag the element named **Schedule** (the core one, not a PML block)
   onto `Main`.
2. Rename it `workShift` (Properties panel, **Name** field, or slow double-click on the diagram
   label).
3. In its properties set **Defines** to **Availability**.
   - The descriptor's enum for this field is `AVAILABILITY_SCHEDULE` / `CAPACITY_SCHEDULE` /
     `ARRIVALS_SCHEDULE` / `RATE_SCHEDULE` / `CUSTOM_SCHEDULE`. `Availability` is the on/off
     variant, which is what a resource pool needs (`Schedule<Boolean>`).
4. In the schedule table, give **Monday to Friday** the two intervals
   `08:00-12:00` and `13:00-17:00`, and leave **Saturday and Sunday empty**.
   - Enter both intervals in the Monday cell, then use the table's copy / apply-to-days control to
     replicate the same pair to Tuesday, Wednesday, Thursday and Friday. Confirm in the preview
     strip that Monday-Friday show two green bands and nothing else does.
5. Nothing else on this element. Do **not** tick "Exceptions" - the assignment has no holidays.

Self-check: the preview for Monday must show 00:00-08:00 off, 08:00-12:00 on, 12:00-13:00 off,
13:00-17:00 on, 17:00-24:00 off. That is 8 working hours per day, 40 per week.

## 5. Step 2 - the two downtimes (`maintenanceCycles`, `failureRepair`)

There is no element called `Failure` in PML 8.9.10; the element is **`Downtime`**. Place both
before the pool, because the pool will point at them by name.

### 5a. `maintenanceCycles`

1. Palette search: `Downtime`. Drag **Downtime** onto `Main`. Rename it `maintenanceCycles`.
2. Set the trigger field labelled **Cycles between occurrences** to `uniform_discr(1, 3)`.
   - Leave the other trigger fields - **Total time between occurrences**, **Working time between
     occurrences**, **Schedule** - **empty**. The element supports several triggers at once; an
     empty field is a disabled trigger, and here only the cycle trigger must be active.
   - This is the field A10 needs. Its own description says it counts "each cycle of servicing
     other agents" and that "suspending servicing work because of preemption increases the number
     of cycles" - the assignment's rule, natively.
3. Leave **Custom first occurrence** unchecked, so the first intervention also follows
   `uniform_discr(1,3)`.
4. **Task duration** = `0.5` with unit **hours** (the half hour of routine maintenance).
5. Leave **Task type** at its default (a plain delay), **Priority**, **May preempt other tasks**
   and **Preemption policy** untouched.
6. Do not seize a resource in this element. The maintenance technician is a modelling decision for
   later; the donor only has to record the markup.

### 5b. `failureRepair`

1. Another **Downtime** onto `Main`. Rename it `failureRepair`.
2. Trigger: **Total time between occurrences** = `2190` **hours** (three 730-hour months, i.e. the
   assignment's "one stoppage every 3 months"). Leave the cycle and working-time fields empty.
   - 2190 is provisional - the assignment does not say whether "every 3 months" means calendar or
     working time (assumption A11). Changing it later is a one-field edit; capturing the field is
     what matters now.
3. **Task duration** = `2` **hours** (the specialised technician's restoration).
4. Everything else at its default.

## 6. Step 3 - the resource pool (`boothPool`)

1. Palette search: `ResourcePool`. Drag it onto `Main`. Rename it `boothPool`.
2. **Capacity defined** = **By availability schedule**.
   - The combo offers: Directly, By home location, By capacity schedule, By availability schedule,
     By shifts: group schedules, By shift plan. Only the availability form takes the on/off
     schedule built in step 1.
3. **Availability schedule** = `workShift` (the field appears once the previous line is set).
4. **Capacity when available** = `1` (there is one painting booth).
5. Section **Maintenance, failures, shifts, breaks**: **Specified by** = **Downtime block(s)**.
   This is the default and the descriptor calls it the "new modern way"; the alternative
   "ResourcePool properties" is described as the "simplified legacy way".
6. **Downtime block(s)** = point at `maintenanceCycles` and `failureRepair`.
7. Leave **'End of shift' may preempt** checked, **'End of shift' preemption policy** =
   **No preemption**, **'End of shift' priority** = `100`. Those are the defaults and they matter:
   they are one half of the pause/resume mechanism (the other half is on the Service block).
8. Leave **Resource type** at its default (static units). Do not add a population.

Do **not** touch **When capacity decreases** - it only applies to the shift-group capacity modes.

## 7. Step 4 - the two Service blocks (`serviceDefault`, `servicePause`)

1. Palette search: `Service`. Drag **Service** onto `Main`. Rename it `serviceDefault`.
2. Set **Resource pool** = `boothPool`, **Number of units** = `1`,
   **Delay time** = `triangular(6, 10, 14)` with unit **hours** (the assignment's painting time).
3. Leave the section **Priorities / preemption** alone: **Task preemption policy** stays at
   **No preemption**. This block is the documented trap - an 8-hour operation that starts at 15:00
   will run until about 21:00.
4. Select `serviceDefault`, **Ctrl+C**, **Ctrl+V**, and rename the copy `servicePause`.
5. On `servicePause` change exactly two things:
   - **Task preemption policy** = **Seize any resource** (`PP_SEIZE_ANY_RESOURCE`).
   - **Delay time** = `12` with unit **hours**. Twelve hours is deliberately longer than one
     working day: it is the probe value that forces at least two suspensions.
6. On `servicePause` confirm that **Auto suspend/resume agents** is **checked**. It appears once the
   policy is not "No preemption", and its default is checked (`suspendResumeEntities`, default
   `true`).
7. Still on `servicePause`, fill four action fields (bottom of the panel, section of `On ...`
   fields). Type exactly, including the semicolons:

```
On enter delay        traceln("enter " + time());
On task suspended     traceln("SUSPENDED " + time());
On task resumed       traceln("RESUMED " + time());
On exit               traceln("exit " + time());
```

`On task suspended` and `On task resumed` only exist when the policy is one of the two suspending
ones - if you cannot see them, the policy is still "No preemption".

## 8. Step 5 - the branch (`routeRework`)

1. Palette search: `SelectOutput`. Drag it onto `Main`. Rename it `routeRework`.
2. Two checkboxes in its panel decide the behaviour. Use the parameter names if the visible
   wording differs:
   - `conditionIsProbabilistic` - **unchecked**, so the block evaluates the condition expression
     instead of a plain probability;
   - `choiceIsVolatile` - **checked**. This is not cosmetic: its own description says the block
     "may evaluate the condition twice", and the supermarket run aborted with
     `The choice for agent 4 changed before the agent transmission` until this was set
     (`ANYLOGIC_KNOWLEDGE.md` section 7, defect 4).
3. **Condition** = `uniform() < 0.08` (the assignment's "less than 8 % of machines reach a first
   FAT rework" target, used here only as a valid expression).
4. Ports to use later: `in`, `outT` (true), `outF` (false).

## 9. Step 6 - the cyclic event (`weeklyTick`)

1. Palette search: `Event`. Drag the core **Event** element onto `Main`. Rename it `weeklyTick`.
2. **Trigger type** = **Timeout**; **Mode** = **Cyclic**; **Recurrence time** = `168` **hours**;
   **First occurrence** = `0` (immediately, so the event fires inside a short run).
3. **Action**:

```
traceln("week " + time());
```

This element exists only so that `Event` stops being a class with no donor. Its action is
deliberately trivial.

## 10. Step 7 - the flow (only to keep the diagram connected)

1. Place a **Source** and rename it `source1`. **Arrivals defined by** = **Interarrival time**,
   **Interarrival time** = `exponential(1.0/5.0)` **hours**.
   - Write the division, not `exponential(5)`: the first argument is the rate, `mean = 1/lambda`
     (`ANYLOGIC_KNOWLEDGE.md` section 12).
2. Place a **Queue**, rename it `queue1`, leave capacity at the default.
3. Place two **Sink** blocks: `sink1` and `sink2`.
4. Connect with the **connector** tool (the line with the arrow at the top of the palette), in this
   order:

```
source1.out      -> queue1.in
queue1.out       -> serviceDefault.in
serviceDefault.out -> servicePause.in
servicePause.out -> routeRework.in
routeRework.outT -> sink1.in
routeRework.outF -> sink2.in
```

5. Leave `servicePause.outPreempted` and `servicePause.outTimeout` **unconnected**. That is
   correct: with auto suspend/resume the agent is held inside the block, and the timeout port is
   disabled unless "Queue: exit on timeout" is ticked. AnyLogic does not complain about these two.

The chain is deliberately serial: `serviceDefault` runs first so the same model demonstrates both
behaviours in one run.

## 11. Step 8 - the experiment, and where the file goes

1. In the **Projects** panel double-click **Simulation** (under `PmlDonor1`).
2. **Random number generation** = fixed seed, **Seed** = `12345`.
3. **Model time** / **Stop** = **Stop at specified time**, **Final time** = `720` **hours**.
4. **Execution mode** = **As fast as possible**, and **Start date** = a Monday (for example
   `2026-11-30`). Both are corrections to this step, found in Stage 2B - see section 15.5. With the
   defaults (`realTimeScaled`, scale `1.0`, start date = today) a 720-hour run needs 720 wall-clock
   hours and starts on whatever weekday the project was created.
5. Build once: **Build model** (the hammer icon, or Ctrl+B). Report whether it compiles. Do not
   report a successful build unless the build window says so.
6. Run once. In the **Log** panel you should see `week 0.0`, then the `enter` / `SUSPENDED` /
   `RESUMED` / `exit` lines. At the end, note the value of the model clock - that number is the
   evidence for the stop-condition question in section 12.
7. **File > Save.** Save the project as:

```
C:\Users\ShkoupPc\Documents\management engineering BG\OM\AnyLogicAI\templates\PmlDonor1\PmlDonor1.alp
```

Create the `PmlDonor1` folder first if AnyLogic asks. The folder name must equal the project name,
like every existing entry in `templates/` (`smallfactory\smallfactory.alp`, `WOM\WOM.alp`).
Do **not** save inside `Airoport`, `JOB SHOP`, `market`, `smallfactory`, `WOM` or `agent_based`.

## 12. Step 9 - three answers I need from your run

Please report exactly these, not a summary:

| Observation | Where it appears | What it settles |
|---|---|---|
| The model clock value when the run ends | Log / status bar | whether AnyLogic honours `Stop at specified time` written in the **experiment** properties. Every template carries two opposite `StopOption` nodes (`DONOR_ACQUISITION_GUIDE` note below), so this is the only way to know |
| The `SUSPENDED` / `RESUMED` timestamps of the first agent in `servicePause` | Log panel | whether shift-end suspension happens at all, and at which clock times (12:00, 17:00, 08:00) |
| The interval from the last `RESUMED` to that agent's `exit` | Log panel | whether the remaining service time is preserved (about 4 h) or restarted (about 12 h) - the open question in `SHIFT_AWARE_PROCESSING.md` section 5 |

Note on `StopOption`, because it is the one thing that is easy to get wrong later: each `.alp` in
`templates/` contains **two** nodes with that name, at
`/AnyLogicWorkspace/Model/RunConfiguration/ModelTimeProperties/StopOption` (value
`Stop at specified time` in 7 of 7 files) and
`/AnyLogicWorkspace/Model/Experiments/SimulationExperiment/ModelTimeProperties/StopOption` (value
`Never` in 5 of 6, `Stop at specified date` in `smallfactory`). Searching by tag name mixes them.
**Stage 2B update:** that question is now answered from generated Java - the
`Experiments/SimulationExperiment` node governs a `Simulation` run, see section 15.6. The run is still
worth doing, because it is also what produces the two suspension observations below.

## 13. Step 10 - what NOT to do

- Do not rename anything after the build; connectors resolve blocks **by name**.
- Do not add 3D objects, pictures, charts or the pedestrian library. They add asset folders and
  nothing to the donor.
- Do not add a second model, a second experiment, or an "optimisation" / "parameter variation"
  experiment.
- Do not edit `.clinerules`, `app/`, `scripts/`, `tools/`, `catalog/` or any existing template.
- Do not change the model time unit after step 2.
- Keep every name ASCII and CamelCase (`boothPool`, not `booth pool`).

## 14. What happens after you save it

Read-only, in this order, no model generation:

1. I inspect the single new file with `tools/alp_inspect.py` and by direct XML queries, and report
   the exact markup AnyLogic wrote for `Schedule`, `ResourcePool` (availability schedule), both
   `Downtime` elements, both `Service` blocks, `SelectOutput`, `Event` and the two `StopOption`
   nodes.
2. Only then does the question of re-running `scripts/Get-AlpInventory.ps1` +
   `scripts/Build-Catalog.ps1` arise, because those two regenerate `catalog/` for the whole
   library - that is a separate, explicitly approved step.
3. `SelectOutput` moves from "hand-authored, verified once" to "cloneable from a donor", which is
   the cheapest single improvement available to the generator.

## 15. Stage 2B inspection result - the project exists, but it is empty

Inspected 2026-12-03, before any experiment, with `tools/alp_inspect.py` and direct XML queries.
Short version: `PmlDonor1.alp` is at the right path, was written by the right AnyLogic build, and
**it compiles** - but it contains **no elements at all**. Sections 4-10 were not carried out, so
section 12 cannot be answered from this file. The existence of a correctly named file is not evidence
that the eight elements exist; that is the assumption this section removes.

### 15.1 What the file contains

| Fact | Value | Read from |
|---|---|---|
| Path | `templates\PmlDonor1\PmlDonor1.alp` | directory listing |
| Size / hash | 13 229 bytes, `sha256 0945A4251F6F0A3CD6C99FD6CCBCBBE3FA383242E9C5865DDD0C87CA04B25E8E` | `Get-FileHash` |
| Written by | `AnyLogicVersion="8.9.10.202609231424"`, `AlpVersion="8.9.10"` | root element attributes |
| Model time unit | `Second` - step 2 requires **Hours** | `Model/ModelTimeUnit` |
| Active object classes | one: `Main`, package `pmldonor1_alp` | `Model/ActiveObjectClasses` |
| Elements in `Main` | **0** | `python tools/alp_inspect.py` -> `Main :: blocks=0`, `(no EmbeddedObjects)` |
| Connectors | **0** | same -> `(no Connectors)` |
| `workShift`, `boothPool`, `maintenanceCycles`, `failureRepair`, `serviceDefault`, `servicePause`, `routeRework`, `weeklyTick` | **0 occurrences each** | text search over the whole file |
| `traceln` | **0 occurrences** | text search |
| Process-modeling library | **not referenced** | `RequiredLibraryReference` names only `com.anylogic.libraries.modules.markup_descriptors`; `smallfactory` and `JOB SHOP` also name `com.anylogic.libraries.processmodeling` |
| Experiment seed | `1` - step 10 requires `12345` | `Experiments/SimulationExperiment/SeedValue` |
| Experiment stop | `Never`, `FinalTime` `100.0` - step 10 requires `720` | `Experiments/SimulationExperiment/ModelTimeProperties` |
| Run-configuration stop | `Stop at specified time`, `FinalTime` `100.0` | `Model/RunConfiguration/ModelTimeProperties` |

The missing `com.anylogic.libraries.processmodeling` reference is the cheapest independent proof.
AnyLogic adds that reference by itself the moment the first process-library block is dropped on a
diagram, so its absence means no process-library block was ever placed in this project.

### 15.2 The session that produced it

AnyLogic's own workspace keeps the evidence and it agrees with 15.1:

- `C:\Users\ShkoupPc\.AnyLogicPLE\Workspace8.8\PmlDonor1.alp_BUILD\` exists and holds
  `classes\pmldonor1_alp\Main.class`, `Simulation.class`, `RunConfiguration.class`.
- `.metadata\.log` records `Generate build sources "PmlDonor1.alp"` at `2026-12-03 10:38:26`
  (log time is UTC; the file timestamps are 11:38 local), then a platform shutdown at `10:38:32`.
- The generated `Main.java` declares `public class Main extends Agent` with
  `_STATECHART_COUNT_xjal = 0`, one `level`, and no block fields.

The real sequence was therefore: new model -> build -> save into `templates\PmlDonor1\` -> close
AnyLogic, inside seven seconds. **The build succeeded; it had nothing to compile.** "The build window
said so" (section 11, item 5) is satisfied and still says nothing about the donor.

### 15.3 Step-by-step status

| Guide step | Required | Status |
|---|---|---|
| 2 | project `PmlDonor1`, model time unit **Hours** | **FAIL** - unit is `Second` |
| 3 | `workShift`, Mon-Fri 08:00-12:00 / 13:00-17:00 | **not done** |
| 4 | `maintenanceCycles`, `failureRepair` | **not done** |
| 5 | `boothPool` on the availability schedule | **not done** |
| 6 | `serviceDefault`, `servicePause` plus four `traceln` hooks | **not done** |
| 7 | `routeRework` | **not done** |
| 8 | `weeklyTick` | **not done** |
| 9 | `source1`, `queue1`, `sink1`, `sink2` plus six connectors | **not done** |
| 10 | seed `12345`, stop at `720` h, build once | seed **FAIL** (`1`), stop **FAIL** (`Never` / `100.0`), build **PASS** |
| 11 | run once and report the observations | **not done** - there is nothing to run |
| 12 | the three questions | **impossible from this file** |

### 15.4 What to do next - continue this project, do not start a second one

The empty project is a legal starting point, so reopen it and carry on. A `PmlDonor2` would only add
a second file the pipeline has to be told about.

1. **File > Open** `templates\PmlDonor1\PmlDonor1.alp`.
2. `Main` > Properties > **Model time unit = Hours** (step 2). Everything below assumes it.
3. Sections 4-10 of this guide, in order.
4. Section 11 (the experiment), with the two corrections in 15.5.
5. Section 12: report the three observations exactly as asked.

### 15.5 Two corrections to section 11, found while inspecting this file

Both are read out of the Java AnyLogic generated for `PmlDonor1`, so they are facts about this
machine's AnyLogic 8.9.10, not preferences.

1. **Set Execution mode to "As fast as possible"** in the properties of `Simulation`. Section 11
   previously said to leave the real-time settings untouched, and that is wrong for a 720-hour run:
   every `.alp` on this machine ships `ExecutionMode = realTimeScaled`, and the generated
   `Simulation.setupEngine` emits `setRealTimeMode(true)` with `setRealTimeScale(1.0)`. At scale 1.0
   a 720-hour horizon needs **720 hours of wall clock**; the run would look like a hang rather than a
   slow run.
2. **Set the start date to a Monday**, for example `2026-11-30`. AnyLogic defaults the start date to
   the day the project was created - the generated code contains
   `setStartDate(toDate(2026, DECEMBER, 3, 0, 0, 0))` and 2026-12-03 is a **Thursday**. With a
   Monday-Friday schedule the first working day would then be a Thursday, and the 12:00 / 17:00 /
   08:00 timestamps asked for in section 12 would not mean what they appear to mean.

### 15.6 What this settles in section 12

One of the three observations is answered without the run: the governing `StopOption` is the
`Experiments/SimulationExperiment` node, `Verified from generated Java`, because that value decides
whether `Simulation.setupEngine` is given a `setStopTime(...)` call at all, while the
`RunConfiguration` value compiles into a separate class that the generated experiment never
references. Detail in `SHIFT_AWARE_PROCESSING.md` section 5. The suspension and
duration-preservation observations still require 15.4; nothing about them has been measured.

## 16. Stage 2C - `PmlDonor1.alp` is now populated, minus three elements

Worked 2026-12-03. `templates/PmlDonor1/PmlDonor1.alp` went from 13 219 bytes and zero
elements to **60 068 bytes with eight blocks, one schedule and six connectors**, every one
of them cloned out of a file AnyLogic itself wrote. Built by `tools/build_pmldonor1.py`
(re-runnable and idempotent; the pristine empty project is kept as
`PmlDonor1.alp.bak`).

### 16.1 What is in the file

| Element | Class | Cloned from | Notes |
|---|---|---|---|
| `workShift` | `Schedule` | `Downloads\Exercise1_class.alp` | `AVAILABILITY_SCHEDULE`, `onOff`, Mon-Fri 08:00-12:00 + 13:00-17:00 |
| `boothPool` | `ResourcePool` | `Exercise1_class.alp :: Assembler` | `CAPACITY_SCHEDULE_ON_OFF`, `capacityScheduleOnOff=workShift`, `capacityOnValue=1` |
| `serviceDefault` | `Service` | `Exercise1_class.alp :: Assembly` | `triangular(6,10,14)` h, `PP_NO_PREEMPTION` |
| `servicePause` | `Service` | `Exercise1_class.alp :: Assembly` | `12` h, `PP_SEIZE_ANY_RESOURCE`, `suspendResumeEntities=true`, four `traceln` hooks |
| `routeRework` | `SelectOutput` | `Exercise1_class.alp :: TestOK` | `condition=uniform() < 0.08`, not probabilistic, volatile |
| `source1` | `Source` | `Exercise1_class.alp :: OrderArrival` | `exponential( 1.0/5.0 )` h |
| `queue1` | `Queue` | `smallfactory.alp :: queuebodies` | default capacity |
| `sink1`, `sink2` | `Sink` | `Exercise1_class.alp :: Good`, `Scrap` | |
| `maintenanceCycles` | `Downtime` | `examples/basicmodels/Maintenance of a Coffee Machine.alp :: removingCoffeeGrounds` | `cyclesToOccurrence=uniform_discr(1, 3)`, `taskDuration=0.5` h, `activityType` left at `self.ACTIVITY_MAINTENANCE` |
| `failureRepair` | `Downtime` | `...Coffee Machine.alp :: filterBreakage` | `activityType=self.ACTIVITY_FAILURE`, `totalTimeToOccurrence=2190` h, `taskDuration=2` h |
| `weeklyTick` | `Event` | `examples/models/Airline Fleet.alp :: purchase` | `TriggerType="timeout" Mode="cyclic"`, `OccurrenceAtTime=false`, first occurrence `0` h, recurrence `168` h, action `traceln("week " + time());` |
| six `<Connector>` | | `Exercise1_class.alp` | `source1.out -> queue1.in -> serviceDefault.in -> servicePause.in -> routeRework.in`, then `outT -> sink1`, `outF -> sink2` |

Model time unit `Hour`, seed `12345`, experiment stop `Stop at specified time` / `720`,
start date Monday `2026-11-30`. `tools/build_pmldonor1.py` emits 10 blocks, 6 connectors,
1 schedule and 1 event, and runs **74** static gates over the result - all pass
(`ALL GATES PASS`, 70 351 bytes). `tools/alp_inspect.py` reads the same blocks,
connectors and events back out. The gates check every enum literal against a constant
that the installed class files actually declare, and every identifier-shaped value
against the literals AnyLogic's own `.alp` files write (see 16.2 item 4 for why).

### 16.2 Four corrections to sections 4-11

1. **"By availability schedule" is `self.CAPACITY_SCHEDULE_ON_OFF`**, and the field it
   enables is `capacityScheduleOnOff`, not `capacitySchedule`. Section 6.2's
   `AVAILABILITY_SCHEDULE` is the value of the **Schedule element's** `Defines`, not the
   pool's capacity mode. Confusing the two writes a pool that silently ignores the shift.
2. **`SelectOutput.conditionIsProbabilistic` defaults to `true`**, so section 8.2's
   "unchecked" cannot be done by leaving the field alone - it has to be written as
   `false`. `choiceIsVolatile` defaults to `false` and does have to be written `true`.
3. **"As fast as possible" is the `virtualTime` literal** of `ExecutionModeEnum` (its only
   other value is `realTimeScaled`). The string `asFastAsPossible` occurs in none of the
   910 jars under `plugins/`, so section 15.5's wording has no token behind it.
4. **An on/off schedule's value type is `onOff`, and `boolean` does not exist.**
   `ValueTypeEnum`
   (`com.anylogic.objectmodel.jar -> com/anylogic/objectmodel/elements/graphical/schedule/
   ValueTypeEnum.class`, AnyLogic 8.9.10) declares exactly `double_`, `integer` and
   `onOff`. Writing `boolean` - the obvious-looking literal, since section 4 describes the
   schedule as "On/off" in words - made AnyLogic 8.9.10 refuse to load the file with
   `No enum constant ...graphical.schedule.ValueTypeEnum.boolean`. The schedule's
   `DefaultValue` and its intervals' `<Value>` stay `false`/`true`; only `ValueType`
   changes. Items 1-2 came from `library.xml`, item 3 from a jar-wide string scan, and this
   one only from a **class-file constant pool**, because graphical *elements* have no
   `library.xml` metadata - for those enums the class file is the only oracle.

The first build of this file had 39 gates and every one of them passed with `boolean` in
place, because the gate compared the file against the builder's own literal instead of
against something AnyLogic declares. That is the general lesson: a gate is only worth
having if its oracle lives outside the generator.

Also settled, and this **reverses** what an earlier revision of this section claimed:
`Downtime` and `Event` are no longer "left to the GUI". Both are clonable from
AnyLogic-authored markup that is installed on this machine, and both are now emitted by
`tools/build_pmldonor1.py`:

1. **`Downtime` is an ordinary `<EmbeddedObject>` whose `<ClassName>` is `Downtime`.**
   The literal `<Downtime` never appears as a tag, which is why the earlier tag scans came
   back empty and why the element looked undonatable. Two example models instantiate it:
   `basicmodels/Maintenance of a Coffee Machine/Maintenance of a Coffee Machine.alp` (8
   blocks, covering maintenance, failure/repair and custom) and
   `basicmodels/Station and Crane Maintenance/Station and Crane Maintenance.alp` (2).
   `Downtime` has 45 declared parameters with defaults in `library.xml`, notably
   `activityType=self.ACTIVITY_MAINTENANCE`, `triggerType=self.TRIGGER_CYCLIC`,
   `taskType=self.TASK_DELAY`, `customFirstOccurrence=false`. Two consequences worth
   keeping: a failure block writes `self.ACTIVITY_FAILURE` explicitly, and
   `customFirstOccurrence` **must not** be left `true` without a "to first occurrence"
   value, because that combination disables the trigger instead of defaulting it.
2. **`<Event>` bodies are not empty.** The examples plugin alone holds **284** events, of
   which 106 are cyclic and 26 use `OccurrenceAtTime=false`; every one of them serializes
   `<Properties TriggerType="…" Mode="…">` as attributes and `Timeout`, `Rate`,
   `OccurrenceAtTime`, `OccurrenceDate`, `OccurrenceTime`, `RecurrenceCode`, `Condition`
   and the action as children. The earlier claim that "library code sets recurrence
   programmatically" was simply a misread - the fields were there, one directory outside
   the roots that had been scanned (see 16.4).
3. `OccurrenceAtTime` selects the meaning of the first occurrence: `false` = the value is
   **model time** (`OccurrenceTime`), `true` = the value is a **calendar date**
   (`OccurrenceDate` + `OccurrenceTime` as time of day). 134 of the 160 cyclic events are
   `true`, so getting this wrong still produces a file that loads. For "fires at model
   start, then every 168 h" the correct form is `false` + `OccurrenceTime = 0`.
4. `<GenericParameterSubstitute>`'s `ItemName 1412336243196` inside a `Downtime` block is
   a **library constant**, byte-identical in both example models, not a per-model id - so
   it is cloned verbatim rather than replaced.
5. **A `<Value>` that carries a `<Unit>` must be `Class="CodeUnitValue"`.** The two
   serializations are different classes and AnyLogic writes `CodeValue` only for plain
   expressions. The first build of the two downtimes appended `…[HOUR]` to a
   `Class="CodeValue">`, which no AnyLogic-authored file on this machine ever does; a
   tree-level gate now rejects any `<Value>` that has a `<Unit>` child without the
   `CodeUnitValue` class (and the reverse). The old regex version of that gate reported
   five hits on a file that had two, which is why it is written against the parsed tree.
6. **Section order**: in the 54 example models that contain both, AnyLogic writes
   `<CurrentLevel>`, `<ConnectionsId>`, `<Connectors>`, `<Events>`, `<Schedules>`,
   `<EmbeddedObjects>` (Border Checkpoint, Customer Support Center, Evacuation). The
   builder inserts in that order and a gate asserts it (`tools/probe_layout_order.py`).

### 16.3 What replaced the three palette drops

The "Also settled" list in 16.2 and the old 16.3 asked for three manual palette drops. They
are no longer needed - `python tools/build_pmldonor1.py` writes all three, and the gates
check them against the donors rather than against the builder's intent:

| element | gate |
|---|---|
| `maintenanceCycles` | `cyclesToOccurrence = uniform_discr(1, 3)`, `taskDuration = 0.5 HOUR`, `activityType` unset (library default `ACTIVITY_MAINTENANCE`), every other trigger/hook unset, field set identical to `removingCoffeeGrounds` |
| `failureRepair` | `activityType = self.ACTIVITY_FAILURE`, `totalTimeToOccurrence = 2190 HOUR`, `taskDuration = 2 HOUR`, every other trigger/hook unset, field set identical to `filterBreakage` |
| `weeklyTick` | `TriggerType="timeout"`, `Mode="cyclic"`, `OccurrenceAtTime=false`, first occurrence `0 HOUR`, recurrence `168 HOUR`, action `traceln("week " + time());`, field set identical to `purchase` |
| `boothPool` | `downtimeList = { maintenanceCycles, failureRepair }`, `downtimeSource` left unset so the library default `self.DOWNTIME_LIST` applies |

What is still worth doing **in the GUI** after opening the rebuilt file:

1. Build once and confirm it compiles - these three elements were never exercised by the
   previous successful run (`evidence/run-2026-12-03-animation.png` predates them).
2. Run and check the log for `week 0.0`, `week 168.0`, … and for the `enter` /
   `SUSPENDED` / `RESUMED` / `exit` lines, which should now interleave with downtime
   pauses: `maintenanceCycles` fires after every 1-3 completed service cycles, and
   `failureRepair` fires at 2190 h, which is beyond the 720 h run - so it should *not*
   appear, and its absence is the correct observation for that block.
3. If AnyLogic reports a Downtime field it dislikes, the cheapest fix is a one-field edit
   in the GUI, then diff the saved `.alp` against what the builder wrote: the difference is
   the field's real serialization, and it should be folded back into the builder.

### 16.4 Where the donors came from

`C:\ProgramData\AnyLogic 8.9 Personal Learning Edition\eclipse\plugins\com.anylogic.examples_8.9.10.202609231424\`
holds 525 example `.alp` files, `basicmodels/`, `models/`, `bigbookmodels/` and
`sdmodels/`. Every earlier scan in this project looked at `Downloads`, `Documents` and
`templates/` only, which is why `Downtime` and a populated `<Event>` looked absent. The
probes that closed the gap are `tools/probe_examples_scan.py`,
`tools/probe_downtime_class.py`, `tools/probe_downtime_markup.py`,
`tools/probe_event_table.py` and `tools/probe_region.py` (modes `--embed`, `--param`,
`--event`, `--values`, `--grep`, `--outline`).

## Related

- `SHIFT_AWARE_PROCESSING.md` - why the two Service blocks are configured the way they are
- `catalog/STRUCTURE.md` section 13 - the class list this donor starts to close
- `.clinerules` 4.3 and 4.8 - schedules as objects; no invented XML
