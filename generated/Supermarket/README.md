# Supermarket

Hand-assembled 2026-12-02 by `tools/build_supermarket.py` from
`generated/productionline/ProductionLine.alp`. It **opens, builds and runs in AnyLogic 8.9
Personal Learning Edition**. Two runs have been made. The first sent every customer to `queue1`,
because a variable that is not a parameter (`conditionValue`) was listed in the `SelectOutput`
parameter list and made the block ignore the route condition. The second run compiled and then
aborted at the fourth customer with `The choice for agent 4 changed before the agent
transmission`: that block was left non-volatile, so it re-read the queue-size condition when it
handed the agent over and found a different answer. Both defects are fixed and gated (defects 3
and 4 in `VALIDATION.md`); the corrected build has not been run yet, which is what gate G1 does.

Expected result of that run: roughly a third of the customers per lane and each cashier busy
about 78 % of the time (`lambda = 0.5/min`, `E[S] = 4.67 min`, three servers).

## What it is

A Process Modelling Library model of a small supermarket with three parallel checkouts and a
shortest-queue entry decision:

```
customerArrivals (Source)
      |
   routeLane (SelectOutput) --true-->  queue1 -> cashierSeize1 -> serviceDelay1 -> cashierRelease1 -> customerLeft1
      |
      +----false----> routeLane23 (SelectOutput) --true-->  queue2 -> ... -> customerLeft2
                                                +--false--> queue3 -> ... -> customerLeft3
```

21 blocks, 17 connectors, 3 resource pools (`cashier1..3`, capacity 1).

The routing decision is a `SelectOutput`, and that is exactly why this model is not produced
by the generator: `app/planner.py` lists `SelectOutput` in `UNSUPPORTABLE`, so
`python -m app generate` stops with exit code 2 on such a specification. Everything else in
the file is still donor bytes cloned out of a real `.alp`; `VALIDATION.md` separates what is
verified from what is inferred.

## How to open and run

1. **Confirm the `SelectOutput` markup first** (gate G1 in `VALIDATION.md`). Regenerate the
   probe with `python tools/build_supermarket.py --probe`, open
   `generated\Supermarket\probe\SelectOutputProbe.alp` in AnyLogic and press *Run*. It is
   Source -> SelectOutput -> (`Delay` -> Sink) | Sink over 300 minutes, condition
   `uniform() < 0.25`, and the `Delay` stays at capacity 1, so the block is regularly forced into
   the second condition evaluation that aborted the supermarket run. Three outcomes, three
   verdicts:
   * about 25 % of the agents in `leftBranch`, the rest in `rightBranch`, no error - `condition`
     and `choiceIsVolatile` are both applied;
   * a ~50/50 split - `condition` is ignored and the library's probabilistic default `0.5` is in
     charge, i.e. defect 3 is back;
   * `The choice for agent N changed before the agent transmission` - `choiceIsVolatile` is not
     applied, i.e. defect 4 is back.
   This step is a shortcut, not a requirement: `Supermarket.alp` itself exercises the same
   `SelectOutput` bytes, so opening it directly also settles G1 - the probe just fails faster
   and cheaper. One caveat if you open the real model: the inherited presentation points at
   `layout.png` and `3d/*.dae`, which are not on disk, so expect placeholder figures or
   "image not found" lines in the log. Judge G1 by the flow blocks, not by the picture.
2. Open `Supermarket.alp` (*File > Open*).
3. Press *Build*.
4. Run the `Simulation` experiment: seed `12345`, *Stop at specified time* = `480` minutes.

## Routing rule

| Block | `condition` |
|---|---|
| `routeLane` | `queue1.size() < Math.min(queue2.size(), queue3.size()) \|\| queue1.size() == Math.min(queue2.size(), queue3.size()) && (queue2.size() == queue3.size() ? uniform() < 1.0/3.0 : uniform() < 0.5)` |
| `routeLane23` | `queue2.size() < queue3.size() \|\| queue2.size() == queue3.size() && uniform() < 0.5` |

`true` leaves through `outT`, `false` through `outF`. A lane is taken only while it is strictly
the shortest, and a tie is broken at random, so three identical cashiers share the load instead
of a fixed preference filling lane 1 first. `uniform()` is the seeded generator behind
`exponential()` and `triangular()`, so a run stays reproducible for a fixed seed.

Both blocks are volatile (`choiceIsVolatile = true`): the decision is taken once, from the queue
lengths at that moment, and the agent is then not re-checked against a second reading.

## Parameters written

| Block(s) | Parameter | Value |
|---|---|---|
| `customerArrivals` | `arrivalType`, `interarrivalTime` | `self.INTERARRIVAL_TIME`, `exponential(1.0/2.0)` MINUTE |
| `queue1..3` | `capacity`, `maximumCapacity`, `forceStatisticsCollection` | `100`, `true`, `true` |
| `cashierSeize1..3` | `resourceSets` | `{ { cashier1 } }` (resp. `cashier2`, `cashier3`) |
| `cashierSeize1..3` | `capacity`, `maximumCapacity` | `1`, `true` - bounds the Seize wait line |
| `serviceDelay1..3` | `delayTime`, `maximumCapacity`, `forceStatisticsCollection` | `triangular(2,4,8)` MINUTE, `true`, `true` |
| `cashierRelease1..3`, `customerLeft1..3` | - | library defaults (no parameter set) |
| `cashier1..3` | `capacity` | `1` |
| `routeLane`, `routeLane23` | `conditionIsProbabilistic`, `choiceIsVolatile` | `false`, `true` |

Both `SelectOutput` blocks declare the eight `Parameter` entries the library class defines -
`conditionIsProbabilistic`, `condition`, `probability`, `onAtEnter`, `choiceIsVolatile`,
`onEnter`, `onExitTrue`, `onExitFalse` - and nothing else; the ones not listed above stay
unset, so the library defaults apply. The class declares a ninth variable, `conditionValue`,
but it is a private `PlainVariable`, not a parameter, and no block lists one (`Queue` has
fifteen of them against seventeen listed parameters, `Sink` three against two). Listing it made
the block ignore the rest of the list - that was the defect that sent every customer to
`queue1`. The `every block lists its class's parameter count` gate re-checks all 21 blocks.

`choiceIsVolatile = true` is the other half: a non-volatile `SelectOutput` reads the condition
once when the agent arrives and again when it hands the agent over, and aborts the run if the two
answers differ (`VALIDATION.md`, defect 4). A condition that reads live queue sizes and draws a
random number always differs, so both routing blocks set it.

`exponential(1.0/2.0)` is a mean interarrival time of 2 minutes (lambda = 0.5 customers/min).
Service is `triangular(2,4,8)` minutes (mean 4.67). Three cashiers therefore face an offered
load of 0.5 / (3 / 4.67) = 78 % - busy but stable, which is what the queue comparison should
show.

## What the run should produce

About 240 customers arrive in 480 minutes, far below the 50 000 entity limit, so no
truncation is possible. Read the numbers from the block statistics AnyLogic collects
(`forceStatisticsCollection` is on for the queues and the delays):

| Read | Where |
|---|---|
| arrivals, departures | `customerArrivals`, `customerLeft1..3` |
| average queue length and waiting time | `queue1..3` (`.statsSize`, `.statsWaitingTime`) |
| resource utilisation | `cashier1..3` (`.utilization()`) |
| time in the system | `customerLeft1..3` time measure, or `serviceDelay1..3` stats |

With routing this close to the sequence `1,2,3,1,2,3, ...` the three lanes should end up with
similar queue lengths; a systematically longer `queue1` means the tie-break rule is being
exercised in one direction only.

## Replication and seeds

There is no Parameter Variation experiment, so repeat the run manually: change the
experiment's *Seed value* to `12346`, `12347`, `12348`, `12349` and record the same statistics
five times. Report the mean and the range of the 5-run sample - one run is not a result.

## Limits of this deliverable

* No warm-up period: the run is 480 minutes from an empty system, so the queue statistics of
  the first minutes are biased low. If the benchmark is defined for the steady state of
  481-960 minutes, compare against a second run that stops at 960 and read the last 480
  minutes from the time plot.
* No chart panels: the model carries no time plots, histograms or output text, only native
  block statistics.
* No customer agent with attributes: customers are plain entities, so no per-customer data
  (arrival time, shopping duration) is stored.
* The inherited 3D/image assets (`layout.png`, `3d/*.dae`) are referenced but absent from the
  repository, so the animation shows placeholders. Cosmetic only.
* The diagram still contains the donor's presentation (see `VALIDATION.md`); it does not
  affect the results.

## Regenerating

```
python tools/build_supermarket.py --probe   # SelectOutput probe -> generated\Supermarket\probe\
python tools/build_supermarket.py           # generated\Supermarket\Supermarket.alp
python tools/build_supermarket.py --check   # static gates only, no write
```

The build is deterministic: same skeleton, same operations, same bytes
(sha256 in `VALIDATION.md`). Inspect a build with
`python tools/alp_inspect.py generated\Supermarket\Supermarket.alp`.
