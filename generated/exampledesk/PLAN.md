# PLAN - ExampleDesk

Generated 2026-12-02 15:20 by `python -m app plan`.

* spec graph: `C:\Users\ShkoupPc\Documents\management engineering BG\OM\AnyLogicAI\specifications\example.json` (sha256 23BD86514C3B65E888D2EEE30B63AAD96AE59F174056FCAFB17FD7D188B995B6)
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

## 5. Manual steps that the generator never does

* Open the project in AnyLogic and check that it compiles (this tooling cannot compile).
* Draw the presentation geometry; block positions are only approximate.
* Attach the shift `Schedule` to the pools (no Schedule block exists in the library).
* Add failures, statistics and agent statecharts if the specification asks for them.

