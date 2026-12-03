# Multimethod modeling

Not a generator capability - a design question. If a specification needs two paradigms, this
repository's answer today is a blocked plan, not a hybrid `.alp`.

## 1. The idea

`Book-derived` (book p.38): "Sometimes, different parts of the system are best (meaning most naturally
or elegantly) modeled using different methods. In this case, a multi-method model is built."

`Book-derived` (book p.6, preface): the book exists because "system dynamics and discrete event
(process-centric) modeling are the two traditional modeling paradigms with over 50 years history. They
existed and were developing (or not developing) in almost complete isolation from one another:
different communities, different conferences, different books, and different software tools with zero
interoperability." The third paradigm, agent-based modeling, arrived in the early 2000s and brought
object-oriented and statechart languages.

`Book-derived` (book p.6): **"the key to creation of clean, minimalist, manageable, and workaround-free
models where modeling languages are used naturally and the constructs are beautiful is knowledge of
different methods and languages and wider thinking."**

## 2. Where the combinations occur

`Book-derived` (book p.50): a large percentage of agent-based models are multi-method, because the
internal dynamics of an agent is often best captured with a stock-and-flow diagram or a process
flowchart, and the environment around the agents likewise.

`Book-derived` (book p.241-286, chapter 6) is the technical chapter: architectures, the choice of model
architecture and methods, system dynamics inside discrete elements, discrete elements inside system
dynamics, agent-based next to discrete-event, referencing model elements located in different active
objects, and simulation performance of multi-method models. **That chapter has not been studied for
this base** (`STUDY_PROGRESS.md`).

## 3. What this repository can and cannot do

- `Verified from templates` (`catalog/STRUCTURE.md`): every template is single-paradigm. The process
  templates (`JOB SHOP`, `smallfactory`) and the pedestrian template (`Airoport`) contain no
  stock-and-flow elements; the agent templates (`market`, `WOM`) contain statecharts but only one block
  each.
- The `.alp` schema (`catalog/STRUCTURE.md` section 2) permits an `ActiveObjectClass` to hold
  `EmbeddedObjects`, `Variables`, `Functions`, `Connectors`, `AgentLinks`, `StatechartElements` and
  `Presentation` at the same time - so a multi-method model is representable **in principle**.
  `Verified from templates`: no instance of the combination exists here, so no combination has ever been
  cloned successfully.
- Therefore: **a multi-method specification is out of scope** for generation. It is not "hard", it is
  `Unverified`, and the `.clinerules` rule is explicit - do not invent markup whose schema was never
  observed.

## 4. Practical rule

Before concluding that a specification needs two methods, test whether one method with a bit more
detail suffices. `Book-derived` (book p.6): the author's complaint is modellers fitting problems into
the wrong paradigm, not modellers using one paradigm. A process model with a well-chosen routing rule
or a resource pool is usually cleaner than a two-paradigm construction.

If two methods are genuinely required, the honest deliverable is a specification-level design note
stating which part needs which method, plus a blocked plan - and a request for a real `.alp` that
demonstrates the combination before any generation is attempted.

## Related

- `conceptual_modeling.md` - the paradigm decision
- `agent_based_modeling.md` section 3 - agents containing other methods
- `system_dynamics.md`