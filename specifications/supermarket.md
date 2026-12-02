# Supermarket - model specification

Status: opens, builds and runs in AnyLogic 8.9 Personal Learning Edition. Two runs exist; the
second aborted at the fourth customer on a routing defect that is now fixed and gated, and the
corrected build has **not** been run yet - that is gate G1. Gates G1 and G2 are **PENDING**, so
no behavioural number in this document is a result.

Source of truth for this model. The friendly design note in `specifications/supermarket.json`
is kept as written by its author; this document is the reading of it that the build follows,
so nothing about units, block choice or benchmark is decided inside code.

Machine-readable twin: `specifications/supermarket.json`. Nothing in the pipeline reads it
(see D4) - `tools/build_supermarket.py` hardcodes the same values in its `supermarket_spec()`
function, so the two must agree by inspection. Section 3 gives a JSON line number for every
figure.

Build record: `generated/Supermarket/README.md` (what it does, how to run it),
`generated/Supermarket/VALIDATION.md` (defects found by running it, the static gates, what is
inferred) and `generated/Supermarket/GENERATED.md` (manifest).

## 1. Settings

| Parameter | Value | Source |
| --- | --- | --- |
| Model time unit | `MINUTE` | `time_unit` = `minutes` (line 4); see D1 for why this is minutes and not hours |
| Horizon `<FinalTime>` | `480` | `simulation.duration_minutes` = 480 (line 84) |
| Seed | `12345` | `simulation.seed` = 12345 (line 85) |
| Manual seed sweep | `12346`, `12347`, `12348`, `12349` | `simulation.manual_seed_sweep` (line 86) |
| Warm-up | `0` | `simulation.warm_up_minutes` = 0 (line 87) |
| Stop condition | `Stop at specified time` | written by the build; the `experiment seed / stop / horizon` gate reads it back |
| Project name | `Supermarket` | `project_name` (line 2) |
| Output folder | `generated/Supermarket/` | `artifact` (line 90); see D2 for the CamelCase |

`<FinalTime>` is written into the `.alp` verbatim, in model time units, never converted: with a
Minute model the number must therefore be 480. A value of 8 here would silently give an
8-minute run - the same trap as `production_line.md` section 1.

Warm-up is declared as 0 because the Process Modelling Library has no warm-up flag and this
build sets none, so every statistic includes the empty start. A steady-state reading needs a
960-minute run with the last 480 minutes taken from a time plot (`VALIDATION.md`, "Not
implemented"); declaring a nonzero `warm_up_minutes` here would promise something the file
cannot do.

## 2. Entities and resources

| Kind | Name | Value | Source |
| --- | --- | --- | --- |
| Entity (agent) | `Customer` | interarrival `exponential(1.0/2.0)` MINUTE, i.e. mean 2 min | `entities[0].interarrival_time_minutes` = exponential, mean 2 (lines 9-12) |
| Resource pool | `cashier1` | capacity 1, no shift pattern | `resources[0]` (line 16) |
| Resource pool | `cashier2` | capacity 1, no shift pattern | `resources[1]` (line 17) |
| Resource pool | `cashier3` | capacity 1, no shift pattern | `resources[2]` (line 18) |

Three pools of capacity 1, not one pool of capacity 3: the shortest-queue rule needs three
separately addressable servers, and each pool name appears directly inside the `resourceSets`
parameter of the matching Seize block.

Interarrival is written as a division on purpose - `exponential(1.0/2.0)`, not `exponential(2)`
- because AnyLogic's `exponential(lambda)` takes the **rate**, not the mean. The note gives a
mean of 2 minutes, so the rate is 0.5 per minute; `exponential(2.0)` would mean a mean of 0.5
min and 60 arrivals per minute.

## 3. Process flow and routing

| # | Block type | Name | Parameters | Source |
| --- | --- | --- | --- | --- |
| 1 | `Source` | `customerArrivals` | `interarrivalTime = exponential(1.0/2.0)`, `MINUTE` | `entities[0]` (lines 9-12) |
| 2 | `SelectOutput` | `routeLane` | `condition = queue1.size() < Math.min(queue2.size(), queue3.size()) \|\| queue1.size() == Math.min(queue2.size(), queue3.size()) && (queue2.size() == queue3.size() ? uniform() < 1.0/3.0 : uniform() < 0.5)`, `conditionIsProbabilistic = false`, `choiceIsVolatile = true` | `routing[0]` (lines 22-27) |
| 3 | `SelectOutput` | `routeLane23` | `condition = queue2.size() < queue3.size() \|\| queue2.size() == queue3.size() && uniform() < 0.5`, `conditionIsProbabilistic = false`, `choiceIsVolatile = true` | `routing[1]` (lines 30-35) |
| 4 | `Queue` | `queue1` (resp. `queue2`, `queue3`) | `capacity = 100`, `maximumCapacity = true`, `forceStatisticsCollection = true` | `processes[n].queue_capacity` = 100 (lines 43, 55, 67) |
| 5 | `Seize` | `cashierSeize1..3` | `resourceSets = { { cashierN } }`, `capacity = 1`, `maximumCapacity = true` | `processes[n].resource` (lines 42, 54, 66) |
| 6 | `Delay` | `serviceDelay1..3` | `delayTime = triangular(2,4,8)` MINUTE, `maximumCapacity = true`, `forceStatisticsCollection = true` | `processes[n].processing_time_minutes` (lines 44-49, 56-61, 68-73) |
| 7 | `Release` | `cashierRelease1..3` | none (library defaults) | implied by the pool |
| 8 | `Sink` | `customerLeft1..3` | none | throughput in `outputs` (line 77) |

Connections, in order:

    customerArrivals -> routeLane --true-->  queue1 -> cashierSeize1 -> serviceDelay1 -> cashierRelease1 -> customerLeft1
                                 --false--> routeLane23 --true-->  queue2 -> cashierSeize2 -> serviceDelay2 -> cashierRelease2 -> customerLeft2
                                                        --false--> queue3 -> cashierSeize3 -> serviceDelay3 -> cashierRelease3 -> customerLeft3

`true` leaves through `outT`, `false` through `outF`. A lane is taken only while it is strictly
the shortest, and a tie is broken at random, so three identical cashiers share the load instead
of a fixed preference filling lane 1 first. Two `SelectOutput` blocks express "take the minimum
of three" without a loop, so the flow graph stays acyclic - which the `flow graph is acyclic`
gate checks.

### Why both blocks are volatile

`choiceIsVolatile = true` (lines 25 and 33) is not a style choice. `library.xml` documents it on
the parameter itself: because of the pull-protocol implementation the condition may be evaluated
twice - once when the agent is ready to leave the preceding block, to choose a recipient, and
again when the agent is actually transmitted, "to ensure model correctness". If the two answers
differ, AnyLogic raises `The choice for agent N changed before the agent transmission` and the
**run aborts**. Enabling the parameter skips the check and keeps the first decision.

Both conditions read live `queueN.size()` **and** draw `uniform()`, so a second reading can only
match the first if nothing happened in between. Leaving the flag off made that abort certain
rather than merely possible: it fired at the fourth customer on 2026-12-02 (`VALIDATION.md`,
defect 4). The build writes `choiceIsVolatile = true` and a gate,
`SelectOutput decides once per agent (volatile choice)`, fails if either block loses the flag or
if `conditionIsProbabilistic` is anything but `false`.

`uniform()` is the seeded generator the arrival and service distributions already use, so a run
stays reproducible for a fixed seed. `Queue.size()` is the number of agents waiting in that
queue, i.e. the signal the routing rule balances.

## 4. What the specification implies (derived, no new data)

Using only the numbers in sections 2 and 3, with minute as the time base: lambda = 0.5 per min,
triangular(2,4,8) so E[S] = (2+4+8)/3 = 4.667 min and mu = 1/4.667 = 0.2143 per min, c = 3.

| Quantity | Formula | Value |
| --- | --- | --- |
| Mean service time `E[S]` | (min + mode + max) / 3 | 4.667 min |
| Arrival rate `lambda` | 1 / 2 min | 0.5 customers/min |
| Service rate `mu` | 1 / E[S] | 0.2143 customers/min |
| Checkout capacity | `c * mu` = 3 / 4.667 min | 0.643/min = 38.6 customers/h |
| Offered load `a = lambda / mu` | 0.5 * 4.667 | 2.333 erlangs |
| Traffic intensity `rho = a / c` | 2.333 / 3 | 0.778 |
| Expected arrivals in 480 min | 0.5 * 480 | 240 customers |
| M/M/3 `P0` | `[1 + a + a^2/2 + a^3/(3!(1-rho))]^-1` | 0.0642 |
| M/M/3 `Lq` | `P0 * a^3 * rho / (3!(1-rho)^2)` | 2.14 |
| `Wq` | `Lq / lambda` | 4.28 min |
| `W` (time in system) | `Wq + 1/mu` | 8.95 min |
| `L` | `lambda * W` | 4.47 |

These are the acceptance targets for the model, but they are an **upper bound**, for two reasons
that both push in the same direction:

- the M/M/3 formulas assume exponential service (`CV = 1`), while triangular(2,4,8) has
  `sd = sqrt(28/18) = 1.247` min, i.e. `CV = 0.267`. Low service variability means a shorter
  wait than the exponential benchmark for the same utilisation.
- the shortest-queue rule actively equalises the three lanes, which a random-assignment M/M/3
  system does not do.

So a correct run should land **at or below** `Wq = 4.28 min` and `Lq = 2.14`, with `rho = 0.78`
per cashier and roughly a third of the customers per lane. A run *above* the M/M/3 figures is a
finding, not a rounding error: check the routing split before believing it.

`rho = 0.778 < 1`, so the system is stable and queue contents fluctuate - which is what gives
the routing rule something to balance. At this load a `Queue` capacity of 100 is never reached
in practice (the stationary tail decays by `rho` per customer), so the finite capacity is a
safety bound, not a modelled constraint; if it were reached, the agent would stay in
`routeLane` instead of entering the lane (assumption A3).

240 arrivals over 480 minutes is far below the 50 000-entity limit of the personal edition, so
no truncation is possible.

## 5. Mapping onto the AnyLogic block library

Skeleton: `generated/productionline/ProductionLine.alp`, a real AnyLogic project. The build
retitles its identity, clones the donor blocks it needs and writes two hand-authored
`SelectOutput` blocks; `VALIDATION.md` separates what is verified from what is inferred.

`Seize` -> `Delay` -> `Release` around a `ResourcePool` is how this library expresses a service
- there is no `Service` block class - so each lane is five blocks plus the source and the two
routers, 21 blocks and 17 connectors in total:

| Class | Count | Names |
| --- | --- | --- |
| `Source` | 1 | `customerArrivals` |
| `SelectOutput` | 2 | `routeLane`, `routeLane23` |
| `Queue` | 3 | `queue1..3` |
| `Seize` | 3 | `cashierSeize1..3` |
| `Delay` | 3 | `serviceDelay1..3` |
| `Release` | 3 | `cashierRelease1..3` |
| `Sink` | 3 | `customerLeft1..3` |
| `ResourcePool` | 3 | `cashier1..3`, capacity 1 |

**`SelectOutput` is the reason this model has no generator run.** No `.alp` in `templates/`
contains one, so the two blocks are hand-authored - not invented from nothing, but assembled to
the shape the installed library declares (`ProcessModelingLibrary.jar -> library.xml`, AnyLogic
8.9.10): class `<Id>` `1273570417359`, generic parameter `1412336242931`, ports `in` / `outT` /
`outF`, and an eight-entry `<Parameters>` list that matches the class's eight
`<Variable Class="Parameter">` variables in declaration order. The class declares a ninth
variable, `conditionValue`, but it is a private `PlainVariable` - listing it made the block
ignore the rest of the list and sent every customer to `queue1` (`VALIDATION.md`, defect 3). The
`every block lists its class's parameter count` gate holds all 21 blocks against the real
counts (Source 44, Queue 17, Delay 12, Sink 2, Seize 50, Release 15, ResourcePool 66), so the
class of error cannot come back quietly.

The one thing bytes cannot settle - whether a GUI-authored block carries an element this file
does not - is what gate G1 exists for.

## 6. Assumptions

- A1. The five `outputs` (lines 77-81) are read from the built-in statistics of the flow blocks
  (`Sink` count, `Queue`/`Delay` statistics, `ResourcePool.utilization()`). The build adds no
  custom measurement code, so they are read in AnyLogic (section 8), not asserted here.
  `forceStatisticsCollection` is on for the queues and the delays to make those counters exist.
- A2. The three cashiers are identical and always available: no breaks, no shifts, no
  breakdowns, no setups. `resources[0..2]` give a capacity and nothing else.
- A3. `Queue` capacity 100 is a safety bound, not a modelled constraint (section 4). It is
  entered with `maximumCapacity = true`, so if it were ever full the agent would wait in
  `routeLane` rather than be dropped - no customer is lost, but the routing signal
  (`queueN.size()`) stops being the whole picture.
- A4. One customer per arrival and one checkout per customer: no batching, no basket size, no
  shared trolley. The note gives no such data, so the donor defaults apply.
- A5. Arrivals form a Poisson process with rate 0.5/min: the note gives a mean interarrival time
  only, so the interarrival time is exponential with that mean rather than deterministic.
- A6. Service discipline is FIFO in every lane, and a customer does not leave a queue once it has
  chosen a lane (no jockeying, no reneging) - nothing in the note describes either, and the
  `Queue` block models neither.
- A7. Only five seeds are recorded (line 85 and the sweep on line 86), while `.clinerules`
  section 6 requires `>= 10` replications for any reported mean. Five runs are a demonstration,
  not a result: **gate G2 needs five more seeds added before it can pass.** Listed in
  `ANYLOGIC_KNOWLEDGE.md` section 10, row 2.

## 7. Deviations from the house rules, and why

- D1. `.clinerules` 4.1 asks for the model time unit to be **hours**; this specification uses
  **minutes**. Reason: the build never rewrites `ModelTimeUnit`, so the model inherits the
  skeleton's unit, and `ProductionLine.alp` is a Minute model. Declaring hours would make the
  build write `<FinalTime>` = 8 into a minute-based model, i.e. an 8-minute horizon, while every
  delay stays unit-tagged and correct - a silent, 60x wrong run. Same deviation, same reason, as
  `production_line.md` D1.
- D2. The output folder is `generated/Supermarket/` (CamelCase), while `.clinerules` section 3
  asks for `generated/<model_name>/` with a lower-case `model_name`. Reason: the folder is
  written by `tools/build_supermarket.py`, not by `app/builder.py`, so `Plan.model_dir` - the
  code that lower-cases the name - never runs for this model. Renaming it means changing the
  tool and rebuilding; left as is, and the mismatch is recorded here instead of being papered
  over.
- D3. **`python -m app generate` cannot build this specification.** `app/planner.py` lists
  `SelectOutput` in `UNSUPPORTABLE` and the run ends `BLOCKED` with exit code 2 - only `PLAN.md`
  would be written. The model exists because `tools/build_supermarket.py` assembles it from
  `generated/productionline/ProductionLine.alp` instead. This is not a defect to fix casually:
  supporting the model in the pipeline needs a `SelectOutput` donor in `templates/`, which does
  not exist. Recorded in the JSON itself as `generator_note` (line 91).
  The same gap appears on the checking side, measured on 2026-12-03:
  `python -m app validate --alp generated\Supermarket\Supermarket.alp` **exits 1** with
  `[FAIL] block classes known: Main/routeLane -> SelectOutput` (the other seven checks pass),
  because `SelectOutput` is not a class in `catalog/`. That verdict is correct and expected, not
  a regression: `app validate` must not be used as this model's gate. The gate tool is
  `python tools/build_supermarket.py --check`, which reports `19/19 gates passed`, and the
  table in `VALIDATION.md` adds G1 and G2 to it as PENDING.
- D4. `specifications/supermarket.json` has no reader in the pipeline. It is kept as written by
  its author and this document is the reading that governs; the same values are hardcoded in
  `tools/build_supermarket.py::supermarket_spec()`. There is no `spec_graph` twin, unlike
  `production_line` - the PowerShell parser that writes one (`scripts/Get-SpecGraph.ps1`) was
  built for the TelaioTech document, not this one.
- D5. The inherited presentation references `layout.png` and `3d/*.dae`, which are **not on disk
  in this repository** (the skeleton's donor assets were never committed). The first load
  therefore shows placeholder figures, possibly with "image not found" lines in the log. Cosmetic
  only: build and run are unaffected, and it says nothing about the `SelectOutput` bytes.
  Removing the inherited 3D scenery and the four unused agent classes is a GUI job, which is why
  it was not done by bytes.

## 8. Manual steps after the build

The build itself is reproducible and deterministic (`python tools/build_supermarket.py`, same
skeleton and same operations give the same bytes; `--check` re-runs the static gates without
writing, `--probe` rebuilds the probe). **Re-check it with `python tools/build_supermarket.py
--check`**, which reports `19/19 gates passed` - not with `python -m app validate`, which exits 1
on this model by design (D3). It cannot open AnyLogic, so two gates stay open:

| Gate | Passes when | Blocks |
| --- | --- | --- |
| **G1** - routing blocks behave in AnyLogic | `probe/SelectOutputProbe.alp` sends about 25 % of the agents to `leftBranch` and raises no exception | everything: without it `condition` and `choiceIsVolatile` are unproven bytes |
| **G2** - behaviour vs the analytical benchmark | a run reaches 480 min and reports about a third of the customers per lane, `rho` about 0.78, `Wq` at or below 4.28 min | the five `outputs` in section 4 |

1. **Run gate G1 first.** `python tools/build_supermarket.py --probe`, then open
   `generated\Supermarket\probe\SelectOutputProbe.alp` in AnyLogic 8.9 and press *Run*. The probe
   is Source -> `SelectOutput` (`uniform() < 0.25`) -> (`Delay` at capacity 1 -> `leftBranch`) |
   `rightBranch` over 300 minutes, so it forces the second condition evaluation that aborted the
   real model. Three outcomes, three verdicts:

   - about 25 % in `leftBranch`, no error: both `condition` and `choiceIsVolatile` are applied -
     G1 passes;
   - a ~50/50 split: `condition` is ignored and the library's probabilistic default `0.5` is in
     charge, i.e. defect 3 is back;
   - `The choice for agent N changed before the agent transmission`: `choiceIsVolatile` is not
     applied, i.e. defect 4 is back.

   Opening `Supermarket.alp` itself settles the same question - it uses the same bytes - but the
   probe fails faster and cheaper. Record the outcome in `generated/Supermarket/VALIDATION.md`,
   which is where both gates live.
2. Open `generated/Supermarket/Supermarket.alp` (*File > Open*), press *Build*, then run the
   `Simulation` experiment: seed `12345`, *Stop at specified time* = 480 minutes. The run must
   reach 480 minutes with about 240 arrivals.
3. Read, per lane: `customerLeft1..3` counts, `queue1..3` average length and average waiting time,
   `cashier1..3` utilisation, and time in system. Compare against section 4 - remember the
   benchmark is an upper bound, so a *lower* mean wait is the expected direction, not a failure.
4. Repeat for seeds `12346` to `12349`, then **add five more seeds** (e.g. `12350` to `12354`)
   before quoting a mean: `.clinerules` section 6 requires `>= 10` replications, and A7 records
   that the note supplies five. Until then G2 cannot pass whatever the numbers say.
5. Optional cleanup, all GUI work: delete the inherited 3D scenery and the four unused agent
   classes, add a time plot or a warm-up period, or add a Parameter Variation experiment to
   replace the manual sweep.
6. If a launch aborts with a JVM *out of native memory* error, that is the host, not the model:
   `generated/Supermarket/hs_err_pid15772.log` is the one such dump that is kept in this
   repository on purpose, as evidence for that claim. Free RAM or run with a smaller heap.




