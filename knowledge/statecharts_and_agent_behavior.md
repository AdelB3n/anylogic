# Statecharts and agent behavior

Scope note, stated up front: **book chapter 7 (p.287-320) has not been studied for this base**
(`STUDY_PROGRESS.md`). What follows is (a) the chapter's real structure from its contents page, (b) the
one book statement about statecharts encountered in chapter 2, and (c) what the repository's templates
actually contain. Nothing here is an invented AnyLogic 8 behaviour rule.

## 1. Why it matters to a process-model repository

`Book-derived` (book p.50): **"Frequently, the agent has a notion of state, and its actions and
reactions depend on its state. In such cases, behavior is best defined with statecharts."**

`Book-derived` (book p.49): statecharts are listed among the advances from computer science that made
agent-based modelling practical.

`Manual-derived` (manual p.21-100): the `market` model in the AnyLogic 8 manual builds consumer
behaviour with a statechart, phase by phase.

## 2. The chapter's structure (from its contents page, book p.12-13)

| Section | Pages |
|---|---|
| 7.1 What is a statechart? (laptop on a battery) | 287 |
| How statecharts differ from action charts and flowcharts | 288 |
| 7.2 Drawing statecharts: simple states, transitions, entry point, composite states, history state, final state | 289-294 |
| 7.3 State transitions: triggers, guards, actions | 294 |
| Which transitions are active? - trigger types - timeout expressions - transitions triggered by messages - guards - transitions with branches - internal transitions - order of action execution - synchronous vs asynchronous transitions | 294-304 |
| 7.4 Statechart-related API | 306 |
| 7.5 Viewing and debugging statecharts at run time | 307 |
| 7.6 Statecharts for people's lives and behavior (life phases, adoption and diffusion, disease diffusion, purchase behaviour with two competing products) | 308-311 |
| 7.7 Statecharts for physical objects (generic resource with breakdowns and repairs, delivery truck, aircraft maintenance checks) | 313-314 |
| 7.8 Statecharts for products and projects (product life cycle incl. NPD, pharmaceutical NPD pipeline) | 316-318 |
| 7.9 Statecharts for timing (shop working hours) | 319 |

Two of those examples are directly relevant to work this repository has been asked about and cannot do:
**"generic resource with breakdowns and repairs"** (7.7) is the failure-and-maintenance pattern that
`Failure` blocks would express, and **"statechart for shop working hours"** (7.9) is the shift-schedule
pattern that `Schedule` would express. Both are `Unverified` here: no template contains `Failure` or
`Schedule` (`catalog/STRUCTURE.md` section 13).

## 3. What the templates contain (verified)

`Verified from templates` (`catalog/STRUCTURE.md` section 8):

- There is **no `<Statechart>` tag** in the `.alp` schema of this library. A statechart is a container
  per class:

```
<StatechartElements>
  <StatechartElement><Id>..</Id><Name><![CDATA[PotentialUser]]></Name>...</StatechartElement>
</StatechartElements>
```

- States, transitions and the chart frame are **all** `StatechartElement` entries, distinguished by
  their inner structure, and they are referenced through `<StatechartReference>`.
- In `market` and `WOM` these are the only mechanism used to model consumer behaviour.
- `catalog/STRUCTURE.md` section 11 counts exactly **2** `StatechartReference` elements in the whole
  library - one per agent template. There is no third example to generalise from.

**Consequence:** cloning a statechart is technically possible from `market` or `WOM`, but only those two
shapes have ever been observed. A statechart with composite states, history states or message triggers
has no donor here. Writing one from the book's description would be inventing XML, which
`.clinerules` 4 forbids.

## 4. What to verify if statechart generation is ever attempted

`Engineering recommendation`, to be confirmed against book 7.3 and then against AnyLogic:

1. What is the entry point of the chart, and which state is active at `t = 0`?
2. Is every transition's trigger of a type this library demonstrates (timeout vs. rate vs. condition vs.
   message)? Only the simplest was observed.
3. Does the transition have a guard, and can an agent be trapped in a state when the guard is never
   true? (The equivalent process-model failure is an agent stuck in a block with no exit.)
4. Are actions attached to `onEnter` / `onExit` of states or to the transition, and does the order
   matter? (Book 7.3 has an explicit "order of action execution" subsection, p.303.)
5. Does the model need synchronous transitions? Book p.304 discusses synchronous vs asynchronous; this
   is the statechart analogue of the pull-protocol subtlety that produced defect 4 in `SelectOutput`.

Until 1-5 are answered from a real `.alp` and a real run, statechart generation stays `Unverified`.

## Related

- `agent_based_modeling.md` - the paradigm that uses statecharts
- `REFERENCE_PROJECT_FINDINGS.md` - `market` and `WOM` structure
- `STUDY_PROGRESS.md` - chapter 7 is the next reading target after chapter 8