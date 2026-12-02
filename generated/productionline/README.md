# ProductionLine

Generated 2026-12-02 from `production_line.spec_graph.json` - **not opened in AnyLogic yet**.

## What it is

A Process Modelling Library model with 7 blocks, 5 connectors and 1 resource pools,
built by cloning existing blocks from `JOB SHOP\JOB SHOP.alp`.

## How to open and run

1. Open AnyLogic and choose *File > Open* on `ProductionLine.alp`.
2. Press *Build* to compile the model.
3. Run the `Simulation` experiment.

## Blocks: specification name -> generated blocks

| Spec block | Type | Resolution | Generated blocks |
|---|---|---|---|
| `productArrival` | Source | direct | `productArrival` |
| `waitingLine` | Queue | direct | `waitingLine` |
| `production` | Service | composite | `production_seize`, `production_delay`, `production_release` |
| `shipped` | Sink | direct | `shipped` |

## Resource pools

| Pool | Capacity in the model | Shift in the specification |
|---|---|---|
| `Machine` | 2 | none |

## Experiment

* seed: `12345`
* model time unit in the specification: `minutes`
* final time written: `480` (the stop condition itself must be selected in AnyLogic)

## Deviations from the specification

* `Service`: no Service block in the library; built from Seize -> Delay -> Release -> ResourcePool

## Manual steps

* Open the project in AnyLogic 8.8.3.202304281216 and press Build - this tooling cannot compile a model.
* Attach the shift `Schedule` to the resource pools: the library contains no Schedule block, so no shift pattern is written.
* Draw or adjust the presentation; the generated coordinates come from `config/layout.xml` and are only approximate.
* Check the resource set expressions of the Seize blocks: they are written as `{ { Pool } }` code and must name a pool that exists in the model.
* Set the model time unit to minutes in the project properties if the donor used another one.
* Select the stop condition in the experiment so the run ends at 480 minutes.
* Decide whether the agent classes inherited from the donor that this specification does not use should be kept.
