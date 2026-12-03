# Shift-aware processing - what AnyLogic actually does

Stage 2A deliverable (P3). Written 2026-12-03 against AnyLogic 8.9.10 Personal Learning Edition
installed at `C:\Program Files\AnyLogic 8.9 Personal Learning Edition`.

**Question.** When a processing operation is running and its resource unit becomes unavailable
because the unit's shift ended (or a break started), does AnyLogic pause the operation and
resume it after the shift, or does the operation run to completion outside working hours?

**Answer, in one line.** Neither by default: with stock settings the operation **runs to
completion past the end of the shift** and only then does the unit go off shift. Pause-and-resume
exists, but it has to be switched on, and it is switched on in a different block from the one
where the shift is defined.

Evidence for every claim below is `Verified from the library declaration`: read out of
`ProcessModelingLibrary.jar -> library.xml` (3 270 413 bytes, 87 040 lines) shipped with the
installed PLE. Line numbers refer to that file. Stage 2B (2026-12-03) tried to close the gap with a
donor run and could not - the donor project turned out to be an empty file, see section 5.1.

**Status change 2026-12-03 (later the same day): the mechanism is now `Verified in AnyLogic`.** The
TelaioTech AS-IS model was built with the three settings of section 3 on one Service, run for 8 760 h,
repaired to carry them on all 17, and run again. The two runs differ in nothing else, and the
constrained resource's utilisation moved from 66.5 % to 93.3 % while its queue went from flat-at-2 to
monotone-0-to-49. Sections 1-4 below are unchanged and remain the explanation; **sections 8 and 9 are
the evidence and supersede the "Unverified" rows of section 5 for the questions they answer.**


---

## 1. The shift end is a task assigned to the resource unit

`Verified from the library declaration`. `ResourcePool` owns a class of tasks, one of which is
`ResourceUnitEndOfShiftTask` (declared at line 86495, alongside `ResourceUnitEntityTask`,
`ResourceUnitWrapUpTask`, `ResourceUnitBasicTask`, `ResourceUnitCustomTask`). When the pool's
schedule or shift plan says the unit is no longer on shift, the unit is given an "End of shift"
task. The pool exposes three parameters that decide what that task is allowed to do:

| Parameter (XML name) | Panel label | Default | Meaning (quoted) |
|---|---|---|---|
| `endOfShiftTaskPriority` | 'End of shift' priority | `100` | "'End of shift' task is the task for unit when its shift time ends" (line 30786) |
| `endOfShiftTaskMayPreemptOtherTasks` | 'End of shift' may preempt | `true` | "'true' means that unit will "drop its work" right at the moment of its shift end. If 'false', then the unit will finish all its tasks with less priority." (line 30818) |
| `endOfShiftTaskPreemptionPolicy` | 'End of shift' preemption policy | `PP_NO_PREEMPTION` | "NO_PREEMPTION - cannot be preempted (unit will "take a rest" until its new shift begins) / TERMINATE - may be preempted and will be terminated (unit may be "woken up" during its off-shift time)" (line 30853) |

`endOfShiftTaskMayPreemptOtherTasks = true` looks like "the work stops at 17:00", but the same
description carries the exception that decides the real behaviour:

> Note that 'true' option has exceptions: current unit task may have a "non-interruptable"
> option NO_PREEMPTION.

So the End of shift task can only take the unit away from the entity **if the entity's own task is
interruptible**. That flag belongs to the block that is doing the processing.

## 2. The entity task carries its own policy, and it defaults to non-interruptible

`Verified from the library declaration`. `Service` (class entry at line 40526) has a parameter
group labelled "Priorities / preemption" (line 41595) containing `taskMayPreemptOtherTasks`,
`taskPreemptionPolicy` (default `self.PP_NO_PREEMPTION`, line 41648) and the `TaskPreemptionPolicy`
constants (lines 40681-40756):

| Constant | Quoted description |
|---|---|
| `PP_NO_PREEMPTION` | "The unit task cannot be interrupted by any high priority task." |
| `PP_TERMINATE_SERVING` | "... will be terminated (forgotten). Agent will not be suspended. It will just lose ALL resource units obtained in this Seize." |
| `PP_SEIZE_ANY_RESOURCE` | "... will try seizing any other compatible resource. **Agent will be suspended until there is a resource for the task execution.**" |
| `PP_WAIT_FOR_ORIGINAL_RESOURCE` | "... will go into individual queue of resource unit. **Agent will be suspended until there is a resource for the task execution.**" |
| `PP_CONTINUE_WITHOUT_RESOURCE` | "... Agent will not be suspended. It will just lose ONLY one resource unit (which is being preempted)." |

`Service`'s ports are `in`, `out`, `outPreempted`, `outTimeout` (lines 40543-40558), and it has the
action hooks `On task terminated`, `On task suspended`, `On task resumed` (lines 42754, 42801,
42859).

**Consequence.** With `taskPreemptionPolicy = PP_NO_PREEMPTION` (the default), the End of shift
task cannot preempt the entity task. The entity is served to completion, the delay expires, the
entity leaves through `out` - possibly at 18:40 on a Monday - and only afterwards does the unit
become unavailable. Nothing pauses. That is the stock AnyLogic behaviour, and it is the single
most likely silent error in a factory model with an 8-hour shift and 6-10 hour operations.

## 3. How to obtain pause-and-resume

`Verified from the library declaration`. Two switches in two different blocks, plus one that is
already on:

1. On the **Service** (or `Seize`, which carries the same table at line 34488): set
   "Task preemption policy" to `Seize any resource` (`PP_SEIZE_ANY_RESOURCE`) - or
   `Wait for original resource` (`PP_WAIT_FOR_ORIGINAL_RESOURCE`) if the same unit must take the
   job back.
2. On the same block: leave "Auto suspend/resume agents" **checked**. It is
   `suspendResumeEntities` (line 41748), `boolean`, default `true` (line 41768), and it is hidden
   for the three policies that do not suspend. Quoted: "defines whether the agent whose task is
   suspended should be automatically suspended in its current flowchart block and automatically
   resumed at the time there are available resources. ... There are callbacks: "On task
   suspended", it is executed after auto-suspend, and "On task resumed", it is executed before
   auto-resume."
3. On the **ResourcePool**: leave "'End of shift' may preempt" checked (default `true`).

With those three settings the sequence at 17:00 is: End of shift task with priority 100 preempts
the entity task -> the agent is suspended *inside* the Service block -> at 08:00 the unit is
available again -> the agent resumes. This is the only native mechanism that produces the
behaviour the TelaioTech assignment assumes.

## 4. Why this decides the painting-booth maintenance rule (A10)

The assignment says the routine-maintenance interval is `uniform_discr(1,3)` **booth processing
cycles**, that a cycle is "each period of booth operation following the acceptance of a machine",
and explicitly that:

> If processing is suspended at the end of the shift or for a break, the period of work already
> started is counted. When the booth resumes the same operation, the resumed period is also
> counted as an additional cycle. Therefore, an operation spanning two shifts contributes two
> cycles.

The `Downtime` element (class entry at line 47705) has exactly this trigger. Its parameter
`cyclesBetweenOccurrences` carries the label "Cycles between occurrences" (line 48484) and the
description:

> Defines the number of working cycles between subsequent occurrences of this downtime. Resource
> unit counts each cycle of servicing other agents of any type. **Suspending servicing work because
> of preemption increases the number of cycles.**

That last sentence is the assignment's rule, implemented natively. It only fires when a suspension
actually happens - i.e. when section 3 is configured. With the default `NO_PREEMPTION` the
operation is never suspended, the count is one cycle per machine, and the booth receives roughly
half the maintenance interventions the assignment specifies.

So A10 and the shift-calendar blocker are not two problems. They are one configuration decision
plus one `Downtime` element.

## 5. What is still unverified

| Question | Status |
|---|---|
| Does a Service with the pair actually suspend at shift end and charge the pool only on-shift time? | **ANSWERED 2026-12-03, `Verified in AnyLogic`.** Yes. Section 8: two runs, one parameter pair different, constraint utilisation 66.5 % -> 93.3 %, queue flat-at-2 -> monotone-0-to-49, throughput 232 -> 166. |
| Does the suspended agent resume with the **remaining** service time, or does the delay restart from zero? | `Unverified`. `library.xml` says "resumed", not whether the clock is preserved. Section 8.4 shows why the two runs cannot separate the two readings, and section 6 is the one experiment that can. |
| Does a resumed period increment `cyclesBetweenOccurrences` by exactly one (the description says "increases the number of cycles", not by how much)? | **Answered as "it advances at all", `Verified in AnyLogic`.** Section 8.5: 226 maintenance events for 238 paintings in run A, 225 for 237 in run B, i.e. about one event per painting where `uniform_discr(1,3)` alone would give one per two. The exact increment per suspension is still `Unverified`. |
| Is the resume time the moment the unit becomes available, or the next time the block is polled? | `Unverified`. Only a timestamped log answers it (section 6). |
| Which `StopOption` node AnyLogic honours (`DONOR_ACQUISITION_GUIDE.md` section 12) | **Answered 2026-12-03**, `Verified from generated Java`, not from a run: the `Experiments/SimulationExperiment` node governs. It is the only one whose value reaches `Simulation.setupEngine` as a `setStopTime(...)` call; the `RunConfiguration` value compiles into a separate `RunConfiguration` class that `Simulation.java` and `Main.java` never reference. |
| Does a run of 8 760 h stop at 8 760 h in *virtual* time? | **`Verified in AnyLogic`.** The TelaioTech probes report t = 168, 336, ... 8 736 h, i.e. 52 weekly probes plus the final block, and the last block is 8 736 h = 364 days - the run reaches the horizon and stops there, in seconds of wall clock. |


### 5.1 Status after Stage 2B (2026-12-03)

The first three rows are still open, because **no experiment could be run**. The donor project that
was supposed to answer them exists at `templates/PmlDonor1/PmlDonor1.alp` but contains zero elements,
so there is no `Service`, no `ResourcePool`, no `Schedule` and no `Downtime` to observe; the full
inspection, with file hashes and step-by-step status, is `DONOR_ACQUISITION_GUIDE.md` section 15.
Nothing in this document was upgraded on the strength of the file merely existing.

What the failed attempt did add, and worth keeping, is the evidence behind the one row that is now
closed. AnyLogic compiled the empty project on 2026-12-03 and left its own sources under
`C:\Users\ShkoupPc\.AnyLogicPLE\Workspace8.8\PmlDonor1.alp_BUILD\src.generated\pmldonor1_alp\`:

| Generated file | Stop-related content | Meaning |
|---|---|---|
| `Simulation.java` (`setupEngine`) | `setStartTime(0.0)`, `setTimeUnit(SECOND)`, `setStartDate(...)`, `setRealTimeMode(true)`, `setRealTimeScale(1.0)` - **no `setStopTime`** | the experiment (`StopOption = Never` in that project) produces no stop condition at all |
| `RunConfiguration.java` (`setupEngine`) | `engine.setStopTime( 100.0 )` | the `Model/RunConfiguration` node (`Stop at specified time`, `FinalTime 100.0`) compiles into its own class |
| `Simulation.java`, `Main.java` | zero occurrences of the string `RunConfiguration` | the generated experiment never uses that class, so the experiment node is the one that governs a `Simulation` run |

That is `Verified from generated Java`: it shows what the engine is told at start-up. It is not
`Verified in AnyLogic`, because nobody watched a clock, and it does not touch the three suspension
rows, which need a real run.

A headless reproduction of the run is not available on this machine: the compiled experiment has no
`main` method (`java -cp <build>\classes pmldonor1_alp.Simulation` exits in 3 s with
`Error: Main method not found in class pmldonor1_alp.Simulation`), so the only launcher is AnyLogic's
own runner in the GUI.

## 6. Smallest possible prototype - it is the donor, not a second model

No separate test suite is needed. `DONOR_ACQUISITION_GUIDE.md` builds one project that already
contains a pool on a Mon-Fri 08:00-12:00 / 13:00-17:00 availability schedule, two Service blocks
(one at defaults, one with `Seize any resource`) and four logging hooks. Setting the pause
variant's delay to 12 HOURS turns it into the experiment that answers section 5:

- an operation that starts at 09:00 must be interrupted at 12:00 and at 17:00, and finish on the
  next working day;
- the log lines `enter`, `SUSPENDED`, `RESUMED`, `exit` give the four timestamps directly;
- the interval from the last `RESUMED` to `exit` says whether time is preserved (about 4 h) or
  restarted (about 12 h or a full extra shift).

That is one run over 720 model hours and it closes the rows that are still open above.

Stage 2B status (2026-12-03): the model exists but as an empty shell - created, compiled and saved
with zero elements, so none of the four steps above has been exercised. The work needed is
`DONOR_ACQUISITION_GUIDE.md` section 15.4, in the same file. Do not build a second model for this:
one project is enough and a second one only adds a file the pipeline must be told about.

Two settings inherited from AnyLogic's defaults will make that run impossible to read even once the
elements exist, and neither is about the shift question:

- `ExecutionMode` is `realTimeScaled` in every `.alp` on this machine (eight in `templates/`, four in
  `generated/`), and the generated `Simulation.setupEngine` emits `setRealTimeMode(true)` with
  `setRealTimeScale(1.0)`. A 720-hour horizon then takes 720 wall-clock hours. Set Execution mode =
  **As fast as possible**.
- The start date defaults to the day the project was created (`setStartDate(toDate(2026, DECEMBER, 3,
  0, 0, 0))` - a Thursday), so the first shift boundary in the log is not the Monday the calendar
  implies. Set the start date to a Monday.

## 7. Consequences for the generator, stated now

- A model with a working calendar **must** configure the Service/Seize preemption policy.
  Leaving the default silently converts an 8-hour working day into a 24-hour one.
- The generated experiment must not inherit the editor default `realTimeScaled` execution mode at
  scale `1.0`. `Verified from generated Java`: `Simulation.setupEngine` emits
  `setRealTimeMode(true)` and `setRealTimeScale(1.0)`, and every `.alp` on this machine - eight in
  `templates/`, four in `generated/` - resolves to `realTimeScaled`. A 12-month TelaioTech horizon is
  8 760 model hours, i.e. a year of wall clock at that scale. The generator writes `<FinalTime>` today
  (`ANYLOGIC_KNOWLEDGE.md` section 10 row 7) and nothing about execution mode; that gap is now a known
  one.
- `catalog/STRUCTURE.md` section 13 lists `Service`, `Failure` and `Schedule` as absent. That is
  true of `templates/`, not of the library: PML 8.9.10 contains `Service`, `SelectOutput`,
  `TimeMeasureStart`, `TimeMeasureEnd`, `Wait`, `Hold`, `Batch`, `Split`, `Combine`, `Match`,
  `Assembler` and `Downtime`. The blocker is the missing donor, which is what
  `DONOR_ACQUISITION_GUIDE.md` removes.
- There is **no class named `Failure` in PML 8.9.10**. The element is `Downtime` (line 47705), and
  `ResourcePool`'s parameter `downtimeSource` says which of the two supported styles is in use:
  "List of Downtime blocks - new modern way" (default, `DOWNTIME_LIST`) or "ResourcePool properties
  - simplified legacy way" (`DOWNTIME_RESOURCE_POOL_PROPERTIES`, line 29448). Every document that
  says `Failure` must be read as `Downtime`.

## 8. The evidence: two runs, one parameter pair apart

Both runs: `TelaioTech_ASIS.alp`, AnyLogic 8.9.10 PLE, seed 12 345, horizon 8 760 model hours from
Monday 2026-11-30, `Simulation` experiment, `kpiProbe` printing one block every 168 h.
`Verified in AnyLogic`, 2026-12-03.

| | Run A | Run B |
|---|---|---|
| file | `TelaioTech_ASIS.alp.bak`, 322 440 B | `TelaioTech_ASIS.alp`, 324 776 B |
| `suspendResumeEntities` + `PP_SEIZE_ANY_RESOURCE` | on `painting` only, 1 of 17 Services | on all 17, 0 occurrences of `PP_NO_PREEMPTION` |
| anything else | identical | identical |
| final `kpiProbe` | t = 8 736 h | t = 8 736 h |

### 8.1 What changed

| KPI | Run A | Run B | Reading |
|---|---|---|---|
| shipped / released / WIP | 232 / 402 / 170 | 166 / 411 / 245 | output fell 28 %, backlog grew |
| throughput, machines/year | 232 | 166 | against a 184 benchmark |
| `electrical` utilisation (4 electricians) | 66.5 % | 93.3 % | the constraint became visible |
| `electrical` queue at the end | 2 | 49 | flat -> monotone |
| `finalAssembly` utilisation (10 assemblers) | 31.3 % | 77.2 % | 68 h operation, largest distortion |
| `test` utilisation (2 testers) | 62.0 % | 85.0 % | 18 h operation, smaller distortion |
| `preassembly` utilisation | 98.8 % | 89.2 % | queue 69 -> 9 |
| `booth` utilisation (1 booth) | 97.4 % | 95.5 % | 8 h operation, never distorted |
| `machining` utilisation | 29.6 % | 36.6 % | 18 h operation |
| `booth` maintenance events / cycles | 226 / 238 | 225 / 237 | unchanged cadence |

The ordering of the changes is the signature of the mechanism: the **longest** operations moved the
most (`finalAssembly` 68 h, `electrical` 44 h, `test` 18 h) and the only operation that fits inside one
4-hour shift block moved hardly at all (`painting`, 8 h, which was already suspended in run A). Nothing
other than delay length predicts that ordering, which is why the diagnosis in section 2 is accepted as
the cause rather than a correlation.

### 8.2 The queue is the sharpest single indicator

`electrical` queue, at the 52 weekly probes plus the final block:

```
run A (1 of 17 suspended) : 0 0 0 0 2 2 3 2 ... 2 2   -> flat at 2, essentially all year
run B (17 of 17 suspended): 0 2 2 3 6 7 9 10 12 14 15 16 17 22 23 24 27 28 29 31 33 34 35 38 39
                            41 43 45 46 47 48 49         -> monotone, never returns to 0
```

A resource whose declared load is 125 % of capacity cannot have a stationary queue. Run A's queue was
flat because the resource was not being charged for the work it was doing
(`troubleshooting.md` S3).

### 8.3 The arithmetic that predicts both runs

`Run arithmetic`, `INFERRED` as a decomposition but every input is a printed number.

```
electrical installed hours = 4 electricians x 260 working days x 8 h = 8 320 h/year
work content per machine   = 44 h (uniform(36,52)) + 0.15 x 9 h rework wiring = 45.35 h
capacity at 100 %          = 8 320 / 45.35 = 183.5 machines/year     <- the 184 benchmark
run B: 0.933 x 183.5 = 171 predicted, 166 observed (-3 %, within one shift block of a year-end cut)
run A: 232 observed, which needs 232 x 44 = 10 208 h of electrical work from an 8 320 h resource
       -> 123 % load, reported as 66.5 %
```

So run B is consistent with the plant being what the specification says it is: one shift, five days,
8 320 electrician-hours, and a product that needs 45 hours of them. Run A is consistent with a plant
that works nights for free.

### 8.4 What these two runs do **not** settle

Whether a resumed operation keeps its **remaining** time or restarts the whole delay. Both readings
predict "the pool is charged only on-shift time", which is all the utilisation, queue and throughput
columns can see. `Unverified`, and section 6 is still the experiment that settles it: a 12-hour
operation logged at `enter`, `SUSPENDED`, `RESUMED`, `exit`, where the last interval is about 4 h if
time is preserved and about 12 h if it restarts.

### 8.5 The `Downtime` interaction, measured

Run A: `maintenanceCycles` (trigger `TRIGGER_CYCLIC`, `cyclesToOccurrence = uniform_discr(1,3)`,
`taskDuration` 0.5 h) fired **226** times for **238** paintings. `uniform_discr(1,3)` alone would give
one event per two paintings, i.e. about 119. The observed rate is roughly one per painting, which is
what the library description predicts once suspension is on: "Suspending servicing work because of
preemption increases the number of cycles", and an 8 h painting on 4 h shift blocks is suspended at
almost every block boundary.

Run B reproduces it (225 events, 237 cycles), so the cadence is a property of the configuration and not
a one-off. The consequence for a specification that counts maintenance per *cycle* is that the
configuration must be fixed **before** the expected event count is computed, not after
(`troubleshooting.md` S5).

---

## 9. The rule this produces

> In any model with a working calendar, the pair
> `suspendResumeEntities = true` + `taskPreemptionPolicy = self.PP_SEIZE_ANY_RESOURCE` is **not an
> optimisation, it is the definition of the calendar**. Without it the model does not have a one-shift
> plant; it has a 24-hour plant that reports one-shift costs.

Corollary, for the generator: `tools/build_telaiotech.py` writes the pair unconditionally in
`build_service()` and `validate()` fails the build if a `Service` lacks either parameter. The gate is
the reason this cannot silently regress - the first run proved that no structural check notices the
absence, because the file is perfectly well formed either way.

## Related

- `DONOR_ACQUISITION_GUIDE.md` - the one project that turns all of this into observed XML

- `catalog/STRUCTURE.md` section 13 - the list this document corrects for the library
- `.clinerules` 4.1 and 4.3 - time unit hours, schedules as objects
