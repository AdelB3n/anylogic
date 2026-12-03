# Modeling rules

Actionable rules for any session that designs, specifies or generates an AnyLogic model. Every rule carries
its source, in the vocabulary of `README.md`. An `Engineering recommendation` is not a textbook rule and
must not be presented as one.

## 1. From specification to conceptual model

| # | Rule | Source |
|---|---|---|
| 1.1 | State the question the model answers before choosing the abstraction level | `Book-derived` p.25-26 |
| 1.2 | Treat the model as a representation of the system, never as the system | `Book-derived` p.25 |
| 1.3 | Prefer the smallest model that answers the question; workarounds signal the wrong paradigm or language | `Book-derived` p.6 |
| 1.4 | If a virtual entity is needed to establish causal sequence, reconsider the agent paradigm | `Book-derived` p.47 |
| 1.5 | If a system state feeds back into arrivals or service, model the feedback explicitly | `Book-derived` p.38 |
| 1.6 | Name the decision unit (person, household, lot, machine) before modelling individuals | `Book-derived` p.54 |
| 1.7 | Every number in the model traces to the specification; every unknown becomes a numbered assumption | `Engineering recommendation` |

## 2. Paradigm selection

| # | Rule | Source |
|---|---|---|
| 2.1 | Entities competing for resources in a sequence of operations -> discrete event | `Book-derived` p.45 |
| 2.2 | No visible process flow but known individual behaviours -> agent based | `Book-derived` p.49 |
| 2.3 | Aggregates, feedback loops and non-measurable notions -> system dynamics | `Book-derived` p.38, p.45 |
| 2.4 | Two paradigms in one model is a deliberate architecture decision, not a rescue | `Book-derived` p.38, p.6 |
| 2.5 | In this repository only the process paradigm and (structurally) the pedestrian library are buildable | `Verified from templates`, `catalog/STRUCTURE.md` |

## 3. Process-flow block selection

| # | Rule | Source |
|---|---|---|
| 3.1 | A service is one `Service` block when the target library has it; `Seize -> Delay -> Release` is the fallback for a library that does not. In PML 8.9.10 `Service` exists and is `Verified in AnyLogic` (17 instances, 8 760 h, twice) - the older statement "Service is not in this library" was true of `templates/`, not of the library (`SHIFT_AWARE_PROCESSING.md` s.7) | `Verified in AnyLogic`; `catalog/STRUCTURE.md` s.13; `PML_BLOCK_REFERENCE.md` 3.6 |
| 3.2 | Only use port names in the vocabulary table; anything else was never observed | `Verified from templates` s.6; `PML_BLOCK_REFERENCE.md` s.5 |
| 3.3 | A branch is a normal operation, but its condition must come from the specification | `Book-derived` p.45 |
| 3.4 | Do not mix pedestrian-library and process-library blocks in one flow without a donor that does | `Verified from templates` (no such connector observed) |
| 3.5 | Every block must be reachable and every output port must have a destination, or be deliberately unused | `Engineering recommendation` |
| 3.6 | In a model with a working calendar, **every** `Service` (or `Seize`) that runs an operation longer than one shift block carries `suspendResumeEntities = true` and `taskPreemptionPolicy = self.PP_SEIZE_ANY_RESOURCE`, and the pool is left at `endOfShiftTaskMayPreemptOtherTasks = true`. Without the pair the model is a 24-hour plant that reports one-shift costs | `Verified in AnyLogic`, two runs one parameter apart: `electrical` 66.5 % -> 93.3 %, queue flat-at-2 -> 0..49, throughput 232 -> 166 (`SHIFT_AWARE_PROCESSING.md` s.8) |
| 3.7 | A fork is `Split` (`numberOfCopies = 1`, ports `out` / `outCopy`) and a join is `Combine` (`combineMode = self.ENTITY1`, ports `in1` / `in2`); both ports of each branch must terminate in the join, and the joined agent must be `ENTITY1` so per-entity data survives | `Verified in AnyLogic` (232 and 166 joins, no deadlock, no lost agent) |
| 3.8 | A cycle-triggered `Downtime` count must be predicted **after** the suspension configuration is fixed, because suspension increments the cycle counter; a "once every N months" requirement has no elapsed-time trigger and must be converted to cycles or to a schedule | `Verified in AnyLogic` (226 events for 238 paintings) + `Verified from the library declaration` (`cyclesToOccurrence` description) |


## 4. Resources and queues

| # | Rule | Source |
|---|---|---|
| 4.1 | Determine which block holds waiting agents before writing any routing or KPI expression | `Engineering recommendation`, from defect history |
| 4.2 | Do not assume `Queue.size()` is the complete waiting population | `Verified in AnyLogic`, `ANYLOGIC_KNOWLEDGE.md` s.7 |
| 4.3 | For shortest-queue routing, compare all candidate waiting populations and break ties only among the minima | `CLINE_RULES.md` s.6 |
| 4.4 | Never double-evaluate a routing decision; an agent is routed exactly once | `Verified in AnyLogic`, defect 4 |
| 4.5 | Every resource acquired must be released on every path | `Engineering recommendation` |
| 4.6 | Utilisation must equal arrival rate x mean service time / servers, or the structure is wrong | `Book-derived` p.32 + `Engineering recommendation` |
| 4.7 | Distinguish customers waiting from customers being served in every reported metric | `CLINE_RULES.md` s.6 |
| 4.8 | Cross-check the two system KPIs with Little's law: `WIP counter` must equal `throughput rate x mean lead time`. A disagreement of more than noise means one of the two definitions is wrong, and the flow is the place to look - a global FIFO timestamp queue mispairs entries on any flow with a fork/join or a rework loop | `Run arithmetic`, TelaioTech: 245 against 54.7 (`troubleshooting.md` S4) |
| 4.9 | Every throughput figure must be below the ceiling `bottleneck installed hours / work content per unit`; a figure above it proves that some resource is not being charged for its work | `Run arithmetic`, TelaioTech run A: 232 reported against 185 available (`troubleshooting.md` S2) |
| 4.10 | A queue that stays flat in front of a stage whose load exceeds 100 % is a configuration defect, not a lucky plant | `Verified in AnyLogic`, the same run pair (`troubleshooting.md` S3) |


## 5. Routing blocks

| # | Rule | Source |
|---|---|---|
| 5.1 | `<Parameters>` lists exactly the class's `Parameter` variables, in declaration order, no `PlainVariable` | `Verified in AnyLogic`, defect 3 |
| 5.2 | A condition reading live state or drawing a random number requires `choiceIsVolatile = true` | `Verified in AnyLogic`, defect 4 |
| 5.3 | Do not rewrite a routing expression to dodge the second evaluation | `CLINE_RULES.md` s.6 |
| 5.4 | `SelectOutput` has no donor in `templates/`; a hand-authored instance is `Unverified` until it has been run once. The two supermarket blocks are `Verified in AnyLogic` since 2026-12-03 (G1: 81 of 299 agents, 27.1 %, no exception) - they are the reference for a new block, not a licence for one | `Verified from templates` s.13; `Verified in AnyLogic`, gate G1 |

## 6. Randomness

| # | Rule | Source |
|---|---|---|
| 6.1 | Every distribution states family, parameters, units and implied mean | `Engineering recommendation` |
| 6.2 | Keep `fixedSeed` and record the seed; an unrecorded seed is an unreproducible run | `Verified from templates` s.10 |
| 6.3 | `>= 10` replications before a mean is a result; 5 seeds are a demonstration | `.clinerules` 4.6 / 6 |
| 6.4 | Do not claim warm-up unless it is implemented; the PML has no warm-up flag | `Verified in AnyLogic` |
| 6.5 | `exponential(x)` takes the **rate** `x` in the model time unit, so the mean is `1/x`; write `exponential(1.0/2.0)` for a 2-minute mean and never `exponential(2)` | `Manual-derived` manual p.50 ("drawn from an exponential distribution parameterized with the given rate. For example, if the rate is 0.2 the timeouts will have mean values of 1/0.2 = 5 time units"), signature `exponential( lambda, min )` on manual p.83; corroborated by `templates/smallfactory/smallfactory.alp` line 266, which writes `exponential( 1.0/10.0 )` - the division form only makes sense if the argument is a rate; signatures `exponential(double)`, `exponential(double, double)` confirmed in the installed API reference, `javadoc/com/anylogic/engine/UtilitiesRandom.html` |
| 6.6 | Write every exponential rate as the division `1.0/mean` so the implied mean is readable in the expression itself, and state that mean in the specification and the report | `Engineering recommendation`, practised in `specifications/supermarket.md` s.2 and `specifications/production_line.md` |
| 6.7 | The second argument is a truncation floor, not a distribution parameter: `exponential(lambda, min)` returns values above `min` and discards samples that fall below it; pass `-infinity` for no limit | `Verified from the installed API reference`, `javadoc/com/anylogic/engine/UtilitiesRandom.html`: `exponential(double lambda, double min)`, `lambda - the shape parameter`, `min - the minimum x value ... truncated to return values above this` |

## 7. Parameters and experiments

| # | Rule | Source |
|---|---|---|
| 7.1 | Model parameters are `<Variable Class="Parameter">`; there is no class-level `<Parameter>` tag | `Verified from templates` s.3 |
| 7.2 | `ActiveObjectClassId` must equal an existing class `<Id>` | `Verified from templates` s.10 |
| 7.3 | `FinalTime` is in the model time unit; never change the unit without rescaling it | `Verified from templates` s.10 |
| 7.4 | State the model time unit in the specification, `GENERATED.md` and the report | `ANYLOGIC_KNOWLEDGE.md` s.10 row 1 |

## 8. Validation and reporting

| # | Rule | Source |
|---|---|---|
| 8.1 | Never describe static validation as compilation | `CLINE_RULES.md` s.8 |
| 8.2 | Report which of the five levels was reached: static, build, one run, replications, none | `verification_validation.md` s.1 |
| 8.3 | A run without a recorded seed is not evidence | `Engineering recommendation` |
| 8.4 | When two gates disagree, name the inventory each uses; never silence one | `specifications/supermarket.md` D3 |
| 8.5 | Distinguish a model error from a PLE edition limit (50 000 dynamic agents) | `ANYLOGIC_KNOWLEDGE.md` s.6 |
| 8.6 | Convert every confirmed defect into a permanent gate | `PROJECT_LOG.md` 2026-12-03 |
| 8.7 | A static gate proves a file is not malformed, never that a model is physically right. The TelaioTech AS-IS build passed `--check`, compiled and ran to the horizon while over-reporting throughput by 26 %. Quote the level reached, never "it works" | `Verified in AnyLogic` + `Run arithmetic` (`troubleshooting.md` S7) |
| 8.8 | A semantic claim is strongest when it comes from two runs that differ in **one** configuration element and nothing else; report both sides, and check that the observed change orders itself the way the mechanism predicts (here: by operation length) before calling it causal | `Verified in AnyLogic`, run A vs run B (`SHIFT_AWARE_PROCESSING.md` s.8) |
| 8.9 | Do not quote a cumulative mean from a run that starts empty as if it were a steady state; quote the marginal rate over a stated window and say what the warm-up was | `Run arithmetic`, TelaioTech (`experimentation_and_kpis.md` s.6) |


## 9. Capability honesty

| # | Rule | Source |
|---|---|---|
| 9.1 | Never invent `.alp` tags, parameter lists, ids or ports | `CLINE_RULES.md` s.4 |
| 9.2 | Hand-authoring is allowed only under the four conditions of `CLINE_RULES.md` s.5, with a named open gate | `CLINE_RULES.md` s.5 |
| 9.3 | A missing block class produces a blocked plan and exit code 2, not a substitute block | `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P13 |
| 9.4 | Describe the system as a prototype with demonstrated process-modeling capability, not as a universal generator | `ANYLOGIC_KNOWLEDGE.md` s.8 |

## Related

- `MODEL_DESIGN_CHECKLIST.md` / `MODEL_VALIDATION_CHECKLIST.md` - the same rules as checklists
- `BOOK_STUDY_REPORT.md` - which rules are book-derived and which are repository doctrine
