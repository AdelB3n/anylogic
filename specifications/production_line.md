# ProductionLine - model specification

Status: specified, not yet compiled in AnyLogic.

Source of truth for this model. The friendly design note in
`specifications/production_line.json` is kept as written by its author; this document
is the reading of it that the generator consumes, so nothing about units, block choice
or benchmark is decided inside code.

Machine-readable twin: `specifications/production_line.spec_graph.json` (the file the
pipeline reads). The two files must agree; section 3 lists the row-by-row mapping.

## 1. Settings

| Parameter | Value | Source |
| --- | --- | --- |
| Model time unit | `MINUTE` | `time_unit` = `minutes` (line 5); see D1 for why this is minutes and not hours |
| Horizon `<FinalTime>` | `480` | `simulation.duration_minutes` = 480 (line 33) |
| Seed | `12345` | not in the design note; default of `app/spec.py` (clinerules 4.6) |
| Replications | `10` | `simulation.replications` = 10 (line 34) |
| Project name | `ProductionLine` | `project_name` (line 3); passed as `--model-name ProductionLine` |

`<FinalTime>` is written into the `.alp` verbatim, in model time units, never converted
(`app/spec.py`: `Settings.final_time_text` returns `model_time_hours` unchanged;
`app/builder.py` writes it into `<modelTimeProperties>`). With a Minute model the number
must therefore be 480. A value of 8 here would silently give an 8-minute run.

## 2. Entities and resources

| Kind | Name | Value | Source |
| --- | --- | --- | --- |
| Entity (agent) | `Product` | arrival rate 30 per hour | `entities[0]` (lines 9-10) |
| Resource pool | `Machine` | capacity 2, no shift pattern | `resources[0]` (lines 15-16) |

Both names are legal AnyLogic identifiers, so the pool name `Machine` can be used
directly inside the `resourceSets` parameter of the Seize block.

## 3. Process flow

| # | Block type | Name | Parameters | Source |
| --- | --- | --- | --- | --- |
| 1 | `Source` | `productArrival` | `interarrivalTime = exponential(30.0/60.0)`, `MINUTE` | `entities[0].arrival_rate_per_hour` = 30 (line 10) |
| 2 | `Queue` | `waitingLine` | none (capacity is left at the donor default) | implied by `processes[0].type` = `service` with a finite resource (line 22) |
| 3 | `Service` | `production` | `delayTime = 3 MINUTE`, pool `Machine` | `processes[0].processing_time_minutes` = 3 (line 23) |
| 4 | `Sink` | `shipped` | none | end of the line (implied) |

Connections, in order:

    productArrival -> waitingLine -> production -> shipped

### Why `exponential(30.0/60.0)` and not `exponential(2.0)`

AnyLogic's `exponential(lambda)` takes the rate, not the mean: `exponential(1.0/10.0)` in
`specifications/example.json` means a mean of 10, not 0.1. The design note gives a rate per
hour (30), the model counts minutes, so the rate is `30/60 = 0.5` per minute and the mean
interarrival time is 2 min. Writing `exponential(2.0)` would give a mean of 0.5 min,
i.e. 120 arrivals per hour. The expression is kept as a division on purpose: divisor
and constant carry their provenance from line 10.

## 4. What the specification implies (derived, no new data)

Using only the numbers in sections 2 and 3, with minute as the time base
(lambda = 30/60 = 0.5 per min, mean service 3 min so mu = 1/3 per min, c = 2):

| Quantity | Formula | Value |
| --- | --- | --- |
| Offered load `a = lambda / mu` | 0.5 / (1/3) | 1.5 |
| Traffic intensity `rho = a / c` | 1.5 / 2 | 0.75 |
| Line capacity | `c / mean service` = 2 / 3 min | 40 products/h |
| Expected arrivals in 480 min | 0.5 * 480 | 240 |
| M/M/2 `P0` | `[1 + a + a^2/(2(1-rho))]^-1` | 1/7 = 0.1429 |
| M/M/2 `Lq` | `P0 * a^2 * rho / (2 (1-rho)^2)` | 1.93 |
| `Wq` | `Lq / lambda` | 3.86 min |
| `W` (cycle time) | `Wq + 1/mu` | 6.86 min |
| `L` | `lambda * W` | 3.43 |

These are the acceptance targets for the generated model: since 0.75 < 1 the line is
stable, the 480-minute run should ship roughly 240 products, the mean waiting time in
`waitingLine` should come out near 3.9 min and machine utilisation near 75%. Because the
design note gives single exponential-like means for arrivals and service, the M/M/2
figures are the natural benchmark; they are a comparison, not a requirement.

## 5. Mapping onto the AnyLogic block library

`templates/` contains no `Service` block class: the library expresses a service as
`Seize` -> `Delay` -> `Release` around a `ResourcePool`. `Service` is therefore planned as
a *composite*: the planner expands it into those three blocks and wires the pool into
`Seize.resourceSets`, which is why no separate manual step is needed for the
service part.

Donor template: `JOB SHOP.alp`. It is the only template that already carries the full
pattern (the `Service` composite with its `ResourcePool`, plus `Source` and `Sink`), and
its model time unit is `MINUTE`, i.e. the same base this specification is written in, so
no unit rewriting is required (see D1). `smallfactory.alp` lacks the service parts; the
other templates lack either the pool or the flow blocks.

The donor governs the model skeleton (identity, experiment, time base) and supplies
`productArrival`, `shipped` and the pool. Individual blocks are cloned from
`catalog.prototype`, the first template that declares the class, so provenance is per
block, not per model: in the generated file `waitingLine` comes from
`smallfactory.alp` and the service triple (`production_seize` / `production_delay` /
`production_release`) from the prototype instances - see the operation table in
`generated/productionline/VALIDATION.md`.

Block-by-block provenance is checked by `app/planner.py` against
`catalog/_capability_matrix.json`; if any name above is not in the catalog the run ends
`BLOCKED` with exit code 2 and only `PLAN.md` is written.

## 6. Assumptions

- A1. The four `outputs` (lines 26-31) are read from the built-in statistics of the flow
  blocks (`Sink` count, `Queue`/`Service` time measures, `ResourcePool` utilisation). The
  pipeline adds no custom measurement code, so these are verified by inspection in
  AnyLogic (section 8), not by the generator.
- A2. The two machines are identical and always available: no breakdowns, no shifts, no
  setups, no transport. `resources[0]` gives a capacity and nothing else.
- A3. `Queue` is unbounded. `waitingLine` plus the internal queue of `Seize` does not
  change the waiting-time statistics of the line, because `Queue` holds the entities while
  `Seize` is blocked; the discipline stays FIFO.
- A4. One product per arrival and one unit of work per product: no batching, no
  assemblies. The design note gives no batch size, so the donor defaults apply.
- A5. Arrivals form a Poisson process with rate 30/h: the note gives a rate only, so the
  interarrival time is exponential with that rate rather than deterministic.

## 7. Deviations from the house rules, and why

- D1. `clinerules` 4.1 asks for the model time unit to be **hours**; this specification
  uses **minutes**. Reason: the builder never rewrites `ModelTimeUnit` in the generated
  project, so the model inherits the donor's unit, and `JOB SHOP.alp` is a Minute model.
  Declaring hours would make the pipeline write `<FinalTime>` = 8 into a minute-based
  model, i.e. an 8-minute horizon, while every delay stays unit-tagged and correct - a
  silent, 60x wrong run. Declaring minutes keeps the horizon and the delays consistent
  with the donor. To follow 4.1 exactly, the step is manual: set the project time unit to
  hours in AnyLogic, then change the horizon to 8 and rebuild.
- D2. The output folder is `generated/productionline/` (lower case), because
  `Plan.model_dir` lower-cases `model_name`; the file inside is `ProductionLine.alp` as
  the rules require. Renaming the folder would need a code change, so it is left as is.
- D3. `specifications/production_line.json` (the friendly note) has no reader in the
  pipeline. It is deliberately not rewritten; the normalized graph lives next to it and
  this document maps one to the other.
- D4. The generated experiment carries the horizon (`<FinalTime>` = 480) but **not** the
  stop condition: `<StopOption>` keeps the donor's value, which is `Never`. The pipeline
  declines to write it on purpose (`scripts\New-ModelFromTemplate.ps1`: the library only
  contains `Never` and `Stop at specified date`, so the enum for "stop at specified time"
  would have to be invented). Consequence: E1 does not stop by itself until the stop
  condition is set in AnyLogic (section 8, step 2). The plan and `VALIDATION.md` say
  "final time", never "stop at", for this reason.

## 8. Manual steps after generation

1. Open `generated/productionline/ProductionLine.alp` in AnyLogic 8.x and compile once.
   Generation only guarantees structure; the validator gates and the generated documents
   state `compile: NOT COMPILED IN ANYLOGIC`.
2. Set the stop condition of the `Simulation` experiment to "stop at specified time".
   The horizon is already 480 (`<FinalTime>`), but `<StopOption>` is still the donor's
   `Never`, so without this step the run does not end at 480 min (see D4). Every number in
   section 4 is meaningless until this is done.
3. Confirm the Source parameters the specification does not mention (`arrivalType`,
   `entitiesPerArrival`, `firstArrival`) still hold the donor's values, since the builder
   writes only the parameters named in the spec graph.
4. Confirm the service part resolves to 3 minutes against a pool capacity of 2.
5. Run E1 (480 min, seed 12345) and compare with section 4: about 240 products shipped,
   mean waiting time near 3.9 min, utilisation near 75%.
6. Run the 10 replications of E2 and report means with their spread; one run is not
   evidence for any stochastic claim.
7. The donor carries four agent classes this specification does not use (`VALIDATION.md`,
   "Notes from this run"); decide whether to keep them, since they add compile surface.
