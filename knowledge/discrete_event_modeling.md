# Discrete-event (process) modeling

The paradigm this repository's generator targets: `python -m app` builds Process Modelling Library
(PML) models only, and `catalog/STRUCTURE.md` is the authority on what that library can express here.

## 1. The method

`Book-derived` (book p.45): discrete-event modeling is almost as old as system dynamics; in October
1961 an IBM engineer, Geoffrey Gordon, introduced the first version of GPSS, considered the first
software implementation of the method.

`Book-derived` (book p.45): **"The idea of discrete event modeling method is this: the modeler
considers the system being modeled as a process, i.e. a sequence of operations being performed across
entities."** Operations include delays, service by various resources, choosing the process branch,
splitting, combining. As long as entities compete for resources and can be delayed, queues are present
in virtually any discrete-event model. The model is specified graphically as a process flowchart whose
blocks represent operations; it usually begins with "source" blocks that generate entities and ends
with "sink" blocks that remove them.

`Book-derived` (book p.46): the flowchart is the same object the business world calls a process
diagram, and that familiarity is one reason discrete-event modeling has been the most successful method
at penetrating the business community.

## 2. What makes a process model valid

`Book-derived` (book p.46): arrival times and service times are usually stochastic, therefore the
model is stochastic and needs a run length and/or replications before the output means anything.

`Book-derived` (book p.46) lists the typical outputs expected from a discrete-event model. This is the
best available checklist for our KPI tables:

- utilisation of resources
- time spent in the system, or in a part of it, by an entity
- waiting times
- queue lengths
- system throughput
- bottlenecks
- cost of entity processing and its structure

`Book-derived` (book p.47): output data are generated *as the model runs*; statistics are collected at
the blocks **and** by the entities as they move through the flowchart. The utilisation of a resource is
part of the standard report offered by the `ResourcePool` object; each entity measures its time in the
system by taking a timestamp at entry and comparing it with the current time at exit.

That last sentence is the textbook justification for the repository's rule that utilisation of a
single-server resource must satisfy `rho = arrival rate * mean service time` - it is not a separate
definition, it is the same one.

## 3. The bank example, and why it matters for routing

`Book-derived` (book p.46, Example 2.2): 45 clients per hour; half go to the ATM, half to the cashiers;
ATM usage triangular 1-4-2 minutes; cashier service triangular 3-20-5 minutes; after the ATM 30 % go to
the cashiers; five cashiers **with a single shared queue**; after cashier service the client leaves.

`Book-derived` (book p.47), describing the flowchart built for it: `ClientsArrive` at 0.75 per minute,
50/50 split, `Delay ServiceAtATM` preceded by a `Queue`, cashier service modelled by a **pair of
`Service` blocks** with triangular service time and a `ResourcePool` of capacity 5, and a `Sink`.

Three transferable points:

1. A "service" is `Seize -> Delay -> Release` (or a `Service` block where the library has one). Our
   templates have the three separate blocks, not `Service` (`catalog/STRUCTURE.md` section 13), so the
   generator must build the triple.
2. A single shared queue in front of K servers is a *modelling decision*, not a default. It is the
   shortest-queue rule taken to its limit, and it changes the waiting time relative to K separate
   queues. The supermarket model in `generated/Supermarket/` deliberately does the opposite (one queue
   per lane, shortest-queue routing) because the specification demanded separate lines.
3. Every branch in the flowchart needs a condition that is defined in the specification. The 50/50 and
   30 % splits above are explicit numbers, not a modeller's choice.

## 4. Abstraction level and the simulation engine

`Book-derived` (book p.47): the abstraction level of discrete-event modeling is significantly lower
than that of system dynamics; the diagram mirrors the sequential steps that happen in the physical
system. Each object is represented by an entity or a resource unit and keeps its individuality; the
"perfect mix" assumption of a system dynamics model is dropped; time delays can be deterministic or
stochastic with any probability distribution.

`Book-derived` (book p.49): behind the GUI, every discrete-event tool has a simulation engine that
supports a **discrete clock and an event queue**, and moves entities through the process flowchart.

`Book-derived` (book p.49): discrete time, and its implementation in the simulation engine, is
discussed in Chapter 8 ("Discrete events and Event model object", book p.321-339). That chapter has
**not been studied yet** - see `STUDY_PROGRESS.md`. Until it is, the event-loop explanation above is the
only engine-level statement in this base that is book-derived.

## 5. How the process model is serialised in AnyLogic 8 (verified)

This is the part our generator actually writes. `Verified from templates` (`catalog/STRUCTURE.md`
sections 4-7, 10):

- **A block is an `EmbeddedObject` that is a direct child of `<EmbeddedObjects>`** inside an
  `ActiveObjectClass`. The block type is `ActiveObjectClass/ClassName` (for example `Queue`, `Seize`,
  `Delay`, `Source`, `Sink`), the package is `com.anylogic.libraries.processmodeling`.
- `<GenericParameterSubstitute>` must be copied **together with** the block: it binds the instance to
  the library parameter set of its class, and "a clone without it is not a legal instance".
- Block parameters are `<Parameter><Name>..</Name><Value Class="...">`. Four value encodings were ever
  observed: `CodeValue`, `CodeUnitValue`, `Double`, `EntityCodeValue`. A `<Parameter>` with only a
  `<Name>` and no `<Value>` is **unset** and AnyLogic uses the library default - the inventory records
  it as absent rather than inventing a value.
- `on*` parameters are the action hooks (`onEnter`, `onAtExit`, `onExit`, `onRemove` on `Delay`;
  `onBeforeArrival`, `onAtExit`, `onExit`, `onDiscard` on `Source`). Their value is
  `<Value Class="CodeValue"><Code>java</Code>`.
- **A connector resolves blocks by name, not by id.** Renaming a block means editing every
  `*EmbeddedObjectReference/ItemName` that mentions it, and rewiring means rewriting four reference
  elements (`SourceEmbeddedObjectReference`, `SourceConnectableItemReference`, and the two target
  ones). `Points` only affects the drawing.
- Legal port names are exactly the vocabulary in `catalog/STRUCTURE.md` section 8. A port name that is
  not in that table "was never observed in this library and must not be used".

## 6. Pull protocol and the double evaluation of a condition

`Verified in AnyLogic` (defect 4, `generated/Supermarket/VALIDATION.md`): a `SelectOutput` evaluates its
condition twice under the pull protocol - once to choose the recipient, once at transmission - and
aborts with *"The choice for agent N changed before the agent transmission: it was false, but became
true"* when the two readings differ. A condition that reads live queue sizes and draws `uniform()`
differs by construction.

`Verified from the library declaration` (`ProcessModelingLibrary.jar -> library.xml`): the parameter
`choiceIsVolatile` (Id `1745494631392`, default `false`) exists precisely for this, and its own
description says the block may evaluate the condition twice and that enabling it suppresses the second
evaluation and the check.

Consequence, and this is the single most expensive lesson in the repository: **any routing block whose
condition reads live model state or draws a random number must be serialised with
`choiceIsVolatile = true`**, and the expression must not be rewritten to dodge the second evaluation.

## Related

- `queues_resources_routing.md` - the waiting-population and routing rules in detail
- `agent_based_modeling.md` - when the process paradigm is the wrong choice
- `randomness_and_statistics.md` - distributions and runs
