# Troubleshooting - every failure this repository has actually met

Purpose: a future session must not rediscover a defect that already cost a round trip to the IDE.
Every entry is a **real failure on this machine**, with the console text, the cause, the fix and the
gate that now prevents it. Nothing here is invented, and nothing here is a generic AnyLogic FAQ.

Evidence vocabulary is `knowledge/README.md`. The extra label used only in this file:

- `Console` - the text below was copied from an AnyLogic build or run console, or from `traceln`.
- `Builder source` - the cause was read out of `tools/build_*.py` or `app/`.
- `Run arithmetic` - the conclusion is arithmetic performed on numbers a real run printed.

Environment for every entry unless stated: **AnyLogic 8.9.10 Personal Learning Edition**,
`C:\Program Files\AnyLogic 8.9 Personal Learning Edition`, Process Modeling Library 8.0.5,
Windows, Python 3.11 (standard library only).

How to use it:

1. Search this file for the exact console text before changing anything.
2. If the symptom is "it runs but the numbers are wrong", jump to section 3 - section 1 and 2 are
   crashes, section 3 is silent wrongness, and they need different tools.
3. When a new failure is repaired, add it here **and** add the gate. A defect that is not gated
   returns (`.clinerules` 8.6).

---

## 0. Which console am I reading

Three different consoles produce three different kinds of message, and confusing them is itself a
source of wasted rounds.

| Console | Where | What it can tell you | What it cannot |
|---|---|---|---|
| Build errors | AnyLogic IDE, Problems/Console panel after Build | Java/ECJ compile errors, missing library, unresolved identifiers | anything about behaviour |
| Runtime log | `traceln()` output in the run window, and `.AnyLogicPLE\Workspace8.8\<model>.alp_BUILD\` | counters, KPI probes, exceptions raised at run time | nothing about a mean (one run) |
| Generated sources | `.AnyLogicPLE\Workspace8.8\<model>.alp_BUILD\src.generated\<package>\*.java` | what the engine was told at start-up: `setStopTime`, `setRealTimeMode`, `setStartDate`, `setTimeUnit`, one field per block | what the clock actually did |

`Verified from generated Java` (2026-12-03): the third column of row 3 is the cheapest way to settle
a question about experiment configuration without running anything
(`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P10, P14).

---

## 1. Build-time failures (the project does not compile)

### T1. Four errors, one cause: the library was never declared

Worst entry in this file, because not one of the four messages mentions the library.
`Console`, TelaioTech AS-IS, 2026-12-03, first build:

```
Missing dependency: com.anylogic.libraries.processmodeling
maintenanceCycles cannot be resolved to a variable
orderRelease cannot be resolved
com.anylogic.libraries.processmodeling cannot be resolved to a type
```

**Cause** (`Builder source`): the project was built into a skeleton `.alp` created by hand in the
IDE. That skeleton contained no Process Modeling Library block, so its `<RequiredLibraryReferences>`
listed only `com.anylogic.libraries.modules.markup_descriptors`. The generator then wrote 43 PML
blocks underneath it and copied the declaration verbatim. AnyLogic only creates a Java field for a
block whose library is declared, so every reference to a block - from an `Event` action, from a
`Downtime`, from the generated class itself - fails to resolve, and the missing library surfaces
only as the first line.

**Fix**: the builder now emits the declaration itself. The version string is the one the library
reports about itself, not the AnyLogic version:

| Field | Value | Where it comes from |
|---|---|---|
| package | `com.anylogic.libraries.processmodeling` | every `PML` block's `<PackageName>` |
| version | `8.0.5` | `plugins\com.anylogic.process_modeling_library_8.9.10.*\lib\ProcessModelingLibrary.jar` -> `library.xml`; the same value the donor project carries |

**Gate**: every library package named by a block must appear in `RequiredLibraryReference`. Run
against the failed file it prints exactly

```
com.anylogic.libraries.processmodeling is used by the blocks but not declared in RequiredLibraryReference
```

`Verified in AnyLogic`: after the fix the whole project compiled, and the same gate passes on the
324 776-byte build.

### T2. `The left-hand side of an assignment must be a variable`

`Console`, TelaioTech AS-IS, second build, four errors from two blocks:

```
The left-hand side of an assignment must be a variable      (Main/failureRepair - Downtime, Main/maintenanceCycles - Downtime)
Syntax error on token ">", invalid AssignmentOperator        (same two blocks)
```

**Cause** (`Builder source`): `onDowntimeTriggered` is an **action** parameter. AnyLogic copies its
value into a method body, so it must be a *list of statements*. The generator had written a boolean
*expression* - the shape a condition parameter takes:

```
(boothMaintenances = boothMaintenances + 1) > 0
```

ECJ reads the parenthesised group as an assignment statement, then meets `>` where an assignment
operator must follow. Two blocks x two messages = the four errors, and no message names the
parameter, only the block.

**Fix**: write the statement.

```
maintenanceCycles.onDowntimeTriggered = boothMaintenances++;
failureRepair.onDowntimeTriggered     = boothFailures++;
```

**Gate**: every parameter whose name starts with `on` must end with `;` or with the `}` of a code
block, because a Java expression statement cannot be a bare condition. Reported form:

```
maintenanceCycles: action parameter 'onDowntimeTriggered' is not a statement list: '(boothMaintenances = boothMaintenances + 1) > 0'
```

`Verified in AnyLogic`: this is the general rule, not a `Downtime` quirk. Every `onEnter`,
`onExit`, `onExitTrue`, `onExitFalse`, `onTaskSuspended`, `onTaskResumed` parameter is an action.

### T3. `Duplicate name` on connectors

`Console`, generated `ProductionLine` model (2026-12-02): five `Duplicate name` errors.

**Cause** (`Observed`): generated connector names repeated. Connectors resolve their endpoints
**by name**, so a duplicate name makes the reference ambiguous.

**Fix/gate**: unique block names per class, and unique connector names. Standing gate in
`python tools/build_*.py --check` and `python -m app validate`.

### T4. A project with no model in it compiles perfectly

`Observed`, `templates/PmlDonor1/PmlDonor1.alp`, 2026-12-03: the file was created in the IDE,
compiled, saved - and contained zero elements. Three of the four open questions in
`SHIFT_AWARE_PROCESSING.md` stayed open because the "donor" had nothing in it.

**Checks, cheapest first** (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P14): `python tools/alp_inspect.py
<file>` shows `blocks=0`; `RequiredLibraryReference` has no `processmodeling`; the generated
`Main.java` has no block fields.

**Rule**: `Generate build sources` in `.metadata\.log` records a compile, never content.

### T5. `Main method not found in class <pkg>.Simulation`

`Console`, 2026-12-03, attempting a headless run:

```
Error: Main method not found in class pmldonor1_alp.Simulation
```

**Cause**: the experiment class AnyLogic generates has no `main`. **Consequence**: a compiled model
cannot be run from a command line on this machine; the only launcher is the IDE. That is why every
behavioural claim in this repository needs the user to press Run - the tooling cannot.

---

## 2. Runtime failures (it compiles, then stops or misbehaves)

### R1. `The choice for agent N changed before the agent transmission`

`Console`, supermarket, 2026-12-03:

```
root.routeLane: The choice for agent 4 changed before the agent transmission: it was false, but became true
```

**Cause** (`Verified in AnyLogic`): under the pull protocol a routing block may evaluate its condition
once to *choose the recipient* and again at *transmission*, and it raises this error when the two
readings differ. A condition that reads live queue sizes or draws `uniform()` differs by
construction.

**Fix**: `choiceIsVolatile = true` and `conditionIsProbabilistic = false` on every routing block whose
condition reads live state or draws a random number (`condition` as a `CodeValue` expression).

**Note**: the `false -> true` wording is the *condition value*, not the branch taken; it is not a
message about the routing being wrong.

**Gate**: both parameters required on every `SelectOutput` with a state-reading condition.
Closing evidence: gate G1, 81 of 299 agents into `leftBranch` (27.1 %) with no exception.

### R2. Every agent takes the same branch

`Observed` -> `Verified in AnyLogic`, supermarket first run: utilisation 99 % / 0 % / 0 %.

**Cause** (defect 3): a `<Variable Class="PlainVariable">` (`conditionValue`) was listed inside
`<Parameters>`. The block rejects the whole list, so `condition` stays unbound and the library
defaults apply - `conditionIsProbabilistic = true`, `probability = 0.5` - yet the observed split was
100/0, because the unbound block keeps its own internal default path.

**Fix**: `<Parameters>` lists exactly the class's `Parameter` variables, in declaration order, and
nothing else. For `SelectOutput` that is `conditionIsProbabilistic`, `condition`, `probability`,
`onAtEnter`, `choiceIsVolatile`, `onEnter`, `onExitTrue`, `onExitFalse`.

**Gate**: parameter list equals the class's declared `Parameter` set, in order
(`PML_BLOCK_REFERENCE.md` section 2).

### R3. `The agent cannot leave root.<block>.out`

`Console`, generated ProductionLine, 2026-12-02.

**Cause**: a downstream block's capacity or protocol refused the transfer (a full `Queue` with a
finite capacity, or a `Seize` without `maximumCapacity` holding an internal wait list).

**Fix**: inspect the downstream capacity and protocol before raising any capacity. Raising
`Queue.capacity` to infinity silences the symptom and hides the bottleneck the queue exists to
report.

### R4. The run takes a year of wall clock

`Verified from generated Java`: with the editor default, `Simulation.setupEngine` emits
`setRealTimeMode(true)` with `setRealTimeScale(1.0)`, and every `.alp` on this machine resolves to
`ExecutionMode = realTimeScaled`. A 8 760-model-hour horizon is then 8 760 wall-clock hours.

**Fix**: execution mode **As fast as possible** (*virtual time*) in the experiment. Also set the
start date to a Monday - the default is the day the project was created, which makes the first shift
boundary in any log impossible to read.

**Status**: TelaioTech AS-IS runs 8 760 h / 364 days in seconds, so the mode is right in that file;
the XML that carries it has no documented donor yet (cookbook P10).

### R5. The run stops at 50 000 agents

`Observed`, ProductionLine: the Personal Learning Edition cap on dynamically created agents.
**This is an edition limit, not a model defect** (`MODELING_RULES.md` 8.5). Do not "fix" it by
slowing arrivals unless the experiment actually needs more agents; say which one it is.

---

## 3. Silent wrongness (it runs, the console is clean, the numbers are wrong)

This is the expensive class: nothing crashes, `--check` passes, and the report is wrong. Every entry
below is from the TelaioTech AS-IS model, whose two runs are the reference pair: same file family,
same seed 12 345, same horizon 8 760 h / 364 calendar days, **one parameter pair different**.

| Marker | Run A (2026-12-03, `TelaioTech_ASIS.alp.bak`, 322 440 B) | Run B (2026-12-03, `TelaioTech_ASIS.alp`, 324 776 B) |
|---|---|---|
| Service suspension | on `painting` only (1 of 17) | on all 17 |
| shipped / released / WIP | 232 / 402 / 170 | 166 / 411 / 245 |
| `electrical` utilisation | 66.5 % | 93.3 % |
| `electrical` queue, end of run | 2 (flat all year) | 49 (monotone from 0) |
| `finalAssembly` utilisation | 31.3 % | 77.2 % |
| `test` utilisation | 62.0 % | 85.0 % |
| `booth` maintenance events / cycles | 226 / 238 | 225 / 237 |

`Run arithmetic` on the numbers the two consoles printed. This pair is the cleanest evidence in the
repository, because no other change was made between them.

### S1. The constraint looks under-loaded, its queue is flat, and output is too high

**Symptom** (Run A): `electrical` at 66.5 % with its queue pinned at 2 all year, throughput
232/year against a declared capacity of 184/year, `machining` at 29.6 % instead of 60 %.

**Test that finds it, without running anything else** - if a stage shipped N units and each unit
occupies it for W hours, the stage must have been busy at least N x W hours:

```
electrical    : 232 x 44 h = 10 208 h needed, 4 x 2 040 = 8 160 h installed -> >= 125 % load
                reported 66.5 % (about 23.4 h charged per machine)
finalAssembly : 232 x 68 h = 15 776 h needed, 10 x 2 040 = 20 400 h installed -> 77 % load
                reported 31.3 % (about 27 h charged per machine)
fat           : 232 x 18 h = 4 176 h needed, 2 x 2 040 = 4 080 h installed -> >= 102 % load
                reported 62.0 % (about 10.9 h charged per machine)
painting      : 238 x 8 h = 1 904 h needed, 1 x 2 040 = 2 040 h installed -> 93 % load
                reported 97.4 %   <- the only stage that matches
```

**Cause** (`Verified in AnyLogic` by Run B): a `Service` with the stock preemption policy does **not**
suspend when its resource unit goes off shift. The 44 h electrical job and the 68 h assembly job run
to completion through the night with nobody at the bench, and the pool is charged only the on-shift
fraction of the delay. A one-shift plant silently becomes a 24-hour plant.

The distortion scales with `delay / shift-block length`, which is why the four symptoms have one
cause and different sizes: 44 h and 68 h tasks are about ten shift blocks long and lose the most;
18 h tasks are four to five blocks and lose less; 8 h tasks are one block and lose nothing.

**Fix**: on every `Service` (and `Seize`),

```
suspendResumeEntities  = true                        XML: <Value Class="CodeValue"><Code>true</Code></Value>
taskPreemptionPolicy   = self.PP_SEIZE_ANY_RESOURCE  XML: <Value Class="CodeValue"><Code>self.PP_SEIZE_ANY_RESOURCE</Code></Value>
```

plus, on the `ResourcePool`, leave `endOfShiftTaskMayPreemptOtherTasks = true` (the default).

**Verified effect** (Run B): `electrical` 66.5 % -> 93.3 %, its queue 2 -> 49 and rising, throughput
232 -> 166. Mechanism and the still-open sub-questions: `SHIFT_AWARE_PROCESSING.md`.

**Gate**: a `Service` in a model with a schedule that lacks either parameter is a build error.

### S2. Throughput above what the bottleneck can physically do

Any throughput figure has a hard ceiling: `installed bottleneck hours / work content per unit`. Run A
reported 232/year where `electrical` could deliver `8 160 / 44 = 185`. Before believing any
throughput, compute that ceiling - it takes one line and it caught a 26 % error.

### S3. A flat queue in front of a declared-overloaded stage

`electrical` needed >= 125 % of its capacity, so its queue could only grow. It read 2 at every one of
the 52 weekly probes. **A queue that does not move in front of a stage whose load is above 100 % is a
configuration defect, not a lucky plant.** `.clinerules` section 6 already asks for this as a
qualitative gate ("queue non-stationary"); the weekly probe series is what makes it checkable.

Run B passes it: `electrical` queue reads 0, 2, 2, 3, 6, 7, 9, 10, 12, 14, 15, 16, 17, 22, 23, 24,
27, 28, 29, 31, 33, 34, 35, 38, 39, 41, 43, 45, 46, 47, 48, 49 at the weekly probes.

### S4. The WIP counter and the lead-time mean disagree - Little's law catches it

`Run arithmetic`, Run B:

```
WIP counter         = released - shipped = 411 - 166 = 245
lead time mean      = 2 887.6 h
arrival rate lambda = 166 shipments / 8 760 h
Little:  L = lambda x W = (166 / 8760) x 2887.6 = 54.7
```

245 against 54.7 is a factor of 4.5. **At least one of the two KPIs is wrong**, and no amount of
staring at utilisation finds it. Run A shows the same defect at 3.2x (170 against 52.7), so the
suspension repair did not cause it - it was always there.

**Cause** (`Builder source`, `tools/build_telaiotech.py`): lead time is instrumented with **one
global deque**:

```java
SOURCE_ON_EXIT = "tEntry.addLast(time());"
SINK_ON_ENTER  = "if (!tEntry.isEmpty()) { sumLeadTime = sumLeadTime + (time() - tEntry.removeFirst()); }"
```

`addLast` / `removeFirst` pairs the *oldest release* with the *next exit*, not with *its own* exit.
That is only correct if the flow is strictly first-in-first-out end to end. This model is not: it
forks and joins, it has a 15 % FAT rework loop that re-enters upstream of the sink, and 17 queues
with independent servers. The pairing is a permutation of the true one, and the entries of everything
still in the plant at t = 8 760 are never consumed.

**Fix**: put the timestamp on the entity, not in a shared queue - a variable on the entity class
(`agent.tEntry`), written in `Source.onExit`, read in `Sink.onEnter`. Cookbook P12 recommended
exactly that before the defect existed; this failure is the proof that the recommendation is not
optional for a model with rework loops, forks or non-FIFO queues.

**Standing check**: print `WIP counter` and `lambda x lead time` side by side in the probe. If they
differ by more than sampling noise, do not quote the lead time.

### S5. A maintenance cadence that matches the wrong count

Run A: 226 maintenance events for 238 paintings - roughly **once per painting**, where the
specification asked for once per `uniform_discr(1,3)` paintings.

`Verified from the library declaration`: the counter advances on every servicing cycle, and
"Suspending servicing work because of preemption increases the number of cycles". Each painting that
spans a shift boundary therefore contributes two or more cycles. With an 8 h operation on 4 h shift
blocks almost every painting spans a boundary - so the cadence is a consequence of suspension being
on, not a defect of its own.

**Rule**: when a cycle-triggered element is combined with suspension, predict the event count from
`suspensions per operation` before calling the rate wrong, and state which count the specification
means. Run B keeps the cadence (225 events / 237 cycles), so it is stable across the repair.

### S6. A cumulative mean read as a steady-state result

Run A's 82.61-calendar-day lead time was *below* the 89.5-day benchmark, which looked like good news.
It is an artefact: the plant starts empty. The weekly series is 0, 34, 80, 127, 176, 232 machines at
t = 168, 1 680, 3 360, 5 040, 6 720, 8 736 h - a marginal rate of 56 machines / 2 016 h = 243/year
while arrivals run at 402/year. A cumulative mean computed over a transient can sit below the truth
for the whole horizon and never settle. Run B: 120.32 days cumulative, still climbing.

**Rule**: for a saturated system quote the marginal rate over a stated window and the Little's-law
implied lead time, not the cumulative mean. Quantified warm-up numbers for this model are in
`experimentation_and_kpis.md` section 6.

### S7. Every static gate passed while the model was 26 % wrong

Run A's file passed `--check`, opened, compiled and ran to the end. It was wrong by 26 % on
throughput and by a factor of three on lead time. **A structural gate can never say a model is
physically correct** - only that it is not malformed. Keep those two sentences apart in every report
(`verification_validation.md` section 1, `MODEL_VALIDATION_CHECKLIST.md` level 2.5).

---

## 4. Tooling and workflow failures (nothing to do with AnyLogic)

These cost as much time as the model defects, so they are recorded with the same care.

### W1. The terminal drops the output of a command that clearly ran

`Observed`, repeatedly on this host: `run_commands` reports
`[Command completion could not be observed]`, and the output may be missing entirely, while the
command itself succeeded.

**Workaround that always works**: have the command write its result to a file, then read the file.

```powershell
... | Out-File -Encoding UTF8 'C:\Users\<user>\.cline\data\workspaces\chat\_out.txt'
```

then read `_out.txt`. Do not re-run the command "to see the output" - it usually worked.

**Second consequence**: a command can report exit code 1 while its output is intact (a pipeline
quirk of `ForEach-Object` output). Verify by reading the artefact, not the exit code.

### W2. `search_codebase` indexes a different root than the repository

`Observed`, 2026-12-03: a search for `tEntry` returned hits from `Temp/slices2.ps1` and `_c_ev.py` -
scratch files that live in the Cline workspace - and **no** hit in `tools/build_telaiotech.py`, which
defines it. Do not conclude "the code does not contain X" from a `search_codebase` miss. Cross-check
with

```powershell
Select-String -LiteralPath <file> -Pattern 'x' | ForEach-Object { $_.LineNumber, $_.Line }
```

### W3. An IDE save silently overwrites a regenerated model

`Observed` risk, TelaioTech AS-IS: the model file is generated by `tools/build_telaiotech.py` *and*
open in the AnyLogic editor. Saving the stale tab writes the old content back over the repaired file,
and the next Build reproduces the pre-fix errors.

**Rule**: after regenerating a file that is open in the IDE, close the tab **without saving**, then
reopen. Diagnostic: if a fix "did not take", compare the file size against the size the generator
reported before investigating anything else (324 776 vs 322 440 bytes in this case).

**Precaution**: keep `<Model>.alp.bak`. It is the artefact that produced the last known console, and
without it a before/after comparison such as section 3's table is impossible.

### W4. A heavy command run twice in one turn

`Observed`: two `python -m app ...` invocations stacked, machine unresponsive, terminal unusable.

**Rule**: `.clinerules` section 8 caps Cline at one shell process, and section 8.1 makes
`scripts\Invoke-Guarded.ps1` mandatory for `python -m app`, `python -m unittest` and the three heavy
`scripts\*.ps1`. Never batch them.

---

## 5. Diagnostic order for "the model builds and runs, but the numbers are wrong"

Cheapest first. Stop at the first test that fails; do not skip to tuning a distribution.

| # | Test | Cost | If it fails |
|---|---|---|---|
| 1 | `released` from the probe vs the specification's arrival rate (e.g. 402 vs 408/year) | 0 | the arrival expression or the horizon is wrong - nothing downstream is worth reading |
| 2 | ceiling: `bottleneck installed hours / work content` vs reported throughput | 1 line | work content is not being charged - S1, S2 |
| 3 | `utilisation x installed hours / mean work content` vs `shipped` | 1 line | the stage is not doing the work it reports - S1 |
| 4 | queue at each stage with declared load > 100 %: non-stationary over the probe series? | read the probe lines | S3 |
| 5 | `WIP counter` vs `lambda x lead time` (Little) | 1 line | lead-time instrumentation or WIP definition - S4 |
| 6 | cumulative vs marginal throughput over the last quarter | 2 lines | you are reading a transient - S6 |
| 7 | event counts (maintenance, failures) vs the specification's rate | 1 line | trigger type or cycle counting - S5 |

Only after all seven: touch a distribution. `MODELING_RULES.md` 8.6 - every confirmed defect becomes a
gate, or it comes back.

## Related

- `SHIFT_AWARE_PROCESSING.md` - the mechanism behind S1, and what is still unverified
- `PML_BLOCK_REFERENCE.md` - the serializations that avoid T1-T3 and R1-R2
- `MODEL_VALIDATION_CHECKLIST.md` - the same tests as a pre-publication list
- `PROJECT_LOG.md` - the dated history these entries were extracted from





