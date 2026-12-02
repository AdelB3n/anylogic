# Reusable AnyLogic patterns and validation status

This document separates demonstrated patterns from assumptions. Update it as new examples are verified.

## A. Process-modeling supermarket pattern

**Status:** `Observed` - an earlier build of the Supermarket ran in AnyLogic 8.9.10 PLE; statistical
correctness was never audited. The build currently on disk has **not** been run: gate G1 and gate G2
are both PENDING in `generated/Supermarket/VALIDATION.md`.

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

Routing as built (`Observed`, gates PASS): two `SelectOutput` blocks, `routeLane` and `routeLane23`.
`routeLane` sends an agent to lane 1 while lane 1 is the shortest queue and breaks ties at random;
`routeLane23` splits the rest between lanes 2 and 3 the same way. Both use `uniform()`, the seeded
generator the distributions already use. Both are serialized with `choiceIsVolatile = true` and
`conditionIsProbabilistic = false` - see section D, `SelectOutput`.

**Critical caution:** Do not assume the explicit Queue block's `.size()` is the full waiting count. Inspect whether customers can wait inside Seize/resource queues or other blocks. Document the exact waiting-count expression and why it measures the intended population.

For this build the assumption is load-bearing: `Seize.capacity = 1` with `maximumCapacity = true`
keeps the wait line in `queueN`, so `queueN.size()` is the complete routing signal. If the Seize wait
line is ever unbounded, `queueN.size()` stops being a complete measure and the routing must change
with it (`VALIDATION.md`, "Inferred and uncompiled" row 4).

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

### SelectOutput serialization / routing - settled

Superseded: the earlier "foreign Queue parameters copied from a Queue donor, needs a genuine donor"
explanation. The failure was two separate defects, both fixed and both recorded in
`generated/Supermarket/VALIDATION.md`:

1. **A `PlainVariable` in `<Parameters>` (defect 3).** `conditionValue` is
   `<Variable Class="PlainVariable">` with `AccessType="private"` - a field the block uses inside its
   icon code, not something a model sets. Naming it in `<Parameters>` makes the block reject the
   whole list, so `condition` stayed unbound and the block kept the library defaults
   (`conditionIsProbabilistic = STATIC / true`, `probability = 0.5`). `Verified in AnyLogic`: every
   customer took `outT` into `queue1`, 99 % / 0 % / 0 % utilisation.
   Prevention: `<Parameters>` lists exactly the class's `Parameter` variables, in declaration order.
   For `SelectOutput` that is `conditionIsProbabilistic`, `condition`, `probability`, `onAtEnter`,
   `choiceIsVolatile`, `onEnter`, `onExitTrue`, `onExitFalse`.
2. **The condition is evaluated twice (defect 4).** `library.xml` documents it on `choiceIsVolatile`
   (`<Variable Class="Parameter">`, Id `1745494631392`, default `false`): under the pull protocol the
   block may evaluate the condition once to choose the recipient and again at transmission, and it
   raises an error if the two readings differ. A condition that reads live queue sizes and draws
   `uniform()` differs by construction. `Verified in AnyLogic`: the run aborted with `root.routeLane:
   The choice for agent 4 changed before the agent transmission: it was false, but became true`.
   Prevention: set `choiceIsVolatile = true` on any routing block whose condition reads live state or
   draws a random number. Do not rewrite the expression to avoid the second evaluation.

Library identity for the class (`Verified from the library declaration`,
`ProcessModelingLibrary.jar -> library.xml`): `<Id>` `1273570417359`, `<Generic>true</Generic>`,
generic parameter id `1412336242931`, ports `in` (`1273570424181`), `outT` (`1273570461036`),
`outF` (`1273570474900`), and nine variables - one `PlainVariable` (`conditionValue`) plus eight
`Parameter`s.

Still open: no `.alp` on this machine contains a `SelectOutput`, so the two blocks are hand-authored
against the library declaration. Whether AnyLogic accepts them is gate G1 - `Unverified` until it
runs.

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
- [ ] Every `SelectOutput` (or other branching block) whose condition reads live state or draws a
      random number carries `choiceIsVolatile = true` and `conditionIsProbabilistic = false`.
- [ ] `<Parameters>` of every block lists exactly its class's `Parameter` variables, in declaration
      order, with no `PlainVariable`.
- [ ] For the Supermarket family: per-lane share of customers is about one third each and per-cashier
      utilisation is about 78 % (`rho = 0.78`); an uneven split is a routing defect, while a uniform
      split with long waits is not.
- [ ] Any reported mean states its replication count and is `>= 10`; a 5-seed sweep is a
      demonstration, not a result.
- [ ] The result claims nothing about a build that has not been run - check
      `generated/<model>/VALIDATION.md` for pending gates first.

## F. Add new patterns carefully

For each new component or model type, record:
- AnyLogic version and edition.
- Donor project/file.
- Exact component type and parameter structure.
- Which fields were changed and why.
- Whether the model opened, built, and ran in AnyLogic.
- Any known limitations.

Use status labels: `Observed`, `Verified in AnyLogic`, `Inferred`, `Unverified`.
