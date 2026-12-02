# VALIDATION - ExampleDesk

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
| model name | `ExampleDesk` |
| java package | `exampledesk` |
| classes | 5 |
| blocks | 7 |
| connectors | 5 |
| operations applied | 17 |
| sha256 | `975CA6EDAA9E7694A14B49F7AB395248AAA5F9D0DD76EFEE059CA7879F2B764A` |

## Applied operations

| # | Kind | Target | Detail |
|---|---|---|---|
| 1 | block | `arrivals` | clone Source from JOB SHOP\JOB SHOP.alp::sourcePalette |
| 2 | parameter | `arrivals` | interarrivalTime = exponential(1.0/10.0) |
| 3 | block | `queueDesk` | clone Queue from smallfactory\smallfactory.alp::queuebodies |
| 4 | block | `service_seize` | clone Seize (entry of the Service service) |
| 5 | block | `service_delay` | clone Delay (work content) |
| 6 | block | `service_release` | clone Release (exit of the Service service) |
| 7 | connector | `service_seize -> service_delay` | in -> in |
| 8 | connector | `service_delay -> service_release` | out -> in |
| 9 | parameter | `service_seize` | resourceSets = { { Agents } } |
| 10 | parameter | `service_delay` | delayTime = 0.1 |
| 11 | block | `done` | clone Sink from JOB SHOP\JOB SHOP.alp::sinkPalette |
| 12 | block | `Agents` | clone ResourcePool (capacity 1) |
| 13 | parameter | `Agents` | capacity = 1 |
| 14 | connector | `arrivals -> queueDesk` | arrivals.out -> queueDesk.in |
| 15 | connector | `queueDesk -> service` | queueDesk.out -> service_seize.in |
| 16 | connector | `service -> done` | service_release.out -> done.in |
| 17 | experiment | `Simulation` | seed 12345, stop at 24 hours |

## Not validated

* Java compilation of action code (this run writes no action code).
* Behaviour: lead time, WIP and throughput against the analytical benchmark.
* Presentation: block layout and animation.
* That AnyLogic accepts a parameter value restored into a block whose donor had it configured (the markup is the donor's own, but only AnyLogic proves it).

## Notes from this run

* model time unit stays 'Minute': 'hours' is not one of the units the templates declare (Minute, Second) - set it in AnyLogic project properties
* the donor carries 5 agent classes and this run uses only Main; decide in AnyLogic whether the others should be kept or removed

## Manual steps

* Open the project in AnyLogic 8.8.3.202304281216 and press Build - this tooling cannot compile a model.
* Attach the shift `Schedule` to the resource pools: the library contains no Schedule block, so no shift pattern is written.
* Draw or adjust the presentation; the generated coordinates come from `config/layout.xml` and are only approximate.
* Check the resource set expressions of the Seize blocks: they are written as `{ { Pool } }` code and must name a pool that exists in the model.
* Set the model time unit to hours in the project properties if the donor used another one.
* Select the stop condition in the experiment so the run ends at 24 hours.
* Decide whether the agent classes inherited from the donor that this specification does not use should be kept.
