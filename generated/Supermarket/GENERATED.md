# GENERATED - Supermarket

Manifest of one generation run. Every entry is a fact read out of the built file or a pointer to
the document the value comes from; `VALIDATION.md` holds the evidence, the gates and the defects
found so far. This file is written by hand next to the build - `python tools/build_supermarket.py`
rewrites only `Supermarket.alp` and the probe, so it never overwrites this manifest.

| Item | Value |
|---|---|
| model | `Supermarket`, java package `supermarket` |
| specification | `specifications/supermarket.json` |
| builder | `tools/build_supermarket.py` |
| skeleton / template | `generated/productionline/ProductionLine.alp` (real AnyLogic project, cloned, never modified) |
| block classes used | `Source`, `SelectOutput`, `Queue`, `Seize`, `Delay`, `Release`, `Sink`, `ResourcePool` |
| version written in the file | `AnyLogicVersion 8.8.3.202304281216`, `AlpVersion 8.7.7` |
| version installed here | AnyLogic 8.9.10 Personal Learning Edition (Process Modeling Library 8.9.10) |
| model time unit | minutes |
| experiment | `Simulation`, seed `12345`, *Stop at specified time* = 480 min |
| build command | `python tools/build_supermarket.py` (`--probe` for the 5-block probe) |
| build date | 2026-12-02 |
| determinism | same skeleton and same operations give the same bytes |

## Structure

| Item | Value |
|---|---|
| blocks | 21 |
| connectors | 17 |
| resource pools | 3, capacity 1 each |
| agent classes | 1, the default `Customer` entity |
| flow | `customerArrivals` -> `routeLane` -> (`queue1` | `routeLane23` -> (`queue2` | `queue3`)), each lane `Queue -> Seize -> Delay -> Release -> Sink` |

## Parameters

| Block(s) | Parameter | Value |
|---|---|---|
| `customerArrivals` | `arrivalType`, `interarrivalTime` | `self.INTERARRIVAL_TIME`, `exponential(1.0/2.0)` MINUTE |
| `routeLane` | `condition` | `queue1.size() < Math.min(queue2.size(), queue3.size()) \|\| queue1.size() == Math.min(queue2.size(), queue3.size()) && (queue2.size() == queue3.size() ? uniform() < 1.0/3.0 : uniform() < 0.5)` |
| `routeLane23` | `condition` | `queue2.size() < queue3.size() \|\| queue2.size() == queue3.size() && uniform() < 0.5` |
| `routeLane`, `routeLane23` | `conditionIsProbabilistic`, `choiceIsVolatile` | `false`, `true` |
| `queue1..3` | `capacity`, `maximumCapacity`, `forceStatisticsCollection` | `100`, `true`, `true` |
| `cashierSeize1..3` | `resourceSets`, `capacity`, `maximumCapacity` | `{ { cashier1 } }` (resp. 2, 3), `1`, `true` |
| `serviceDelay1..3` | `delayTime`, `maximumCapacity`, `forceStatisticsCollection` | `triangular(2,4,8)` MINUTE, `true`, `true` |
| `cashier1..3` | `capacity` | `1` |

Both `SelectOutput` blocks declare exactly the eight `Parameter` entries of the library class;
`conditionValue` is a private `PlainVariable` and must not be listed (see `VALIDATION.md`,
defect 3). `choiceIsVolatile` is `true` on both, because a condition that reads live queue sizes
would otherwise be re-read at transmission time and abort the run (defect 4).

## Deviations from the specification

1. `SelectOutput` is listed in `UNSUPPORTABLE` in `app/planner.py`, so this model is built by
   `tools/build_supermarket.py` rather than by `python -m app generate`.
2. Not implemented: warm-up period, charts/output panels, shift schedules and breaks, per-customer
   attributes, a `Parameter Variation` experiment for the five-seed sweep.
3. The inherited presentation is left in place: four empty agent classes (`Forklift`, `Palete`,
   `Truck`, `CNC`), the 3D scenery, and `layout.png` / `3d/*.dae` references that are not on disk.
   It is cosmetic and does not touch the flow or the statistics.

## Artifacts

| File | bytes / lines | sha256 |
|---|---|---|
| `Supermarket.alp` | 198695 / 5687 | `F6CA16FF3CB64EAD0848AC9C886F24FAE32C221CE5FF483F68D5A5903CF38D38` |
| `probe/SelectOutputProbe.alp` | 99905 / 2769 | `013F4E1777CEA728FC2B4557FCDB2B24E57E9E94DC6F07AF6270536331DBD1CF` |

Gates: 19/19 on the model, 17/17 on the probe (`python tools/build_supermarket.py --check`).
Building twice gives the same bytes - re-verified after the last edit to the builder.

Compile status: **compiled and run by AnyLogic 8.9.** The build succeeds; the last run aborted on
the volatile-choice check (defect 4 in `VALIDATION.md`). This build carries
`choiceIsVolatile = true` and has not been run yet - gate G1 is what settles it.
