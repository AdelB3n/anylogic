# Queues, resources and routing

The three things that break generated process models. Everything here is either `Verified from
templates` (`catalog/STRUCTURE.md`), `Verified in AnyLogic` (a real 8.9.10 run), or `Book-derived` with a
page number.

## 1. Where do agents actually wait?

`Verified in AnyLogic` (`generated/Supermarket/VALIDATION.md` history): the first routing design measured
`queueN.size()` as "customers waiting for cashier N". That is only correct while the wait line is a real
`Queue` block. If the `Seize` block keeps its own wait list, agents can wait **inside** `Seize` and
`queueN.size()` silently under-counts.

`Verified from templates` (the load-bearing assumption in `generated/Supermarket/VALIDATION.md`): the
model sets `Seize` with `capacity = 1` and `maximumCapacity = true`, which keeps the wait line in the
explicit `Queue` block, so `queueN.size()` *is* the complete routing signal for that model.

**Rule** (`Engineering recommendation`): before writing any routing expression, answer these three
questions in the specification:

1. Which block holds a waiting agent - an explicit `Queue`, the `Seize` wait list, or another block?
2. Is that block's capacity bounded? An unbounded `Seize` line absorbs agents and empties the `Queue`.
3. Does the KPI "waiting time" mean time in `Queue` only, or time in `Queue` + `Seize` wait list?

If the answer changes, the routing expression and the KPI expression must change with it. This is
`ANYLOGIC_KNOWLEDGE.md` section 7 bullet 1 and `VALIDATED_PATTERNS.md` section A's "Critical caution".

`Book-derived` (book p.45): "as long as entities compete for resources and can be delayed, queues are
present in virtually any discrete event model" - a queue in the model is the norm, but *which* queue holds
the wait is a modelling decision, not a library default.

## 2. Resources

`Verified from templates` (`catalog/STRUCTURE.md` sections 6, 12): `ResourcePool` exists (3 instances in
`JOB SHOP`), `Seize` and `Release` exist, `Service` does **not**. A single-server service is therefore
`Seize -> Delay -> Release` with one `ResourcePool` per server group.

`Book-derived` (book p.47): the utilisation of a resource is part of the standard report of the
`ResourcePool` object - not something the modeller computes.

Sanity check that must hold for every reported utilisation (`Book-derived` p.32 + `Engineering
recommendation`):

```
utilisation = arrival rate to the resource * mean service time / number of servers
```

Worked example from this repository (`VALIDATED_PATTERNS.md` section B): 30 customers/hour, triangular
2-4-8 minutes mean 4.6667 minutes = 0.07778 h, 3 cashiers -> `0.7778`. A displayed 81 % / 77 % / 63 %
across three lanes is plausible finite-sample noise; a displayed 99 % / 0 % / 0 % is a routing defect,
not statistics.

## 3. Routing

`Book-derived` (book p.45): "choosing the process branch" is one of the operations a discrete-event model
performs - a branch is a normal construct, not an exception. What the textbook does not tell you is how
AnyLogic 8 serialises it; the two defects below do.

### Defect 3 - the parameter list (`Verified in AnyLogic`)

`conditionValue` on `SelectOutput` is a `<Variable Class="PlainVariable">` with `AccessType="private"` -
an internal field the block uses in its icon code, not something a model sets. Naming it in
`<Parameters>` makes the block **reject the whole list**, so it keeps the library defaults
`conditionIsProbabilistic = STATIC / true` and `probability = 0.5`. Observed result: every customer took
`outT` into `queue1`, utilisation 99 % / 0 % / 0 %.

**Rule** (`Verified in AnyLogic` + `Verified from the library declaration`): `<Parameters>` lists exactly
the class's `Parameter` variables, in declaration order, with no `PlainVariable`. For `SelectOutput`:
`conditionIsProbabilistic`, `condition`, `probability`, `onAtEnter`, `choiceIsVolatile`, `onEnter`,
`onExitTrue`, `onExitFalse`.

### Defect 4 - the double evaluation (`Verified in AnyLogic`)

The run aborted with:

```
root.routeLane: The choice for agent 4 changed before the agent transmission: it was false, but became true
```

`Verified from the library declaration`: `choiceIsVolatile` (Id `1745494631392`, `STATIC`, boolean,
default `false`) exists to suppress the second evaluation and the check.

**Rule** (`Verified in AnyLogic`): every routing block whose condition reads live state (queue sizes,
resource availability) **or** draws a random number must be serialised with `choiceIsVolatile = true` and
`conditionIsProbabilistic = false`. Do not rewrite the expression to avoid the second evaluation.

### Shortest-queue routing, correctly stated

(`Engineering recommendation`, implemented and gated in `generated/Supermarket/`)

- Compare the **complete** waiting population of every candidate lane, not one lane's `Queue`.
- Take the minimum.
- Break ties **only among the minimum-length alternatives**, at random, so lanes are not biased by
  declaration order.
- Ensure exactly one routing decision per arriving agent - a condition that is re-evaluated may decide
  twice (defect 4).
- Two `SelectOutput` blocks are enough for three lanes (`routeLane`: lane 1 vs. the rest; `routeLane23`:
  lane 2 vs. lane 3). A five-way block is not needed.

### Ports

`Verified from templates` (`catalog/STRUCTURE.md` section 6): the legal port vocabulary is a closed list.
Process library: `Source.out`; `Queue.in`/`out`; `Seize.in`/`out`; `Delay.in`/`out`; `Release.in`/`out`;
`Sink.in`; `Conveyor.in`/`out`; `MoveTo.in`/`out`; `RackStore.in`/`out`; `RackPick.in`/`out`. Pedestrian
library: `PedSource.out`; `PedSink.in`; `PedService.in`/`out`; `PedWait.in`/`out`; `PedGoTo.in`/`out`;
`PedSelectOutput` `in`, `out1`, `out2`.

A port name outside that table must not be used, and a connector whose ports contradict the intended flow
direction is a modelling error, not a serialisation detail.

## 4. Bottlenecks

`Book-derived` (book p.46): bottleneck identification is one of the seven standard outputs of a
discrete-event model. In the process paradigm the signal is a resource whose utilisation approaches 1
while upstream queues grow without bound; in a finite run it shows as an ever-growing queue length and an
agent count that never returns to zero.

`Engineering recommendation`: never report a bottleneck from one run. Report it from utilisation per
resource plus the queue-length trend across the replication set, and state the observation window.

## Related

- `discrete_event_modeling.md` section 6 - the pull protocol
- `randomness_and_statistics.md` - why one run is not a result
- `MODELING_RULES.md` sections 4-5 - these rules as checkable statements
