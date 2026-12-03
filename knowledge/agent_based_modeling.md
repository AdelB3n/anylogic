# Agent-based modeling

Relevant to this repository because `templates/market`, `templates/WOM` and `templates/agent_based`
are agent-based, and two of the four supplied reference projects are agent models. The generator does
**not** build agent-based models yet (`ANYLOGIC_KNOWLEDGE.md` section 8).

## 1. When the method applies

`Book-derived` (book p.49): agent-based modeling is more recent than the other two methods. Until the
early 2000s it was largely an academic topic; adoption by practitioners started in 2002-2003, triggered
by a desire for deeper insight into systems the traditional approaches capture badly, by advances from
computer science (object-oriented modeling, UML, statecharts), and by the growth of CPU power and
memory - agent models are more demanding of both than system dynamics or discrete-event models.

`Book-derived` (book p.49), the operative definition: **"You may not know how the system as a whole
behaves, what are the key variables and dependencies between them, or simply don't see that there is a
process flow, but you may have some insight into how the objects in the system behave individually.
Therefore, you can start building the model from the bottom up by identifying those objects (agents)
and defining their behaviors."**

`Book-derived` (book p.50): you either connect the agents to each other and let them interact, or put
them in an environment that may have its own dynamics; the global behaviour **emerges** from many
concurrent individual behaviours.

## 2. What counts as an agent

`Book-derived` (book p.54): agent-based modeling does not assume any particular abstraction level. If
the agents are individuals, the model is more detailed than a segmented system-dynamics model; but the
agents can equally be competing projects, companies, or ideas.

`Book-derived` (book p.54): deciding what should be an agent is not trivial. In an automobile-market
model the agents are **households, not individual people**, because the decision about which car to buy
is made at household level and depends on household parameters.

Two corrections the author makes explicitly, both worth keeping because the opposite is widely
repeated:

- `Book-derived` (book p.54): **agents are not cellular automata** and do not have to live in discrete
  space. In many agent models space is absent altogether; when it is needed it is usually continuous -
  a geographic map or a facility floor plan.
- `Book-derived` (book p.54): agent-based modeling does **not** assume clock "ticks" or "steps" on
  which agents test conditions. Most well-built agent models are **asynchronous** - conditions are
  tested and things happen only when they need to. Continuous-time dynamics can also be part of agent
  or environment behaviour.

## 3. How behaviour is expressed

`Book-derived` (book p.50): there are no standard languages for agent-based modeling. Structure is
created with graphical editors or scripts. Behaviour is specified in many ways; **frequently the agent
has a notion of state and its actions depend on that state, in which case behaviour is best defined
with statecharts.** Sometimes behaviour is rules executed on special events. The internal dynamics of
an agent can be captured with a system-dynamics or discrete-event submodel, and the environment around
the agents likewise - which is why a large percentage of agent-based models are multi-method.

`Book-derived` (book p.55): the agent-based version of the epidemic example can be extended naturally
and incrementally to social networks, households, contacts at work and at home, treatment, vaccination
- "all can be captured in the agent based model, naturally and incrementally". That extensibility is
the practical argument for the method when requirements are expected to move.

`Manual-derived` (manual p.21-100): the AnyLogic 8 in Three Days agent-based chapter is the `market`
model (product diffusion, phases for the consumer behaviour, word of mouth, discards, delivery time,
impatience, parameter comparison) - the same project that sits in `templates/market`.

## 4. What the templates actually contain

`Verified from templates` (`catalog/STRUCTURE.md` sections 1, 7, 8):

- `market.alp`: 2 classes, 1 block, 0 connectors, time unit **Second**. A population is an
  `<EmbeddedObject>` whose `ActiveObjectClass` points at a model-local class (`Consumer`), with
  `ReplicationFlag=true`, `Replication` a `CodeValue`, `CollectionType ARRAY_LIST_BASED`.
- `WOM.alp`: same shape, time unit **Minute**, class spelled `Cosumer` on disk (sic - do not "fix" it,
  it is the identifier that project uses).
- `agent_based/agent based/agent based.alp`: 1 class, 0 blocks, 0 connectors, time unit Second - a
  skeleton, not a demonstration.
- There is **no `<Statechart>` tag**: a statechart is a set of `StatechartElement` entries in
  `StatechartElements`, referenced through `<StatechartReference>`. In `market` and `WOM` these are the
  only mechanism used to model consumer behaviour.
- `ReplicationFlag` decides whether an element is a population; `Replication` is present with a default
  of `100` even when the flag is false.

## 5. Failure modes to expect

`Book-derived` (book p.54) plus repository evidence:

- Making a person an agent when the decision is made at a higher level (household, firm) inflates the
  agent count and changes the behaviour. `Engineering recommendation`: state the decision unit in the
  specification before modelling.
- Assuming discrete space or clock ticks leads to a cellular-automaton model that is neither what the
  author describes nor what AnyLogic does by default.
- `Verified in AnyLogic` (`ANYLOGIC_KNOWLEDGE.md` section 6): **the PLE edition stops a run at 50 000
  dynamically created agents.** An agent-based design that creates agents per event hits this wall in a
  Personal Learning Edition run. It is an edition limit, not a model defect, and must be reported as
  such.

## Related

- `statecharts_and_agent_behavior.md` - the behaviour language
- `multimethod_modeling.md` - agents containing process flowcharts or stock-and-flow diagrams
- `REFERENCE_PROJECT_FINDINGS.md` - the three agent templates in detail
