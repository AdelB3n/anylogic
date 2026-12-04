# Project log - AnyLogicAI

Append-only. Newest entry last. Do not rewrite history: correct a mistake with a new dated entry that
says which earlier line it supersedes.

Purpose: keep the **project-specific** record out of the general guidance. `knowledge/*.md` says what is
true about AnyLogic; this file says what happened, when, with which file and which console output.

Evidence labels are `knowledge/README.md`'s. Console text is quoted verbatim where it exists.

**Scope note.** Entries before 2026-12-03 were kept in
`anylogic_cline_knowledge_pack/anylogic_cline_knowledge/PROJECT_LOG.md`, which remains the full text of
stage 1 and stage 2A/2B. They are summarised in section 1 below so that one file answers "what has been
done"; the pack stays the archive rather than being duplicated here.

---

## 1. History before this file (2026-12-02 and earlier, summarised)

| Date | Event | Where the detail lives |
|---|---|---|
| 2026-12-02 | Six reference projects inventoried (`Airoport`, `JOB SHOP`, `market`, `smallfactory`, `WOM`, `agent_based`); `catalog/` generated from them | pack log; `catalog/STRUCTURE.md` |
| 2026-12-02 | `ProductionLine` generated from `JOB SHOP`: five `Duplicate name` errors, an unresolved `SourceDeliveryTrucks`, a blocked `Source.out` at run time, then the PLE 50 000-agent cap | pack log; `troubleshooting.md` T3, R3, R5 |
| 2026-12-02 | `Supermarket` generated: routing collapsed to lane 1 (99 % / 0 % / 0 %) | `troubleshooting.md` R2 |
| 2026-12-03 | Defects 3 and 4 found and fixed (`PlainVariable` in `<Parameters>`; non-volatile routing condition). Gate **G1 passed**: 81 of 299 agents, 27.1 %, no exception | `generated/Supermarket/VALIDATION.md` |
| 2026-12-03 | `templates/PmlDonor1/PmlDonor1.alp` created in the IDE, compiled, saved - and found to contain **zero elements**. Three suspension questions therefore stayed open | `troubleshooting.md` T4; `DONOR_ACQUISITION_GUIDE.md` s.15 |
| 2026-12-03 | `StopOption` settled `Verified from generated Java`: the `Experiments/SimulationExperiment` node governs a `Simulation` run | cookbook P10 |
| 2026-12-03 | `exponential(x)` established as **rate**, mean `1/x` | `MODELING_RULES.md` 6.5-6.7 |
| 2026-12-03 | Knowledge base built: `knowledge/` (17 files), `SHIFT_AWARE_PROCESSING.md`, `TELAIOTECH_ASSUMPTIONS_A1_A13.md`, `DONOR_ACQUISITION_GUIDE.md` | `knowledge/README.md` |

The `Cline resource issue` entry from stage 1 is now a rule rather than an anecdote: one agent, one
heavy command at a time (`.clinerules` section 8).

---

## 2026-12-03 - TelaioTech AS-IS: built, compiled, run, diagnosed, repaired, run again

The first model in this repository that is a real production case rather than a generator test, and the
first that went through the full loop **build -> compile -> run -> read the console -> repair -> run
again**. Everything below is in `..\TelaioTech_Assignment\New Model\TelaiotechProject\`.

### 2.1 Build

`tools/build_telaiotech.py` writes `TelaioTech_ASIS.alp` from
`..\TelaioTech_Assignment\04_AnyLogic\AnyLogic_model_specification.md`, using
`templates/PmlDonor1/PmlDonor1.alp` as the donor for the blocks it contains and composing the rest from
`library.xml`. Content: 1 `Source`, 17 `Service`, 8 `SelectOutput`, 1 `Split`, 1 `Combine`, 1 `Sink`,
12 `ResourcePool`, 2 `Downtime`, 1 `Schedule`, 1 `Event`, 37 connectors, time unit **hours**.

The companion notes for that model - what was built, the three compile rounds, the two runs and what is
still unproven - are `..\TelaioTech_Assignment\04_AnyLogic\TELAIOTECH_ASIS_IMPLEMENTATION.md`, outside
this repository. It is the file every `TELAIOTECH_ASIS_IMPLEMENTATION.md` reference in `knowledge/`
points at.

Three compile rounds, each followed by a permanent gate:

| Round | Console | Cause | Gate added |
|---|---|---|---|
| 1 | `Missing dependency: com.anylogic.libraries.processmodeling` + three unresolved identifiers | the skeleton declared only `markup_descriptors`, so no PML field is generated | every block's library package must appear in `RequiredLibraryReference` |
| 2 | `The left-hand side of an assignment must be a variable`, `invalid AssignmentOperator` (two blocks) | a boolean expression in `onDowntimeTriggered`, which is an **action** | every `on*` parameter must be a statement list |
| 3 | clean | - | - |

Full detail: `TELAIOTECH_ASIS_IMPLEMENTATION.md` sections 4.1 and 4.2; catalogue entries
`troubleshooting.md` T1 and T2.

### 2.2 Run A - it runs, and it is wrong

E1, seed 12 345, t = 8 760 h, no exception, 43 blocks alive. Final probe:

```
released=402 shipped=232 wip=170       throughput 232/year against a 184 benchmark
leadTime mean=1982.8 h = 82.61 calendar days
util% planning=99.3 warehouse=89.2 machining=29.6 booth=97.4
util% preassembly=98.8 assembly=31.3 electrical=66.5 software=41.0 test=62.0
booth: failures=6 maintenances=226 cycles=238
queue: planning=32 warehouse=3 machining=2 booth=72 preassembly=69 assembly=0 electrical=2 test=0
```

Settled by this run: `Split`/`Combine` work (the fork fed both branches and the join released every
order), so the `--sequential` fallback is unnecessary, and every counter and hook fires.

Exposed by this run: throughput +26 %, `electrical` at 66.5 % with a queue flat at 2 although its
declared load is 125 %, `machining` at 29.6 % against 60 %, WIP 170 and rising against a benchmark of 102.

### 2.3 Diagnosis

One parameter pair explained all four deviations. Only `painting` had been built with
`suspendResumeEntities = true` + a preemption policy; the other 13 Services ran their delays past the
shift end and charged the workforce only the on-shift fraction. The distortion is proportional to
`delay / shift-block length`, which is why the ordering of the errors matched the ordering of the delays
(`SHIFT_AWARE_PROCESSING.md` 8.1). Arithmetic: `troubleshooting.md` S1.

### 2.4 Repair and Run B

`build_service()` now emits the pair on all 17 Services; `validate()` fails the build if either is
missing. Regenerated file: 324 776 B, `--check` PASS, the pair present 17/17, `PP_NO_PREEMPTION` absent.
Run B, same seed and horizon, nothing else changed:

```
released=411 shipped=166 wip=245       throughput 166/year
leadTime mean=2887.6 h = 120.32 calendar days
util% planning=99.2 warehouse=98.5 machining=36.6 booth=95.5
util% preassembly=89.2 assembly=77.2 electrical=93.3 software=34.1 test=85.0
booth: failures=6 maintenances=225 cycles=237
queue: planning=46 warehouse=35 machining=0 booth=14 preassembly=9 assembly=0 electrical=49 test=0
```

Verdict: **the mechanism is confirmed** - the constraint became visible, saturated, with a monotonically
growing queue (gate **G4** closed). The model is **not** numerically validated: throughput 166 against 184
(-9.8 %, outside the +-5 % gate), WIP unbounded, and the lead-time KPI fails Little's law (245 against
54.7), which is a defect of the instrumentation, not of the physics.

### 2.5 Open after this entry

| Item | Note |
|---|---|
| lead-time timestamps per entity instead of a shared deque | `troubleshooting.md` S4; needed before any lead-time figure is quoted |
| the 166 vs 184 throughput gap | `SHIFT_AWARE_PROCESSING.md` 8.3 predicts about 171 at 93.3 % utilisation; the rest needs the year-end cut and the rework share checked, and this is one replication |
| whether a resume keeps its remaining time | gate **G5**, one 12-hour operation, four log lines |
| 10 replications, sessions E2-E4 | `.clinerules` 4.6/6, gate **G2** |
| `TelaioTech_FUTURE.alp` | needs `Hold`/`Wait`, which have no donor (`PML_BLOCK_REFERENCE.md` s.6) |
| `painter` pool declared but never seized | stated deviation, `TELAIOTECH_ASIS_IMPLEMENTATION.md` s.5, not hidden |

### 2.6 What this session added to the permanent base

- `troubleshooting.md` - new file: 5 build-time, 5 runtime, 7 semantic, 4 tooling entries + a diagnostic
  order.
- `PML_BLOCK_REFERENCE.md` - new file: serialized facts for 12 block classes, 7 of which had no instance
  anywhere in this repository before this model.
- `SHIFT_AWARE_PROCESSING.md` - sections 8 and 9 added; three "unverified" rows closed.
- `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` - P15 (shift-aware Service), P16 (fork/join), P17 (`Downtime`),
  P18 (probe and KPI instrumentation); the "does not cover" list corrected.
- `MODELING_RULES.md` - 3.1 corrected (`Service` **is** in the library), 3.6-3.8, 4.8-4.10 and 8.7-8.9
  added.
- `MODEL_VALIDATION_CHECKLIST.md` - level 2.5 added; gates G3 and G4 closed, G5 opened.
- `experimentation_and_kpis.md` - section 6, warm-up quantified on this model.
- `DONOR_ACQUISITION_GUIDE.md` - status banner: the donor now exists, and what is still missing.
- `ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md` - new file, the operating procedure.

Kept as evidence and **not** to be deleted: `TelaioTech_ASIS.alp.bak` (322 440 B) is the build that
produced run A; without it the before/after table cannot be reproduced.

### 2.7 Corrections issued in this entry

| Earlier statement | Correct statement | Where it was wrong |
|---|---|---|
| "`Split` has 3, `Combine` 2 generic substitutes" | `Split` **2**, `Combine` **3** - read from the working file | `TELAIOTECH_ASIS_IMPLEMENTATION.md` s.4 |
| "`Service` is not in this library" | `Service` is in PML 8.0.5 and is now `Verified in AnyLogic` | `MODELING_RULES.md` 3.1, cookbook P1 |
| "the 232-vs-184 gap should disappear after the repair" | it narrowed to 166 vs 184; the residual is the utilisation gap plus the rework share, and the forecast of 175-193 was computed at 100 % utilisation and 44 h/machine | `TELAIOTECH_ASIS_IMPLEMENTATION.md` s.4.3 |
| "warm-up is a footnote" | the cumulative mean landed inside the benchmark band while the model was 26 % wrong | `experimentation_and_kpis.md` s.6 |

---

## 2026-12-04 - knowledge base pushed; the substitute table re-measured and corrected

### 3.1 The push

`github.com/AdelB3n/anylogic` had moved on without this clone: `master` carried one commit this
repository did not (`3104b43 Add files via upload`), so `git push` was rejected as non-fast-forward and
needed `fetch` + `rebase` first. The knowledge base then went out as `cf9dd37` + `0e095d4`, and the
remote `master` is `0e095d40a044d3e3fb690982ce24ff9d29b5d1ab`.

### 3.2 Two playbooks, one filename

The upload is a **different document** from the one in `knowledge/`: 444 lines of generic workflow plus a
copy/paste master prompt, against 218 lines of repository-specific procedure. Neither is a stale copy of
the other, but two files with one name at two paths is the ambiguity this base exists to prevent. Both
now start with a pointer to the other; `.clinerules` item 0 and `README.md` continue to make
`knowledge/ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md` the one that governs work here.

### 3.3 The substitute table was measured, not assumed

Re-measured by parsing `<EmbeddedObject>` / `<ActiveObjectClass><ClassName>` in every `.alp` in this
repository and in `TelaioTech_ASIS.alp`, which is **outside it**
(`..\TelaioTech_Assignment\New Model\TelaiotechProject\`, 324 776 B, 43 instances, 8 classes).
`Verified from the working project`:

- one `<GenericParameterSubstitute>` wrapper per instance, without exception - 43/43 in TelaioTech,
  18/18 `JOB SHOP`, 23/23 `Supermarket`, 10/10 `PmlDonor1`;
- the `<GenericParameterSubstituteReference>` count inside it varies: 1 for
  `Service`/`ResourcePool`/`SelectOutput`/`Downtime`/`Seize`, **2** for `Split`, **3** for `Combine`;
- the `ItemName` is per project, not per library: `JOB SHOP`'s three `ResourcePool`s carry four distinct
  identities (`1412336243135`, `1684858435622`, `1684864418077`, `1684937960944`).

So the old column heading ("entries in `<GenericParameterSubstitute>`") named the wrong quantity, and
the `Service` value of **1** is confirmed on 17 of 17 instances. `Seize` is no longer "not measured":
`JOB SHOP` has `seizeCNC` (Id `1684938191676`, `ItemName 1412336243147`).

### 3.4 What this cost, and the rule it earns

A grep for a class name is not a measurement: `<ClassName><![CDATA[Service]]></ClassName>` occurs **76**
times in a file with 17 `Service` blocks, because it appears in each block definition, in each substitute
reference and in each connector that touches the block. Recorded in `PML_BLOCK_REFERENCE.md` s.1.

Unchanged and still open: **G5** (is remaining processing time preserved across a suspension?), the
lead-time instrumentation (`tools/build_telaiotech.py` 570-574 shares one FIFO queue between release and
exit, which is why WIP and Little's law disagree by 4.5x), and the `planning`/`warehouse` saturation that
may be the real throughput ceiling below 184.


