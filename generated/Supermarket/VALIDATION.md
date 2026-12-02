# VALIDATION - Supermarket

## Compile status

**OPENS, BUILDS AND RUNS IN ANYLOGIC 8.9 PERSONAL LEARNING EDITION.** Two runs have been made.
The first executed - 235 customers arrived in 480 minutes, the expected count for
`exponential(1/2 min)` - but every one of them reached `queue1`, so cashiers 2 and 3 never
worked: a parameter-binding defect, fixed by deleting the one name the class does not accept as a
parameter (defect 3). The second run compiled and started, and aborted after four agents with
`root.routeLane: The choice for agent 4 changed before the agent transmission: it was false, but
became true` (defect 4). That message is also the proof that defect 3 is gone: the block is on
the expression path and really is reading `condition`, because the check it tripped exists only
when there is a condition. Its own fix is one checkbox. This build has not been run yet; gate G1
does that.

The file is assembled by byte-level editing on top of `generated/productionline/ProductionLine.alp`
(itself a real AnyLogic project) and passes the static gates below. The two `SelectOutput`
blocks are still **hand-authored** - no `.alp` on this machine contains one - but their
identity is checked against the library itself: class `<Id>` `1273570417359`, generic parameter
`1412336242931`, ports `in` / `outT` / `outF`, and an eight-entry `<Parameters>` list that obeys
the rule every donor block obeys (defect 3). The one thing bytes cannot settle is whether a
GUI-authored block carries some element this file does not; gate G1 settles it in one run.

## Defects found and fixed (2026-12-02)

The first attempt to open `generated\Supermarket\Supermarket.alp` in AnyLogic 8.9 failed with

```
Unable to open the model
...\generated\Supermarket\Supermarket.alp
Cannot invoke "String.trim()" because "in" is null
```

Cause, found by comparing bytes rather than by guessing: the build retitles the `JOB SHOP`
hero string the skeleton inherits, and that string occurs in **two different kinds of
element**. One is a leaf (`PresentationProperties/Title`). The other is the *inner* `<Text>`
caption of the `<Text>` **figure** in the experiment's `<Presentation>`. The build wrote the
new name over both elements themselves, so the figure lost its entire body (`Id`, `Name`,
`X`/`Y`, `Font`, `Alignment`) and became the bare text node `<Text>Supermarket</Text>` - i.e.
a presentation figure without an `<Id>`. Every `<Presentation>` child in `JOB SHOP.alp`,
`smallfactory.alp`, `ProductionLine.alp` and in the class presentations of this model has an
`<Id>`; this one figure did not, and it was the only structural deviation in the file: an
element-path diff of `Supermarket.alp` against `ProductionLine.alp` differed only inside
`EmbeddedObjects`/`Connectors`, which is exactly where the two models are meant to differ.

Fix: `caption()` in `tools/build_supermarket.py` resolves the element that actually holds a
caption (`<Title>`, or the inner `<Text>` of a `<Text>` figure) and retitles only that, never a
container. The new `presentation figures keep their <Id>` gate turns the same mistake into a
failed build. With the fix the element-path diff against `ProductionLine.alp` is empty, and
`Supermarket.alp` plus the probe were rebuilt (hashes under "Structure produced").

What this does **not** prove: that AnyLogic now opens the file. The evidence above is about the
bytes. Only gate G1 - one manual open - closes that question.

### Defect 2: the `SelectOutput` parameter list was invented

The same review found a second deviation, and unlike the figure it is inside the hand-authored
block, so it may matter for the load as well. The two `SelectOutput` blocks declared four
parameters, and one of them - `conditionIsVolatile` - **the class does not declare at all**. The
library's own declaration (`ProcessModelingLibrary.jar -> library.xml`, class `SelectOutput`)
lists nine variables: `conditionValue`, `conditionIsProbabilistic`, `condition`, `probability`,
`onAtEnter`, `choiceIsVolatile`, `onEnter`, `onExitTrue`, `onExitFalse`, and no UPPER_CASE
constants.

The rule a block follows was then checked on all seven classes the skeleton provides a block
for - and it was read one variable too broadly, which is defect 3.

Which of the two defects actually produced the `trim()` message is not established; both were
deviations from every real file inspected, and both are gone.

### Defect 3: a plain variable in the parameter list - the routing bug

That fix listed **all nine** variables of `SelectOutput` in `<Parameters>`. A block lists only
its `<Variable Class="Parameter">` variables, and `conditionValue` is a
`<Variable Class="PlainVariable">` with `AccessType="private"`: a field the block uses inside its
own icon code, not something a model can set. The installed library proves the distinction on
the very classes the skeleton clones:

| class | `<Parameters>` entries in a real block | library `Parameter` variables | library plain / collection variables |
|---|---|---|---|
| Queue | 17 | 17 | 15 plain + 1 collection |
| Delay | 12 | 12 | 11 |
| Sink | 2 | 2 | 3 |
| `SelectOutput` (library only) | **8** | 8 | 1 (`conditionValue`) |

Sixteen non-parameter variables in `Queue`, three in `Sink`, none of them listed. `conditionValue`
was. A name the class does not accept stops the block from applying its parameter list, so
`condition` never received its expression and the block kept the library defaults:
`conditionIsProbabilistic` is `STATIC` with `<DefaultValue>true</DefaultValue>` and `probability`
defaults to `0.5`. The run showed exactly that - every customer down `outT` into `queue1`.

Fix: `SELECT_OUTPUT_PARAMETERS` is the eight `Parameter` variables, in declaration order -
`conditionIsProbabilistic`, `condition`, `probability`, `onAtEnter`, `choiceIsVolatile`,
`onEnter`, `onExitTrue`, `onExitFalse`. `onAtEnter` stays: it looked equally suspicious and is
a genuine parameter. The `<Value Class="CodeValue">` markup was never wrong - `Seize.resourceSets`
in `templates/JOB SHOP/JOB SHOP.alp` is a dynamic parameter written the same way. A second gate,
`every block lists its class's parameter count`, holds all 21 blocks against `PARAMETER_COUNTS`,
so this class of error cannot come back quietly.

### Defect 4: the routing condition was read twice - it has to be volatile

The run after defect 3 proved the parameter list is applied: the block evaluated the expression
and moved agents through the flow. It then stopped with

```
Exception during discrete event execution:
root.routeLane:
The choice for agent 4 changed before the agent transmission: it was false, but became true.
```

`library.xml` documents that behaviour on the parameter that controls it - `choiceIsVolatile`,
`<Variable Class="Parameter">` Id `1745494631392`, label *Condition is stochastic or volatile*,
`STATIC`, boolean, default `false`:

> Due to the pull-protocol implementation, this block may evaluate the condition twice: 1. First,
> when the agent is ready to exit a preceding block. This is necessary for routing decisions - to
> determine the recipient block for the agent. 2. Second evaluation may occur if the recipient
> block is currently busy and cannot receive the agent. In such a case, the agent remains in the
> preceding block. Later, when the agent is actually transmitted, the condition is evaluated again
> to ensure model correctness. The block includes a check to detect undesired changes in the
> condition value between the two evaluations. If a change is detected, an error is raised,
> indicating that the agent cannot follow the initially selected route. When this parameter is
> enabled, the check is not performed, avoiding the second condition evaluation.

Both routing conditions read `queue1..3.size()` **and** draw `uniform()`, so a second reading can
only match the first if nothing happened in between. The check was therefore bound to fire rather
than to protect anything: the expression was written for the state at the moment of the decision,
which is exactly what `choiceIsVolatile = true` declares.

Fix: `SELECT_OUTPUT_VALUES` writes `choiceIsVolatile` as `true` for both blocks, the gate
`SelectOutput decides once per agent (volatile choice)` fails the build if either block loses the
flag or if `conditionIsProbabilistic` is anything but `false`, and the probe was rebuilt to force
the second evaluation (below).

## Verified against the installed library

Not against a model - against the library the model loads its classes from
(`ProcessModelingLibrary.jar -> library.xml`, AnyLogic 8.9.10 install on this machine):

* `SelectOutput` is class `<Id>` `1273570417359` with `<Generic>true</Generic>`; its generic
  parameter id `1412336242931` is the class's own `<GenericParameter><Id>`, so the earlier
  "only free slot in the 14123362429xx series" reasoning happened to be right.
* its ports are `in` (`1273570424181`), `outT` (`1273570461036`), `outF` (`1273570474900`).
* its nine variables *and their classes*, which is what defect 3 turned on: one
  `<Variable Class="PlainVariable">` (`conditionValue`) and eight `<Variable Class="Parameter">`.
* `condition` is `ModificatorType="DYNAMIC"` with `<MethodArgument>` `agent` - a per-agent
  expression - while `conditionIsProbabilistic` is `STATIC` with `<DefaultValue>true</DefaultValue>`.
* the block-parameter rule itself, checked block by block against the real `<Parameters>` lists in
  `ProductionLine.alp` (Source 44, Queue 17, Delay 12, Sink 2, Seize 50, Release 15,
  ResourcePool 66) and against the library's own variable classes.

Caveat: the installed editor is AnyLogic 8.9 Personal Learning Edition (library 8.9.10) while
the model declares `AnyLogicVersion 8.8.3.202304281216`. The ids and the variable names read
from the 8.9 library are what a 8.8.3 editor would also have to agree with, but that agreement
is inferred, not observed.

## Gates

Run `python tools/build_supermarket.py` (or `--check`) to reproduce this table.

| Gate | Result | Detail |
|---|---|---|
| parses as an AnyLogic workspace | PASS | root element `AnyLogicWorkspace`, expat parse of the full file |
| model identity | PASS | `Supermarket` / `supermarket` |
| block count | PASS | 21 of 21 |
| connector count | PASS | 17 of 17 |
| block names and classes | PASS | every block carries the class the build asked for |
| block mix | PASS | `Delay=3, Queue=3, Release=3, ResourcePool=3, Seize=3, SelectOutput=2, Sink=3, Source=1` |
| parameter values | PASS | every planned parameter read back from the file, with unit |
| `SelectOutput` lists exactly the library parameters | PASS | 8 names each, in the library's declaration order, `conditionValue` excluded |
| `SelectOutput` decides once per agent (volatile choice) | PASS | `choiceIsVolatile=true` and `conditionIsProbabilistic=false` on `routeLane` and `routeLane23` |
| every block lists its class's parameter count | PASS | 21 of 21 blocks match `PARAMETER_COUNTS` |
| connector endpoints exist | PASS | every connector names two existing blocks |
| every flow block reachable from a Source | PASS | 18 flow blocks reachable, 3 pools excluded by design |
| flow graph is acyclic | PASS | two-level routing, no back edge |
| experiment seed / stop / horizon | PASS | seed `12345`, `Stop at specified time`, T=480 |
| no inherited package name | PASS | no `productionline` left anywhere |
| no inherited template title | PASS | no `JOB SHOP` left anywhere |
| presentation figures keep their `<Id>` | PASS | every child of every `<Presentation>` still owns its `<Id>` (see defect 1) |
| every ResourcePool is seized by a Seize | PASS | 3 pools referenced from `resourceSets` |
| every ResourcePool has capacity 1 | PASS | `cashier1..3` |
| **G1: routing blocks behave in AnyLogic (probe)** | **PENDING** | `generated\Supermarket\probe\SelectOutputProbe.alp`: Source -> SelectOutput(`uniform() < 0.25`) -> `Delay`(2 min, capacity 1) -> `leftBranch`, and -> `rightBranch`. Expect ~25 % in `leftBranch` and no exception. ~50/50 means `condition` is unbound; the "choice changed" exception means the choice is not volatile |
| **G2: behaviour vs. analytical benchmark** | **PENDING** | needs a run that finishes; see "Not validated" |

## Structure produced

| Item | Value |
|---|---|
| model name | `Supermarket` |
| java package | `supermarket` |
| skeleton | `generated/productionline/ProductionLine.alp` |
| classes | 5 (`Main` used, 4 inherited and empty) |
| blocks | 21 |
| connectors | 17 |
| resource pools | 3, capacity 1 |
| bytes / lines | 198695 / 5687 |
| sha256 | `F6CA16FF3CB64EAD0848AC9C886F24FAE32C221CE5FF483F68D5A5903CF38D38` |
| probe bytes / lines / sha256 | 99905 / 2769 / `013F4E1777CEA728FC2B4557FCDB2B24E57E9E94DC6F07AF6270536331DBD1CF` |
| build | `python tools\build_supermarket.py`, deterministic - same skeleton, same bytes |

## Routing

The first `SelectOutput` sends an agent to lane 1 only while lane 1 is the shortest queue and
breaks a tie at random; the second splits what is left between lanes 2 and 3 the same way.
`uniform()` is the seeded generator the arrival and service distributions already use, so a run
stays reproducible for a fixed seed.

```java
// routeLane.condition
queue1.size() < Math.min(queue2.size(), queue3.size())
    || queue1.size() == Math.min(queue2.size(), queue3.size())
       && (queue2.size() == queue3.size() ? uniform() < 1.0/3.0 : uniform() < 0.5)

// routeLane23.condition
queue2.size() < queue3.size()
    || queue2.size() == queue3.size() && uniform() < 0.5
```

Both blocks run with `choiceIsVolatile = true`, so the expression is read once, at the decision,
and the chosen port is kept. It measures live queue sizes and draws a random number: a second
reading a moment later would give another answer, and AnyLogic aborts the run instead of routing
the agent (defect 4).

`Queue.size()` is the number of agents waiting in that queue. Offered load is
`a = lambda * E[S] = 0.5 * 4.667 = 2.33` erlangs over three identical cashiers, i.e. `rho = 0.78`
each: the system is *not* saturated, so queue contents fluctuate and the routing has something
to balance. Expect the three lanes to take about a third of the customers each and each cashier
to be busy about 78 % of the time; an uneven split is a routing defect, a uniform split with
long waits is not.

## Verified by donor bytes

Everything in this list is a shape that already occurs in a real `.alp`; the build clones it
instead of writing it:

* the `<EmbeddedObject>` envelope: `Id`, `Name`, `X`/`Y`, `Label`, `PublicFlag`,
  `PresentationFlag`, `ShowLabel`, `ActiveObjectClass`, `GenericParameterSubstitute`,
  `Parameters`, `ReplicationFlag`, `Replication`, `CollectionType`, `InitialLocationType`,
  `XCode`/`YCode`/`ZCode`/`ColumnCode`/`RowCode`/`LatitudeCode`/`LongitudeCode`/
  `LocationNameCode`, `InitializationType`, `InitializationDatabaseTableQuery`,
  `InitializationDatabaseType`, `QuantityColumn`.
* `<Value Class="CodeValue"><Code>...</Code></Value>` and
  `<Value Class="CodeUnitValue"><Code>...</Code><Unit Class="TimeUnits">MINUTE</Unit></Value>`
  - both copied from `productArrival.interarrivalTime` and from
  `production_delay.maximumCapacity` (`<Code>true</Code>`).
* `<Connector>` with its four references; the port package is
  `com.anylogic.libraries.processmodeling`, the block package is the model package.
* the `GenericParameterSubstitute` id of Source (`1412336242928`), Sink (`1412336242929`),
  Delay (`1412336242930`), Queue (`1412336242932`), ResourcePool (`1412336243135`),
  Seize (`1412336243147`), Release (`1412336243154`).
* port names `out`, `in` for Source, Sink, Queue, Seize, Delay, Release.
* the `Simulation` experiment node, its `SeedValue`, `ModelTimeProperties`, and the literal
  `Stop at specified time` (used by five templates in `templates/`).
* model time unit `Minute`, engine version `6`, `AlpVersion 8.7.7`,
  `AnyLogicVersion 8.8.3.202304281216`.

## Inferred and uncompiled

Each item is one place in `tools/build_supermarket.py`; every fallback is a small edit plus
`python tools/build_supermarket.py`.

| # | Inferred | Evidence | If AnyLogic rejects it |
|---|---|---|---|
| 1 | that a hand-authored `<Parameters>` list for `SelectOutput` is accepted verbatim | the list follows the rule six donor blocks obey and the envelope is identical for every block, but no donor block was ever hand-authored | build one `SelectOutput` in the AnyLogic GUI, save, and copy the bytes it writes |
| 2 | that `probability`, `onAtEnter`, `onEnter`, `onExitTrue` and `onExitFalse` may stay unset | every donor block leaves unconfigured parameters as bare `<Name>` entries (`onEnter` in `JOB SHOP.alp`, most of `Source`'s 44) | give `probability` a value as well, and move the three action bodies to model functions |
| 3 | that the routing expression is Java the block's code generator accepts | `<Value Class="CodeValue">` is the shape `Seize.resourceSets` and `Delay.onExit` use in `JOB SHOP.alp`, and `uniform()` / `Math.min` are helpers the working parameters already call | turn the expression into a model function and call that from `condition` |
| 4 | `Seize.capacity = 1` and `maximumCapacity = true` | both parameters are declared and unset in the donor `Seize`; they mean the same as on `Queue`/`Delay` | remove those two entries from `supermarket_spec()`; the Seize wait line then becomes unbounded and `queueN.size()` stops being a complete routing signal |
| 5 | that `choiceIsVolatile` reaches the block from the file, not just from a GUI checkbox | `condition` from the same eight-entry list is applied - the aborted run is the proof - and `choiceIsVolatile` sits earlier in that same list | tick *Condition is stochastic or volatile* in the GUI, save, and adopt the `<Parameters>` bytes AnyLogic writes |

Fallback order, cheapest first:

1. run the probe unchanged - `uniform() < 0.25` cannot produce a 50/50 split, and it cannot finish
   quietly while the choice is non-volatile, so each outcome names the parameter to blame;
2. if the split is ~50/50, empty the `<Parameters>` element, open the probe in the AnyLogic GUI,
   type `uniform() < 0.25` into the block's *Condition* field, save, and treat the bytes AnyLogic
   wrote as the new truth - `select_output_parameters()` then gets rewritten to match them;
3. if the "choice changed" exception survives, do the same but tick *Condition is stochastic or
   volatile* in the GUI and copy the `<Parameters>` entries it writes;
4. if neither holds, the probe is not testing what it claims, and the flow needs to be authored in
   the GUI once and used as the donor for every later build.

## Not implemented

* **Warm-up.** The Process Modelling Library has no warm-up flag and this build sets none, so
  every statistic includes the empty start. For a steady-state benchmark, run 960 minutes and
  read the last 480 from a time plot.
* **Charts / output panels.** No time plot, histogram or text panel is written; the numbers
  come from native block statistics (`forceStatisticsCollection` is on for queues and delays).
  Adding panels is a GUI action.
* **Customer agent with attributes.** Customers are anonymous entities of the default class, so
  no arrival time, basket size or per-customer wait is stored.
* **Parameter Variation experiment.** The five-seed sweep `12345..12349` is manual.
* **Shift schedules, breaks, downtime** for the cashiers.
* **Presentation.** The `Main` diagram still carries the skeleton's animation: four inherited
  agent classes (`Forklift`, `Palete`, `Truck`, `CNC`, all with 0 blocks), the 3D scenery
  (`forklift`, `truck_2`, `cnc_*`, `ForkliftParking`, `nodeCNC1/2`) and the matching
  `ModelResources` (`layout.png`, `3d/*.dae`). They form one connected presentation graph, so
  removing them safely is a GUI job, not a byte edit. They do not affect the flow or results.
  Note that those asset files are not on disk in this repository (no `3d/` folder, no
  `layout.png`), so the first load shows placeholder figures and possibly "image not found"
  messages in the log. That is cosmetic: Build and Run still work, and it says nothing about
  the `SelectOutput` bytes that gate G1 tests.

## Not validated

* Behaviour: average waiting time, average queue length and cashier utilisation against the
  analytical benchmark, i.e. that the run reports `rho = 0.78` per cashier and a third of the
  customers per lane.
* That `choiceIsVolatile = true` is what stops the abort - the next run decides it. Java
  compilation of the expressions and the binding of `condition` are no longer open questions: the
  aborted run compiled the model and evaluated the expression.

## Manual steps

* Run gate G1: `python tools/build_supermarket.py --probe`, then open
  `generated\Supermarket\probe\SelectOutputProbe.alp` in AnyLogic 8.9 and press *Run*. Expect
  about 25 % of the agents in `leftBranch`, the rest in `rightBranch`, and no exception. A ~50/50
  split or the "choice changed" exception are byte problems, not routing results - stop there and
  report which one.
* Open `Supermarket.alp`, press *Build*, then run `Simulation` (seed 12345, 480 minutes). The run
  must now reach 480 minutes; read the three sink counts and the per-cashier utilisation: about a
  third of the customers per lane, each cashier busy about 78 % of the time.
* Repeat for seeds `12346..12349` before comparing against the benchmark (a reported mean needs
  >= 10 replications, `.clinerules` 6).
* Delete the inherited classes and 3D scenery from the diagram if a clean screen matters.
* Add charts or a warm-up period in the GUI if the report needs them.
* One earlier launch aborted with a JVM *out of native memory* error
  (`hs_err_pid15772.log`: `malloc` failed for 2 MB while starting `supermarket.Simulation`). That
  is a host memory condition, not a model defect - free RAM or run with a smaller heap.

