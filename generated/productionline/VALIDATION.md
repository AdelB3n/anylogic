# VALIDATION - ProductionLine

## Compile status

**NOT COMPILED IN ANYLOGIC.** The file was produced by byte-level editing on top of a real AnyLogic project and passed the structural gates below. Only AnyLogic can confirm that the model compiles and runs.

## Gates

| Gate | Result | Detail |
|---|---|---|
| well-formed | PASS | serialized workspace parses as XML |
| unique ids | PASS | 75 ids, all unique |
| unique block names | PASS | unique inside every class |
| references resolve | PASS | every connector names an existing block |
| ports legal | PASS | every port is in the harvested vocabulary |
| block classes known | PASS | every block class is in the catalog |
| experiment target | PASS | experiments point at an existing class |
| parameters preserved | PASS | every cloned block declares the donor parameter set |
| templates untouched | PASS | 6 templates match catalog/index.json |
| donor fidelity | PASS | only blocks, connectors and model identity lines changed |

## Structure produced

| Item | Value |
|---|---|
| model name | `ProductionLine` |
| java package | `productionline` |
| classes | 5 |
| blocks | 7 |
| connectors | 5 |
| operations applied | 17 |
| sha256 | `B131F5FA8D2834054B5E4D51F8F20940F31C3C4A37C8C1EB1E2442203402C50D` |

## Applied operations

| # | Kind | Target | Detail |
|---|---|---|---|
| 1 | block | `productArrival` | clone Source from JOB SHOP\JOB SHOP.alp::sourcePalette |
| 2 | parameter | `productArrival` | interarrivalTime = exponential(30.0/60.0) |
| 3 | block | `waitingLine` | clone Queue from smallfactory\smallfactory.alp::queuebodies |
| 4 | block | `production_seize` | clone Seize (entry of the Service service) |
| 5 | block | `production_delay` | clone Delay (work content) |
| 6 | block | `production_release` | clone Release (exit of the Service service) |
| 7 | connector | `production_seize -> production_delay` | in -> in |
| 8 | connector | `production_delay -> production_release` | out -> in |
| 9 | parameter | `production_seize` | resourceSets = { { Machine } } |
| 10 | parameter | `production_delay` | delayTime = 3 |
| 11 | block | `shipped` | clone Sink from JOB SHOP\JOB SHOP.alp::sinkPalette |
| 12 | block | `Machine` | clone ResourcePool (capacity 2) |
| 13 | parameter | `Machine` | capacity = 2 |
| 14 | connector | `productArrival -> waitingLine` | productArrival.out -> waitingLine.in |
| 15 | connector | `waitingLine -> production` | waitingLine.out -> production_seize.in |
| 16 | connector | `production -> shipped` | production_release.out -> shipped.in |
| 17 | experiment | `Simulation` | seed 12345, final time 480 minutes (stop condition left as the donor's - manual step) |

## Not validated

* Java compilation of action code (this run writes no action code).
* Behaviour: lead time, WIP and throughput against the analytical benchmark.
* Presentation: block layout and animation.
* That AnyLogic accepts a parameter value restored into a block whose donor had it configured (the markup is the donor's own, but only AnyLogic proves it).

## Notes from this run

* the donor carries 5 agent classes and this run uses only Main; decide in AnyLogic whether the others should be kept or removed

## Manual steps

* Open the project in AnyLogic 8.8.3.202304281216 and press Build - this tooling cannot compile a model.
* Attach the shift `Schedule` to the resource pools: the library contains no Schedule block, so no shift pattern is written.
* Draw or adjust the presentation; the generated coordinates come from `config/layout.xml` and are only approximate.
* Check the resource set expressions of the Seize blocks: they are written as `{ { Pool } }` code and must name a pool that exists in the model.
* Set the model time unit to minutes in the project properties if the donor used another one.
* Select the stop condition in the experiment so the run ends at 480 minutes.
* Decide whether the agent classes inherited from the donor that this specification does not use should be kept.
