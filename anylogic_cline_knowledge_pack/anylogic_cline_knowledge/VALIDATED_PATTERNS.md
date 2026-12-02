# Reusable AnyLogic patterns and validation status

This document separates demonstrated patterns from assumptions. Update it as new examples are verified.

## A. Process-modeling supermarket pattern

**Status:** Demonstrated visually in AnyLogic 8.9.10 PLE; detailed statistical correctness not independently audited.

Observed process elements:
- Source: `customerArrivals`
- Routing: `routeLane`, `routeLane23`
- Three queues: `queue1`, `queue2`, `queue3`
- Three Seize blocks: `cashierSeize1`, `cashierSeize2`, `cashierSeize3`
- Three Delay blocks: `serviceDelay1`, `serviceDelay2`, `serviceDelay3`
- Three Release blocks: `cashierRelease1`, `cashierRelease2`, `cashierRelease3`
- Three sinks: `customerLeft1`, `customerLeft2`, `customerLeft3`
- Three cashier resources, each with capacity one.

Intended flow per lane:
`Queue -> Seize -> Delay -> Release -> Sink`

Intended routing:
- Assign each arriving customer to a shortest waiting line.
- Randomly break ties among shortest lines.
- Ensure the routing decision occurs once per arrival.

**Critical caution:** Do not assume the explicit Queue block's `.size()` is the full waiting count. Inspect whether customers can wait inside Seize/resource queues or other blocks. Document the exact waiting-count expression and why it measures the intended population.

## B. Resource utilization sanity check

For a single-server resource:
`utilization ≈ arrival rate to that resource × mean service time`

For three equally loaded cashiers:
`per-cashier utilization ≈ total arrival rate × mean service time / 3`

For the supermarket specification:
- Total arrival rate = 30/hour.
- Mean triangular service = 4.6667 minutes = 0.07778 hours.
- Three cashiers.
- Approximate per-cashier utilization = 0.7778 (77.8%).

This is a sanity check under balanced routing and steady-state assumptions, not an exact expected finite-run result.

## C. Project generation safety pattern

- Keep reference projects immutable.
- Copy a chosen reference to a new generated output directory.
- Make localized edits only.
- Preserve a backup or Git checkpoint before generator changes.
- Use donor files authored by AnyLogic for components whose serialized structures are not understood.
- Validate exact parameter/child-element lists against donor components.
- Do not claim IDE build success from XML parsing alone.

## D. Error patterns observed

### Duplicate connector names
A generated ProductionLine model reported five `Duplicate name` connector errors.
Prevention: generate unique model-element names and validate uniqueness before opening in AnyLogic.

### Unresolved Java model reference
The generated Main startup code used `SourceDeliveryTrucks.inject(1);`, but AnyLogic reported `SourceDeliveryTrucks cannot be resolved`.
Prevention: resolve references against actual generated model element names; do not invent element identifiers.

### Source output port blocked at runtime
An earlier run reported an agent could not leave `root.productArrival.out`.
Prevention: inspect downstream block capacity, process flow, and protocol. Do not blindly set all capacities to unlimited.

### SelectOutput serialization / routing
Cline identified potentially malformed SelectOutput serialization, including foreign parameters/elements copied from a Queue donor. This was investigated as a likely cause of routing failure. Treat as a hypothesis until validated against a genuine AnyLogic-authored SelectOutput donor and IDE behavior.
Prevention: use a real donor component and compare generated structure against it.

## E. Validation checklist for every new project

- [ ] Project opens in the target AnyLogic version.
- [ ] All required libraries are available.
- [ ] All model-element names are unique.
- [ ] All Java references resolve to actual model elements.
- [ ] All connectors reference valid ports.
- [ ] All component parameter names and serialized children match verified structures/donors.
- [ ] Process-flow paths are connected as intended.
- [ ] Agents cannot become unintentionally blocked or lost.
- [ ] Resource capacities and queue policies match the specification.
- [ ] Simulation experiment stop time and units are correct.
- [ ] KPIs use correct definitions and populations.
- [ ] Simulation runs in AnyLogic.
- [ ] Runtime results are plausible and satisfy basic sanity checks.
- [ ] Validation report distinguishes static checks from IDE checks.

## F. Add new patterns carefully

For each new component or model type, record:
- AnyLogic version and edition.
- Donor project/file.
- Exact component type and parameter structure.
- Which fields were changed and why.
- Whether the model opened, built, and ran in AnyLogic.
- Any known limitations.

Use status labels: `Observed`, `Verified in AnyLogic`, `Inferred`, `Unverified`.
