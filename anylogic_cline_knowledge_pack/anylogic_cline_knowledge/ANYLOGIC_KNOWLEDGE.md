# AnyLogic knowledge base for this workspace

Last updated: 2026-12-02
Target environment observed in this work: AnyLogic 8.9.10 Personal Learning Edition (PLE).

## 1. Purpose

This file is persistent project context for Cline. It records the user's existing reference projects, the generator goal, demonstrated outcomes, known pitfalls, and validation expectations.

The goal is to build a reusable Python-based generator that creates complete, native, editable AnyLogic projects from JSON simulation specifications.

## 2. Existing reference projects

The user already supplied these four real AnyLogic projects during the initial teaching phase:
- `Airport`
- `JOB SHOP`
- `market`
- `smallfactory`

They are the reference library. Do not ask the user to supply them again and do not modify them.

Cline previously inspected these projects during the teaching phase. Do not repeat that analysis for routine generation tasks. Consult existing workspace documentation, especially `specifications/anylogic_structure.md` if it exists.

Important: the detailed contents of these projects are not reproduced in this file. Use the actual project files and existing analysis documents as the source of truth. Do not infer undocumented component structures from project names.

## 3. Generator goal and intended architecture

The requested generator is Python-based and should:
1. Accept a simulation specification in JSON.
2. Select the most appropriate reference/template project.
3. Copy it into `generated/<project-name>/`.
4. Modify project files using exact structures learned from real projects or verified AnyLogic-authored donor components.
5. Generate Java source for custom logic where appropriate.
6. Generate model documentation automatically.
7. Check for missing files and invalid references.
8. Preserve all original reference projects.
9. Never fabricate AnyLogic XML structures.
10. Produce a validation report.

Expected scripts:
- `scripts/generate.py`
- `scripts/validate.py`
- `scripts/project_utils.py`

Expected supporting files:
- `specifications/example.json`
- `README.md`

The generator should be incremental, testable, and conservative. Do not claim it supports every AnyLogic model type until demonstrated.

## 4. Demonstrated generated project: ProductionLine / JOB SHOP test

A generated production-line model was opened in AnyLogic 8.9.10 PLE.

Observed initial issues:
- Five duplicate connector-name errors.
- `SourceDeliveryTrucks` could not be resolved in Main startup code.
- A later runtime error reported that an agent could not leave `root.productArrival.out`.

These were debugging findings from the generated project. Do not assume the same causes apply to future models without inspecting them.

The model later ran until it reached the PLE limit of 50,000 dynamically created agents. This is an edition limit, not necessarily a model logic defect. The user explicitly said this limit did not need to be fixed for that test.

## 5. Demonstrated generated project: Supermarket

A separate Supermarket simulation was generated and run in AnyLogic PLE.

Visible model structure:
- `customerArrivals`
- `routeLane`
- `routeLane23`
- `queue1`, `queue2`, `queue3`
- `cashierSeize1`, `cashierSeize2`, `cashierSeize3`
- `serviceDelay1`, `serviceDelay2`, `serviceDelay3`
- `cashierRelease1`, `cashierRelease2`, `cashierRelease3`
- `customerLeft1`, `customerLeft2`, `customerLeft3`
- Three cashier resources.

The model initially routed nearly all customers to checkout 1. The displayed utilization was approximately 99% for cashier 1 and 0% for cashiers 2 and 3.

A subsequent run showed activity at all three checkout counters:
- 233 customers arrived.
- Checkout 1 completed 84 customers.
- Checkout 2 completed 78 customers.
- Checkout 3 completed 65 customers.
- Six customers appear to have remained in the system at the displayed simulation end.
- Cashier utilization shown: 81%, 77%, and 63%.
- The simulation status displayed `Finished`.

This is visual evidence that all three checkout lanes were active in that run. It is not, by itself, proof that every routing edge case or statistical calculation is correct.

### Supermarket model parameters from the generation specification

- Time unit: minutes.
- Simulation duration: 480 minutes.
- Warm-up period: 30 minutes.
- Replications requested: 5.
- Customer interarrival time: exponential, mean 2 minutes (30 customers/hour).
- Three checkout counters.
- One cashier/resource per counter, capacity 1.
- Service time: triangular distribution with minimum 2, most likely 4, maximum 8 minutes.
- Routing requirement: choose the shortest queue; randomly break ties among queues with the minimum length.
- Customer statistics requested: arrival time, assigned counter, waiting time, service start/completion, and total time in system.
- System KPIs requested: arrivals, served, average waiting/service/system time, maximum queue length, average number in system.
- Per-checkout KPIs requested: utilization, customers served, average waiting time, maximum and average queue length.

### Utilization calculation

For the triangular service distribution:
`mean service time = (2 + 4 + 8) / 3 = 4.6667 minutes`.

At 30 arrivals/hour and three equally loaded cashiers:
`utilization per cashier ≈ (30 × 4.6667) / (60 × 3) = 0.7778`, or approximately 77.8%.

This is a theoretical balanced-load estimate, not a guarantee for a finite random simulation. The observed 81%, 77%, and 63% are plausible finite-run results, but the third cashier's lower utilization warrants checking routing and measurement over multiple seeds/replications if precise balance is important.

## 6. Important AnyLogic / PLE constraint

The user uses AnyLogic Personal Learning Edition 8.9.10.

A run displayed:
`The model has reached the maximum number of dynamically created agents (50000) for this edition of AnyLogic.`

The user explicitly stated that this was not a problem they needed fixed. Do not automatically reduce arrival rates or simulation duration just to avoid the PLE cap unless the user asks or the cap prevents a required test.

## 7. Known generation and debugging lessons

- Unique names matter: generated connectors with duplicate names caused build errors.
- References in Java startup code must point to actual model elements. A reference such as `SourceDeliveryTrucks.inject(1);` failed because AnyLogic could not resolve it in the generated model.
- A source output-port runtime error occurred when an agent could not leave `productArrival.out`. Inspect downstream capacity, block behavior, topology, and flow protocol rather than blindly increasing all capacities.
- A visually correct process diagram is not sufficient. Build and runtime behavior must be checked.
- The Supermarket routing failure showed that generating a SelectOutput block with an incorrect serialized structure can cause logic to behave unexpectedly.
- Cline investigated the possibility that the generated SelectOutput XML had foreign Queue parameters/elements and that a real AnyLogic-authored SelectOutput donor was needed. Treat that root-cause explanation as a Cline investigation/hypothesis unless the donor comparison and IDE test conclusively verified it.
- Use real AnyLogic-authored donor components when serialized component structure is uncertain.
- A routing expression based only on `queueN.size()` may be wrong if agents can also wait inside Seize/resource queues. Inspect where agents actually wait and measure the complete waiting population relevant to the routing decision.

## 8. Status and limits of current capability

Demonstrated:
- Cline generated at least one native process-modeling project that opened in AnyLogic.
- A generated model was built after localized corrections.
- A generated Supermarket process flow ran to completion in a displayed run.
- Three checkout lanes were active in the final displayed Supermarket run.

Not yet demonstrated:
- Reliable generation of arbitrary AnyLogic projects.
- Reliable generation of all agent-based, system dynamics, pedestrian, road traffic, or specialized library models.
- Robust automated compilation and repair without user intervention.
- Correctness of all KPIs across multiple replications.
- Universal component serialization.

Always describe the system as a working prototype with demonstrated process-modeling capability, not a universal AnyLogic generator.

## 9. How Cline should use this file

For each new project:
1. Read this file and the relevant structure/specification docs.
2. Identify the simulation type and required AnyLogic libraries/components.
3. Select a reference based on actual model structure, not its filename alone.
4. Reuse known-good components or verified donors.
5. Generate into a new folder under `generated/`.
6. Run bounded structural validation.
7. Ask the user to open/build/run in AnyLogic when IDE validation is needed.
8. Update the knowledge base only with findings supported by files or actual AnyLogic results.
