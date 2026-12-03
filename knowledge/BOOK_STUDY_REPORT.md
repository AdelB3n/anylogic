# Book study report

`The Big Book of Simulation Modeling: Multimethod Modeling with AnyLogic 6` - Andrei Borshchev, 614 pages
(scanned PDF, repo root). Printed page numbers throughout; printed page = PDF page - 1.

## 1. Actual textbook structure

Read from the book's own contents pages (book p.9-18):

| Ch | Title | Pages |
|---|---|---|
| 1 | Modeling and simulation modeling | 25-36 |
| 2 | The three methods in simulation modeling | 37-56 |
| 3 | Agent based modeling, technology overview | 57-141 |
| 4 | How to build agent based models. Field service example | 142-194 |
| 5 | System dynamics and dynamic systems | 195-239 |
| 6 | Multi-method modeling | 240-286 |
| 7 | Designing state-based behavior: statecharts | 287-320 |
| 8 | Discrete events and event model object | 321-339 |
| 9 | Rails and trains | 340-379 |
| 10 | Java for AnyLogic users | 380-429 |
| 11 | Exchanging data with external world | 430-467 |
| 12 | Presentation and animation: working with shapes, groups, colors | 468-520 |
| 13 | Designing interactive models: using controls | 521-538 |
| 14 | 3D animation | 539-564 |
| 15 | Randomness in AnyLogic models | 565-588 |
| 16 | Model time, date and calendar. Virtual and real time | 589-600 |
| - | References | 601 |

Notable sub-structure used later: 2.1 system dynamics (38), 2.2 discrete event (45), 2.3 agent based (49);
4.7 the optimiser (182); 5.4 other experiments and interactive games (221); 6.2 technical aspects of
combining methods (244); 7.3 triggers, guards, actions (294); 8.1-8.3 (321, 324, 335); 15.3 random number
generators and reproducible experiments (583).

The book's own preface (p.6) states that the first edition concentrates on agent-based, system-dynamics and
multi-method modelling, with discrete-event models mostly presented in combination with other methods -
which is why chapter 8 (engine level) is short and why there is **no dedicated discrete-event tutorial and
no V&V chapter**.

## 2. Chapters selected and why

| Selected | Why |
|---|---|
| 1 (p.25-32) | analytical vs simulation limits, queuing bounds - the only way to sanity-check our KPIs |
| 2 (p.38-55) | the paradigm-choice rules; the most valuable 18 pages in the book for this repository |
| 3.5-3.11, 4, 7 structure only | to know what an agent model is made of, without reading 150 pages of API |
| 8 (structure only) | the engine/event chapter; deferred to the next session |
| 15.3 (structure only) | seeds and reproducibility; deferred |
| 6 (structure only) | multi-method; deferred until a request needs it |

Deliberately not selected: ch.9 rails (no rail library here), ch.10 Java (no Java generation yet),
ch.12-14 presentation and 3D (nothing in the library supports generated presentation), ch.13 controls.

## 3. Chapters and page ranges actually studied

Fully read (page by page, visually): book p.5-7 (preface), p.9-18 (contents), p.25-32 (ch.1 up to the
queuing table), p.38-39 and 45 (ch.2.1), p.45-49 (ch.2.2), p.49-55 (ch.2.3).

Structure only (contents page, not body text): ch.3-16.

From the AnyLogic 8 manual: p.5-12 (contents + fundamentals).

Recorded in `STUDY_PROGRESS.md` section 1, which is the authoritative list.

## 4. Important book-derived concepts

1. **A model is an abstraction, always less complex than the system** (p.25). Building it is the least
   formalised part of the work (p.26).
2. **Analytical models fail on non-linearity, memory, non-intuitive influences, time and causal
   dependencies, uncertainty** (p.28). A simulation model is always executable: it yields a trajectory of
   state changes (p.29).
3. **Queuing formulas are conditional.** `M/M/1`, `M/G/1` (Pollaczek-Khinchine) and `M/M/K` exist;
   `M/G/K` does not; anything more complicated has no analytic solution (p.30-32). Utilisation and
   Little's law are distribution-free; waiting times are not.
4. **The three methods are distinguished by what the modeller knows**, not by the industry: process
   (entities competing for resources, p.45), agents (individual behaviours whose aggregate emerges,
   p.49-50), stocks and feedback (p.38).
5. **A virtual entity is a paradigm smell** (p.47).
6. **Feedback from system state back into behaviour invalidates open-loop models** (p.38, counterman).
7. **Workarounds are the symptom of the wrong language or abstraction level** (p.6, Occam's razor).
8. **Agent-based modelling is not cellular automata and not clock ticks** (p.54); most good agent models
   are asynchronous.
9. **Stochastic models need run length and/or replications before output means anything** (p.46).
10. **The seven standard outputs of a discrete-event model** (p.46): utilisation, time in system, waiting
    times, queue lengths, throughput, bottlenecks, cost.

## 5. Practical AnyLogic implementation lessons

Carried over and cross-checked against the repository, not from the book (the book describes AnyLogic 6, and
no AnyLogic 6 XML is used anywhere here):

- `catalog/STRUCTURE.md` is the only schema authority; the book's screenshots are AnyLogic 6.
- `Service` does not exist in this library: `Seize -> Delay -> Release`.
- `SelectOutput` has no donor: hand-authored in `generated/Supermarket/`, and since gate G1 (2026-12-03)
  `Verified in AnyLogic` for those two instances.
- Two confirmed defects produced two permanent rules: exact `<Parameters>` list, and `choiceIsVolatile` for
  state-reading or random conditions.
- The PLE cap of 50 000 dynamic agents is an edition limit, not a model defect.

## 6. Findings from the four reference projects

See `REFERENCE_PROJECT_FINDINGS.md` for the full tables. Summary: `smallfactory` = minimal process path,
`JOB SHOP` = multi-station with resources and transport, `Airoport` = pedestrian library, `market`/`WOM` =
agent populations driven by statecharts. 19 block classes, 10 declarations, all connector references
resolve. The library lacks every branching, batching, scheduling, failure and time-measurement block.

## 7. Reusable implementation recipes created

`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md`, 13 patterns: P1 single-path process with a resource, P2 conveyor
flow, P3 job shop, P4 pedestrian flow, P5 pedestrian branching, P6 `SelectOutput` routing (`Unverified`),
P7 model parameters, P8 agent population, P9 statechart behaviour (structure only), P10 experiment
configuration, P11 block cloning, P12 entity timestamps without `TimeMeasure*`, P13 blocked plan.

Each states use case, required blocks, configuration, connections, code, evidence, status, and failure
modes. Nothing in it is a fabricated structure: every markup claim traces to `catalog/STRUCTURE.md`.

## 8. Validation rules created

- `MODELING_RULES.md` - 40 rules in 9 groups, each with an explicit source label.
- `MODEL_DESIGN_CHECKLIST.md` - 6 groups, run before writing a specification.
- `MODEL_VALIDATION_CHECKLIST.md` - 6 levels ordered by cost, from "nothing has been run" to "a result",
  plus the two gates this repository owns (G1 passed 2026-12-03, G2 open).
- `verification_validation.md` - why each level proves what it proves, and the defect-to-gate table.

## 9. Important topics not covered or not verified

**Not covered (book pages exist, not read):** ch.3 in depth (agent API), ch.4 (the complete agent
walk-through and the optimiser), ch.5 (system dynamics), ch.6 (multi-method), ch.7 (statechart semantics),
ch.8 (discrete events - the highest-value gap), ch.9 (rail library), ch.10 (Java), ch.11 (external data),
ch.12-14 (presentation, controls, 3D), ch.15 (randomness), ch.16 (model time and calendar).

**Not verified in AnyLogic 8.9.10 by this task:** anything about runtime behaviour. This task ran no model.
Gate G1 has since been closed by a run (2026-12-03, separately from this study) and gate G2 is still open,
so the supermarket's *performance* stays unverified while its routing is now `Observed`.

**Open questions surfaced but not settled:**

1. `exponential(...)` - rate or mean? The supermarket specification's correctness depends on the answer
   (`randomness_and_statistics.md` section 5).
2. Whether a genuine `SelectOutput` `.alp` would let the app validator pass on the supermarket
   (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P6).
3. Whether `StatechartElement` can express composite or history states - no donor here has one.
4. Whether action hooks (`onEnter`, `onExit`) can be generated from the library declaration alone - no
   template configures one.

## 10. Recommendations for the generator

Ordered by value per unit of risk. None of these is implemented, and none should be started without the
user's approval.

1. **Add one genuine `.alp` containing `SelectOutput` (plus `Split`, `Combine`, `Schedule`, `Failure`,
   `TimeMeasureStart`/`End`) to `templates/`, then re-run the inventory.** That converts the single largest
   capability gap from hand-authored-and-unverified to cloneable-and-verified, unblocks `TelaioTech_ASIS`,
   and lets `python -m app validate` pass on the supermarket. Cost: one AnyLogic session by the user. Value:
   highest on this list.
2. **Make `catalog/` and the app validator agree about classes that exist only in `generated/`.** Today two
   gates disagree on the supermarket and both are "right" (spec D3). Either the validator should accept a
   hand-authored class carrying a valid library declaration, or it should report a distinct status instead
   of a failure.
3. **Add a `--allow-unverified-blocks` mode to the planner** that emits a blocked-but-generation-ready plan
   for a class without a donor, with the library declaration resolved, instead of exit 2 with no path
   forward.
4. **Resolve the parity test** (54 of 55): regenerate the golden `generated/telaiotech_asis/PLAN.md` or widen
   the allowance to ignore the absolute-path line. It is a decision, not a bug fix - but a suite that can
   never be green trains sessions to ignore red.
5. **Encode the two new hard rules as gates**: exact `<Parameters>` set per class (already gated for
   `SelectOutput` in `tools/build_supermarket.py`) generalised to every block, and `choiceIsVolatile` on any
   condition containing `uniform(`, `queue`, `.size()` or a resource enquiry.
6. **State the model time unit in `GENERATED.md` and refuse to build when the spec's unit differs from the
   donor's `<ModelTimeUnit>`** without an explicit conversion parameter. Cheapest way to kill the
   hours-vs-minutes defect class (`ANYLOGIC_KNOWLEDGE.md` section 10 row 1).

## 11. Token consumption

Approximately 68 k tokens: ~32 k reading scanned book pages as images (26 pages at 1.2-1.5 k each), ~18 k
reading the five knowledge-pack files plus `catalog/STRUCTURE.md` and `README.md`, ~18 k writing the files in
`knowledge/`. `STUDY_PROGRESS.md` section 4 has the breakdown. Because the book has no text layer, a full
read would cost roughly 800 k tokens; that is why the plan reads targeted page ranges only.

## 12. Recommended next steps

1. **DONE 2026-12-03** - the probe was run: 81 of 299 agents (27.1 %) reached `leftBranch` and no exception
   was raised. Gate G1 passed, so the claim this knowledge base used to hedge is now `Observed`.
2. **SETTLED from documentation, 2026-12-03** - no run was needed: manual p.50 states the rate convention and
   `MODELING_RULES.md` 6.5 records it as `Manual-derived`. A run with `exponential(0.5)` would still promote
   the convention to `Verified in AnyLogic`, but no model depends on that step.
3. **Next study session:** book ch.8 (p.321-339), then ch.15.3 (p.583-588), then ch.7 (p.287-320) - in that
   order, because that is the order in which the answers change code.
4. **Cheaper route for implementation questions:** read the matching phase of
   `templates/anylogic-in-3-days.pdf` and compare it with the actual template. It has a text layer and it is
   AnyLogic 8.
5. **Only after 1-3:** recommendation 10.1, which needs a user-authored donor `.alp`.

## Status of this knowledge base

`Verified from templates` for everything structural, `Book-derived` for principles with pages cited,
`Unverified` for anything that would require a run. It contains no invented XML, no invented page numbers,
and no claim that a generated model works.
