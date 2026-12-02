# PLAN - ProductionLine

Generated 2026-12-02 16:49 by `python -m app plan`.

* spec graph: `C:\Users\ShkoupPc\Documents\management engineering BG\OM\AnyLogicAI\specifications\production_line.spec_graph.json` (sha256 920533D9F71373EA217425BBDE73A7F93E0DE9404BEAE43013F5CA6162A24FA3)
* catalog   : `catalog\index.json`, `catalog\_capability_matrix.json`
* status    : **READY - every requirement maps to a cloneable block**

## 1. Requirements against the library

| Spec block type | Count | Resolution | Detail |
|---|---|---|---|
| `Source` | 1 | direct | available in the library |
| `Queue` | 1 | direct | available in the library |
| `Service` | 1 | composite | no Service block in the library; built from Seize -> Delay -> Release -> ResourcePool |
| `Sink` | 1 | direct | available in the library |
| `ResourcePool` | 1 | direct | available in the library |

## 2. Template ranking

| Template | Score | Blocks | Connectors | Time unit | Notes |
|---|---|---|---|---|---|
| `JOB SHOP\JOB SHOP.alp` **<- chosen** | 17 | 16 | 11 | Minute | has connectors to clone; extra agent classes must be kept or removed by hand |
| `smallfactory\smallfactory.alp` | 16 | 4 | 3 | Second | has connectors to clone |
| `Airoport\Airoport.alp` | 7 | 8 | 8 | Minute | has connectors to clone; extra agent classes must be kept or removed by hand |
| `market\market.alp` | 0 | 1 | 0 | Second | extra agent classes must be kept or removed by hand |
| `WOM\WOM.alp` | 0 | 1 | 0 | Minute | extra agent classes must be kept or removed by hand |
| `agent_based\agent based\agent based.alp` | 0 | 0 | 0 | Second |  |

Chosen donor: `JOB SHOP\JOB SHOP.alp`

## 3. Planned operations (17)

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

## 5. Manual steps that the generator never does

* Open the project in AnyLogic and check that it compiles (this tooling cannot compile).
* Draw the presentation geometry; block positions are only approximate.
* Attach the shift `Schedule` to the pools (no Schedule block exists in the library).
* Add failures, statistics and agent statecharts if the specification asks for them.

