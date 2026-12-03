# knowledge/ - AnyLogic engineering knowledge base

Built from three sources, in this order of authority:

| Source | What it is | How it is cited here |
|---|---|---|
| `templates/` + `catalog/` | the six real AnyLogic projects and the schema regenerated from them | `catalog/STRUCTURE.md` section N |
| `anylogic-in-3-days.pdf` (in `templates/`) | *AnyLogic 8 in Three Days*, 5th ed. 2018, 251 pages, **has a text layer** | `manual p.N` |
| `The_Big_Book_of_Simulation_Modeling...pdf` (repo root) | Borshchev, *The Big Book of Simulation Modeling*, AnyLogic 6, 614 pages, **scanned, no text layer** | `book p.N` |

Every claim carries one status label, the same vocabulary `CLINE_RULES.md` section 9 uses:

- `Verified in AnyLogic` - observed in AnyLogic 8.9.10 on this machine.
- `Verified from the library declaration` - read out of `ProcessModelingLibrary.jar -> library.xml`.
- `Verified from templates` - read out of a real `.alp` in `templates/`, or out of `catalog/` which is
  regenerated from them.
- `Verified from generated Java` - read out of the Java AnyLogic itself generated for a project
  (`C:\Users\<user>\.AnyLogicPLE\Workspace8.8\<model>.alp_BUILD\src.generated\`). It shows what the
  engine is told at start-up; it cannot show what the clock did afterwards.
- `Book-derived` - stated in the textbook (page cited). It is a *principle*, not an AnyLogic 8 fact.
- `Manual-derived` - stated in the AnyLogic 8 manual shipped in `templates/` (page cited).
- `Observed` - a run happened, but not under controlled conditions.
- `Inferred` - reasoning from the above, not tested.
- `Unverified` - plausible, nothing checked it.

A `Book-derived` statement about AnyLogic 6 widgets is **not** evidence about AnyLogic 8.9.10 XML.
Section 6 of the task brief exists because of that gap; this base keeps the columns separate.

## Files

Core modeling knowledge:

- `simulation_fundamentals.md` - what a model is, analytical vs simulation, queuing limits
- `conceptual_modeling.md` - abstraction level, what becomes an entity/resource/agent
- `discrete_event_modeling.md` - the process paradigm, pull protocol, why blocks are connected
- `agent_based_modeling.md` - agents, populations, emergence, when ABM is the wrong tool
- `statecharts_and_agent_behavior.md` - states, transitions, triggers, guards
- `system_dynamics.md` - stocks, flows, feedback loops, and why this repo has no SD template
- `multimethod_modeling.md` - combining methods inside one model

Practical engineering knowledge:

- `queues_resources_routing.md` - waiting populations, resources, routing, the SelectOutput defects
- `randomness_and_statistics.md` - distributions, seeds, replications, warm-up
- `verification_validation.md` - static gates vs. real AnyLogic runs
- `experimentation_and_kpis.md` - experiments, KPI definitions, benchmark direction
- `animation_and_visualization.md` - presentation, charts, 3D
- `data_exchange_and_integration.md` - CSV/Excel/DB, missing assets

Reusable implementation library:

- `ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md` - **read this first**: the session procedure, the four hard
  truths (Cline cannot compile or run; a generated file is not a working model), the read order, the
  9-step loop, the evidence rules, the generator contract, and where each kind of discovery belongs
- `PML_BLOCK_REFERENCE.md` - the serialized facts per block class: parameter order, ports, value
  encodings, generic-substitute counts, defaults, and which classes still have no instance here
- `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` - the patterns the generator can actually build (P1-P18)
- `troubleshooting.md` - every failure this repository has actually met: build, runtime, **silent
  wrongness**, and tooling, each with console text, cause, fix and gate
- `MODEL_DESIGN_CHECKLIST.md`
- `MODEL_VALIDATION_CHECKLIST.md` - levels 0-5, including **level 2.5**, the arithmetic checks that
  catch a physically wrong model before it reaches the IDE
- `MODELING_RULES.md`
- `PROJECT_LOG.md` - the dated, append-only record of what was built, run and corrected, with the
  console output; project-specific detail lives here and not in the guidance above

Donor acquisition and stage 2A findings (2026-12-03). These four are **not** derived from the three
sources above: they record a decision, a measurement, a register and a correction, each with its
own evidence label:

- `DONOR_ACQUISITION_GUIDE.md` - the single AnyLogic project to build by hand so that `Schedule`,
  `Service`, `Downtime`, `SelectOutput` and `Event` stop being classes with no donor
- `SHIFT_AWARE_PROCESSING.md` - what AnyLogic really does to a running operation when the shift
  ends, and the three settings that turn suspension on
- `TELAIOTECH_ASSUMPTIONS_A1_A13.md` - the assignment's own requirements kept separate from 13
  modelling assumptions, with A4 and A10 costed in full
- corrections to `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` (P10, P12), `experimentation_and_kpis.md`
  and `randomness_and_statistics.md`: `StopOption` has two nodes, hooks are configured in two
  templates, and the missing classes are missing from `templates/`, not from the library

Documentation and progress:

- `REFERENCE_PROJECT_FINDINGS.md` - what the six templates actually contain
- `BOOK_STUDY_REPORT.md` - what was studied, what was not, what to do next
- `STUDY_PROGRESS.md` - resumable reading plan, page by page

## How a future session should use this

1. `ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md` - the procedure, and the list of what Cline cannot do.
2. `MODELING_RULES.md` and `MODEL_DESIGN_CHECKLIST.md` before writing a spec.
3. `PML_BLOCK_REFERENCE.md` to find out whether the block the spec needs has a real instance here.
4. `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` before writing generator code.
5. `catalog/STRUCTURE.md` for the schema; this base does not restate it.
6. `troubleshooting.md` before diagnosing anything: search it for the exact console text.
7. `MODEL_VALIDATION_CHECKLIST.md` before claiming anything works - levels 1 and 2 are structure,
   level 2.5 is physics arithmetic, level 3-5 need the user's IDE.
8. `PROJECT_LOG.md` to learn the current state and which questions are still open.

## Status of this base, 2026-12-03

| Claim | Level reached |
|---|---|
| PML block serializations in `PML_BLOCK_REFERENCE.md` | `Verified in AnyLogic` for 12 classes (compiled + two 8 760 h runs) |
| Shift suspension (`SHIFT_AWARE_PROCESSING.md`) | `Verified in AnyLogic` for the mechanism; one sub-question open (gate G5) |
| Fork/join, `Downtime`, `Schedule`, `Event` | `Verified in AnyLogic` |
| Supermarket routing (`SelectOutput`) | `Verified in AnyLogic` (gate G1); statistical gate G2 open |
| A production model that matches its analytical benchmark | **not yet** - `TelaioTech_ASIS.alp` runs and is structurally sound, throughput 166 against 184, lead-time KPI defective |
| `Hold`, `Wait`, `TimeMeasure*`, `Batch`, `Match`, `Assembler`, parameter-variation experiments, system dynamics | `Unverified` - no instance in this repository |

This directory is documentation only. Nothing in `app/`, `scripts/`, `tools/`, `templates/`,
`catalog/` or `generated/` reads it, and nothing here may be used to justify inventing `.alp` XML.
