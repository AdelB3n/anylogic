# System dynamics

Low priority for this repository: there is **no system-dynamics template** and the generator does not
build SD models. Kept because the paradigm-choice rules depend on knowing what SD is for, and because
`Book-derived` reasoning about feedback loops applies to process models too.

## 1. The method

`Book-derived` (book p.38): system dynamics is a method created in the mid-1950s by MIT professor Jay
Forrester, whose background was science and engineering. Forrester's idea was to use the laws of
physics, in particular the laws of electrical circuits, to describe and investigate the dynamics of
economic and later social systems.

`Book-derived` (book p.38), the four precepts as printed:

- Take an **endogenous** point of view: model the system as a causally closed structure that itself
  defines its behaviour.
- Discover the **feedback loops** (circular causality). Feedback loops are the heart of system
  dynamics.
- Identify **stocks** (accumulations) and the flows that affect them. Stocks are the memory of the
  system, and sources of disequilibrium.
- See things from a certain perspective: consider individual events and decisions as "surface
  phenomena that ride on an underlying tide of system structure and behavior"; take a continuous view
  where events and decisions are blurred.

## 2. The counterman example (why this matters outside SD)

`Book-derived` (book p.38): a shop with a counterman. The more people arrive per hour, the longer the
queue grows. A discrete-event model will give queue length as a function of arrival rate and service
time. But in a real shop, **as the queue grows longer some clients decide not to join it and leave, and
others leave after waiting longer than they expected - the queue length feeds back to inhibit the rate
of queue growth.** The "straightforward" model, which the SD community calls open-loop, "will not be
valid unless it addresses these circular causal dependencies", and one of the key advantages of SD is
that such loops are easy to identify and include.

**How this repository handles it** (`Engineering recommendation`): a balking/reneging rule is
expressible in the process paradigm without SD - a `SelectOutput` whose condition reads queue length and
sends some arrivals to a `Sink` - but it must be in the specification, and it needs
`choiceIsVolatile = true` (`discrete_event_modeling.md` section 6). The supermarket model does **not**
implement balking, and its benchmark does not assume any. If a specification ever asks for it, that is a
new capability, not a parameter.

## 3. Abstraction level

`Book-derived` (book p.45): the language of SD is simple, "if not primitive", and thinking in its terms
and at its level of abstraction is a real art. SD models are "inevitably full of notions that do not
have direct material or measurable equivalents in the real world - for example, morale, awareness,
knowledge, and the impact of advertising". Choosing those notions and drawing the feedback structures
is not as straightforward as designing a process flowchart or an agent behaviour.

`Book-derived` (book p.45): individual events - hiring someone, leaving a job, recovery from a disease
- are not considered as events; they are aggregated in flows.

`Book-derived` (book p.47): in contrast, discrete-event modeling keeps each object as an entity or
resource unit and drops SD's "perfect mix" assumption.

## 4. Evidence available in this repository

- `Verified from templates` (`catalog/STRUCTURE.md` section 1): none of the six templates is
  system-dynamics. There is no stock, flow, or dependency-link markup anywhere in `templates/`.
- `Book-derived` (book p.195-239, chapter 5) and `Manual-derived` (manual p.101-131, SEIR model) are
  the study material if SD generation is ever requested. **Neither has been studied for this base**
  (`STUDY_PROGRESS.md`).

**Status: `Unverified` for anything implementation-related.** Do not generate SD markup. Any
specification whose core question is a feedback loop rather than a flow of individual entities is
currently **out of scope** and must produce a blocked plan, not a hand-written stock-and-flow diagram.

## Related

- `conceptual_modeling.md` section 3 - the feedback-loop question at design time
- `multimethod_modeling.md` - SD inside an agent or alongside a process flow