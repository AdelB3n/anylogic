# Reference project findings

All numbers here are `Verified from templates` - they come from `catalog/STRUCTURE.md`, which
`scripts/Build-Catalog.ps1` regenerates from the actual `.alp` files in `templates/`. Nothing in this file
is an estimate.

## 1. The six templates

| Template | AnyLogic version | ALP version | Time unit | Classes | Blocks | Connectors | Family |
|---|---|---|---|---|---|---|---|
| `agent_based\agent based\agent based.alp` | 8.9.10.202609231424 | 8.9.10 | Second | 1 | 0 | 0 | - |
| `Airoport\Airoport.alp` | 8.8.3.202304281216 | 8.7.7 | Minute | 2 | 8 | 8 | pedestrian-library |
| `JOB SHOP\JOB SHOP.alp` | 8.8.3.202304281216 | 8.7.7 | Minute | 5 | 16 | 11 | process-library |
| `market\market.alp` | 8.8.3.202304281216 | 8.7.7 | Second | 2 | 1 | 0 | model-local |
| `smallfactory\smallfactory.alp` | 8.8.3.202304281216 | 8.7.7 | Second | 1 | 4 | 3 | process-library |
| `WOM\WOM.alp` | 8.8.3.202304281216 | 8.7.7 | Minute | 2 | 1 | 0 | model-local |

Totals: 6 templates, 19 block classes, 10 declarations, 0 unresolved connector references.

Two facts worth knowing before touching paths:

- the folder is spelled **`Airoport`** on disk; there is no `templates/Airport`.
- the agent class in `WOM` is spelled **`Cosumer`**. It is an identifier in that project; do not rename it.

## 2. Block classes and where they come from

| Class | Family | Instances | Template |
|---|---|---|---|
| `Source` | process | 3 | JOB SHOP, smallfactory |
| `Sink` | process | 3 | JOB SHOP, smallfactory |
| `Delay` | process | 3 | JOB SHOP |
| `Queue` | process | 1 | smallfactory |
| `Seize` | process | 1 | JOB SHOP |
| `Release` | process | 1 | JOB SHOP |
| `ResourcePool` | process | 3 | JOB SHOP |
| `Conveyor` | process | 1 | smallfactory |
| `MoveTo` | process | 2 | JOB SHOP |
| `RackStore` | process | 1 | JOB SHOP |
| `RackPick` | process | 1 | JOB SHOP |
| `PedSource` | pedestrian | 1 | Airoport |
| `PedService` | pedestrian | 2 | Airoport |
| `PedWait` | pedestrian | 1 | Airoport |
| `PedGoTo` | pedestrian | 2 | Airoport |
| `PedSelectOutput` | pedestrian | 1 | Airoport |
| `PedSink` | pedestrian | 1 | Airoport |
| `Consumer` | model-local | 1 | market |
| `Cosumer` | model-local | 1 | WOM |

`ResourcePool` appears 3 times in `JOB SHOP` - one pool per station, which is the shape to copy for a
multi-station model.

## 3. What each template demonstrates

### `smallfactory` - the minimal process flow

4 blocks, 3 connectors, one class, time unit Second. `Source -> Queue -> Conveyor -> Sink`. It is the
smallest complete process model in the library and the right donor for anything close to a single path. It
also supplies the **only** `Queue` donor in the library.

### `JOB SHOP` - resources, stations, transport, storage

5 classes, 16 blocks, 11 connectors, 3 `ResourcePool`s, `Seize`/`Release`, `Delay`, `MoveTo`,
`RackStore`/`RackPick`. The donor for anything with more than one station. It is also the template that
proved the connector-direction subtlety: `JOB SHOP` writes `Source.out -> MoveTo.in` while `smallfactory`
writes the connector with the receiver on the `Source` side. Both are legal because a connector means
"these two ports meet".

`Manual-derived` (manual p.134-188): the AnyLogic 8 manual builds the same job shop in four phases - simple
model, resources, 3D animation, truck delivery - so the manual is a usable explanation of this template.

### `Airoport` - pedestrian library

2 classes, 8 blocks, 8 connectors, time unit **Minute**. `PedSource`, `PedService` (x2), `PedWait`,
`PedGoTo` (x2), `PedSelectOutput`, `PedSink`. The only pedestrian donor and the only source of
`PedSelectOutput` (`in`, `out1`, `out2`).

`Manual-derived` (manual p.190-246): the manual's airport model is built in six phases - pedestrian flow,
3D animation, security checkpoints, check-in facilities, boarding logic, flights from Excel. The last phase
is the only external-data example in the manual.

### `market` and `WOM` - agent populations with statecharts

Both have 2 classes, 1 block and **0 connectors**: the behaviour is in statecharts, not in a process flow.
`market` runs in Seconds, `WOM` in Minutes. `market` carries the parameter `AdEffectiveness` with default
`0.01`, the example used in `catalog/STRUCTURE.md` section 3.

`Manual-derived` (manual p.24-100): the manual's eight-phase market model (population, consumer behaviour,
chart, word of mouth, discards, delivery time, impatience, parameter comparison) is the same project.

### `agent_based` - a skeleton

1 class, 0 blocks, 0 connectors, time unit Second. Useful only as an example of a bare workspace
(`AnyLogicWorkspace -> Model -> ActiveObjectClasses -> ActiveObjectClass` + `Experiments`), not as a model.

## 4. What is missing

`Verified from templates` (`catalog/STRUCTURE.md` section 13): `Service`, `SelectOutput`,
`SelectOutput5`, `Split`, `Combine`, `Batch`, `Match`, `Assembler`, `Schedule`, `Failure`, `Hold`, `Wait`,
`TimeMeasureStart`, `TimeMeasureEnd`, `StatisticsContinuous`, `StatisticsDiscrete`, `ResourceUnit`,
`ResourceAttractor`, `Event`.

The five consequences that matter:

1. A branch in a generated model requires `SelectOutput`, which has **no donor**. Two instances exist in
   `generated/Supermarket/`, hand-authored under the `CLINE_RULES.md` section 5 exception; gate G1 passed on
   2026-12-03, so those two are `Verified in AnyLogic` while the class itself still has no donor.
2. `TelaioTech_ASIS` cannot be generated: it needs `Schedule`, `Failure` and `TimeMeasure*`
   (`generated/telaiotech_asis/PLAN.md`).
3. No template configures an action hook (`onEnter`, `onExit`, ...), so there is no observed markup for
   them.
4. There is no system-dynamics, road-traffic, rail or material-handling-library template.
5. Adding any of these classes is a **one-step operation**: drop a real `.alp` that contains it into
   `templates\`, re-run `scripts\Get-AlpInventory.ps1` and then `scripts\Build-Catalog.ps1`, and the class
   appears in the matrix as cloneable. That is the cheapest capability upgrade available.

## Related

- `catalog/STRUCTURE.md` - the full schema
- `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` - patterns built from these templates
- `BOOK_STUDY_REPORT.md` - how the book and the manual line up with these projects
