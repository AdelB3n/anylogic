# Verification and validation

The textbook has **no dedicated V&V chapter** - the index of chapters (book p.9-18) contains none, and
verification is treated as part of model building (it is one of the stated uses of animation,
`Manual-derived` manual p.11). So this file is mostly repository doctrine, which is stricter than
anything the book says.

## 1. The four levels of proof

| Level | What it establishes | How it is done here | What it cannot say |
|---|---|---|---|
| 1. Structural | the file is well-formed, ids/names/ports/references are consistent | `scripts/AlpEdit.ps1 -Command Test` (6 gates), `python -m app validate` (10 gates), `python tools/build_supermarket.py --check` (19 gates) | says nothing about behaviour |
| 2. Load | AnyLogic parses and builds the project | open it in the IDE and press Build | says nothing about correctness |
| 3. Behaviour | the run executes and looks plausible | one run with a recorded seed | says nothing about a mean |
| 4. Statistical | a number is a result | `>= 10` replications (`.clinerules` 4.6/6) | says nothing outside the tested parameter range |

`CLINE_RULES.md` section 8 states the rule that matters: **"Never describe static validation as proof of
successful compilation."** And `ANYLOGIC_KNOWLEDGE.md` section 7: "A visually correct process diagram is
not sufficient. Build and runtime behavior must be checked."

## 2. Level 1 gates that already exist

`Verified from templates` (`catalog/STRUCTURE.md` section 14), implemented by `AlpEdit.ps1 -Command Test`:

| Gate | Rule |
|---|---|
| Well formed | the saved file re-parses as XML |
| Unique ids | no `<Id>` appears twice anywhere in the workspace |
| Unique block names | block names are unique per class (connectors resolve by name) |
| References resolve | every connector `ItemName` exists as a block in that class |
| Ports legal | every connector port appears in the vocabulary of its block class |
| Experiment target | `ActiveObjectClassId` matches a real class id |

`Verified in AnyLogic` / repository note: the app validator and `tools/build_supermarket.py` disagree on
the supermarket by design - `python -m app validate --alp generated\Supermarket\Supermarket.alp` exits 1
with `[FAIL] block classes known: Main/routeLane -> SelectOutput` because `catalog/` has no
`SelectOutput`, while `tools/build_supermarket.py --check` reports `19/19 gates passed`. Neither is wrong;
they test different inventories. Recorded as specification D3 in `specifications/supermarket.md`.

**Rule** (`Engineering recommendation`): when two gates disagree, the correct action is to name which
inventory each uses and record it, never to silence one of them.

## 3. What failure looked like, and the permanent gate it produced

Each entry is a real defect in `generated/Supermarket/`, and each now has a gate that fails the build if
the defect returns. This is the mechanism the task brief calls "convert a defect into a gate".

| Defect | Symptom | Gate now standing |
|---|---|---|
| 1. Duplicate connector names | AnyLogic reported five `Duplicate name` errors | unique block names |
| 2. Unresolved model reference | `SourceDeliveryTrucks cannot be resolved` | references resolve |
| 3. `PlainVariable` in `<Parameters>` | every customer took `outT`; utility 99 % / 0 % / 0 % | parameter list equals the class's `Parameter` set, in order |
| 4. Non-volatile routing condition | run aborted with "choice for agent 4 changed before the agent transmission" | `choiceIsVolatile = true` and `conditionIsProbabilistic = false` on every state-reading or random routing condition |
| 5. Agent could not leave `Source.out` | runtime port block | downstream capacity and protocol inspection (no automatic gate - manual check) |

`ANYLOGIC_KNOWLEDGE.md` section 7 and `VALIDATED_PATTERNS.md` section D carry the same list; this table is
the gate-oriented view.

## 4. Instrumentation that makes a run checkable

`Book-derived` (book p.47): statistics are collected at the blocks **and** by the entities; each entity
measures its time in the system with a timestamp at entry compared with the current time at exit.

`Engineering recommendation`: a model whose KPIs cannot be recomputed from the recorded event data is
unverifiable. Before believing a displayed statistic, be able to answer "which population is being
averaged, over which time window, and with what reset".

## 5. The manual gates this repository cannot close by itself

- **G1** - **closed and passed, 2026-12-03**: open `generated\Supermarket\probe\SelectOutputProbe.alp` in
  AnyLogic 8.9, press Run. The run put 81 of 299 agents in `leftBranch` (27.1 %, the expression asks 25 %)
  and raised no exception, so the `condition` binding and `choiceIsVolatile` are both applied. `SelectOutput`
  is `Verified in AnyLogic` **for the two supermarket instances**; the class still has no donor in
  `templates/`, so a new instance is only as good as its own bytes until it is run.
- **G2** - **open**: the five recorded seeds plus five more against the benchmark's upper bounds. Seed
  `12345` has been run (sink counts 84 / 78 / 65, no abort); `Wq`, `Lq` and utilisation were not read.

The routing behaviour is now `Observed` rather than inferred. No statement about the build's
*performance* - waiting time, queue length, utilisation - may be made until G2 passes.

## 6. Verification of a *conceptual* model (before any code)

`Engineering recommendation`, from `MODEL_DESIGN_CHECKLIST.md`:

1. Agent conservation: every agent created is either still in the system or has left through a sink. A
   generated model with a `Source` and fewer `Sink` arrivals than departures is broken.
2. Every block is reachable and every output port has a destination (or is deliberately unused).
3. Every routing condition is total - for every reachable state it returns a value for exactly one
   branch.
4. Every resource acquired is released on every path, including the "customer gives up" path.
5. The time unit of the experiment equals the time unit the parameters were expressed in.

## Related

- `MODEL_VALIDATION_CHECKLIST.md` - the executable checklist
- `queues_resources_routing.md` - defect 3 and 4 in full
- `ANYLOGIC_KNOWLEDGE.md` sections 7-8 - the authoritative record