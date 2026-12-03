# Conceptual modeling

How a written specification becomes a model structure. This is the step that decides whether the
generator produces a clean model or a workaround, and it is the step the textbook cares most about.

## 1. The abstraction-level decision

`Book-derived` (book p.26): choosing the abstraction level and the modeling language is the least
formalised part of the process.

`Book-derived` (book p.9): applications of simulation sort naturally by abstraction level -
physical-level models (anti-lock brakes, stadium evacuation, intersection traffic, battlefield) at the
bottom, highly abstract aggregate models (consumer populations, employment statistics) at the top, and
intermediate levels in between (hospital emergency department: physical space matters for walking
time, but the physical interaction between people is irrelevant because the building is uncongested).

`Manual-derived` (manual p.12): choosing the right abstraction level is critical to project success,
and it is normal - even desirable - to reconsider it as the model develops; in most cases you start
high and add detail as needed.

**Rule derived from both** (`Engineering recommendation`): the abstraction level is chosen by *what
question the model must answer*, not by what is easy to draw. A supermarket question about waiting
time needs individual customers; a question about market share over years does not.

## 2. Finding the entities and the resources

`Book-derived` (book p.45-46): in discrete-event modeling the modeler treats the system as a process -
a sequence of operations performed across entities. Operations include delays, service by various
resources, choosing the process branch, splitting and combining. Entities may represent clients,
patients, phone calls, documents, parts, products, pallets, computer transactions, vehicles, tasks,
projects, ideas. **Resources** represent staff, doctors, operators, workers, servers, CPUs, memory,
equipment, transport.

`Book-derived` (book p.47): identifying entities and resources is *not always easy*, especially in
systems with no obvious continuous process flow - many manufacturing systems fall into this class.
Sometimes a **"virtual" entity** has to be introduced to establish causality and the sequence of
operations. And then: **"If this is so, it may make sense to consider the agent-based modeling method
and represent the system as a set of interacting active units."**

That sentence is the single most useful guideline in the book for our generator: needing a virtual
entity is the signal that the process paradigm is being strained.

## 3. Which method for which question

`Book-derived` (book p.38): sometimes different parts of the system are best modelled with different
methods; in that case a multi-method model is built (see `multimethod_modeling.md`).

`Book-derived` (book p.38, the counterman example): in a shop, the more people arrive per hour the
longer the queue grows. A straightforward discrete-event model gives queue length as a function of
arrival rate and service time - but in a real shop a long queue discourages arrivals, so **the queue
length feeds back to inhibit the arrival rate**. The "straightforward" (open-loop) model "will not be
valid unless it addresses these circular causal dependencies", and identifying such feedback loops is
one of the key advantages of system dynamics.

**Rule** (`Book-derived` p.38 + `Engineering recommendation`): if the specification says anything like
"customers who see a long line leave without joining", the model needs a feedback path. In the process
paradigm that is expressible (a routing decision that can send an agent to a sink, plus a queue-length
reading), but the specification must say so explicitly - a plain `Source -> Queue -> Sink` model cannot
represent it.

## 4. The minimisation principle

`Book-derived` (book p.6, preface): the author is a strong adopter of the minimalist philosophy,
Occam's razor in particular. **"The model that is not clean and beautiful internally is not a good
model. Workarounds (unnatural constructs) are always ugly. And the source of workarounds in many cases
is the inability to express the real world phenomenon within a chosen modeling language at the
necessary level of abstraction."**

`Book-derived` (book p.6): "I have seen many models that could become times smaller, a lot more
manageable, faster, and cleaner, had the modeler used a different method, or a different language.
People try to fit interacting individual behaviors into the process paradigm, emulate processes with
stocks, flows, and delay structures, and so on."

This is the justification for the repository's blocked-plan behaviour: when the library cannot express
the specification, the honest answer is a blocked plan, not an ugly workaround.

## 5. What "cannot be expressed" looks like in this repository

`Verified from templates` (`catalog/STRUCTURE.md` section 13): the six templates do not contain
`Service`, `SelectOutput`, `SelectOutput5`, `Split`, `Combine`, `Batch`, `Match`, `Assembler`,
`Schedule`, `Failure`, `Hold`, `Wait`, `TimeMeasureStart`, `TimeMeasureEnd`, `StatisticsContinuous`,
`StatisticsDiscrete`, `ResourceUnit`, `ResourceAttractor` or `Event`.

Consequences for conceptual design (`Verified from templates` + `Engineering recommendation`):

- A single-path process with resources is expressible: `Source -> Queue -> Seize -> Delay -> Release ->
  Sink`, and `Service` can be built from `Seize -> Delay -> Release`.
- A specification containing a *branch*, *split*, *batch*, *match*, a shift schedule, a failure, or a
  lead-time measurement block is **not** expressible from this library by cloning. That is what
  `python -m app plan` reports as a blocked plan and writes into `PLAN.md`.
- Pedestrian flows are expressible separately (`Airoport`): `PedSource -> PedService / PedWait /
  PedGoTo -> PedSelectOutput -> PedSink`.

## 6. Checklist for the conceptual step

Before any `.alp` is touched:

1. What question must the model answer? (`Book-derived` p.25: the abstraction level follows the
   question.)
2. Are the individual objects distinguishable in a way that matters? If not, the model is too
   detailed (`Book-derived` p.54: in an automobile market the agent is the household, not the person,
   because the decision is made at household level).
3. Do I need a virtual entity? If yes, consider the agent paradigm (`Book-derived` p.47).
4. Is there a feedback loop from a state of the system back into arrivals or service? If yes, say so in
   the specification (`Book-derived` p.38).
5. Does every construct I need exist in `catalog/STRUCTURE.md` section 12? If not, stop and write a
   blocked plan (`catalog/STRUCTURE.md` section 13).
6. Can I name the KPI for each question, and the population it is measured over? (see
   `experimentation_and_kpis.md`)

## Related

- `discrete_event_modeling.md`, `agent_based_modeling.md`, `system_dynamics.md` - the three methods
- `multimethod_modeling.md` - when the answer is "more than one"
- `MODELING_RULES.md` section 1 - the same rules as executable statements
