# Playbook - how a Cline session works in this repository

> This file governs work **in this repository**. The generic workflow and the copy/paste master prompt
> for the task itself live at
> [`../ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md`](../ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md); read this one
> first, and prefer this one where they disagree.

Written 2026-12-03, after the first project that went all the way from a written specification to a
model that compiled, ran, was diagnosed and was repaired. Every rule below comes from something that
actually went wrong or actually worked in this repository. Nothing here is a preference.

Read this **before** the first tool call of a session. It takes five minutes and it is the difference
between a session that adds knowledge and one that repeats a mistake that already cost a round trip.

---

## 1. Four hard truths

1. **You cannot compile or run anything.** There is no headless runner on this machine (the generated
   experiment has no `main`, `troubleshooting.md` T5), and `.clinerules` section 8 caps AnyLogic
   instances started by Cline at **0**. Every behavioural fact must come from the user pressing Build
   and Run, or from `src.generated\*.java`, which shows what the engine was *told*, not what it did.
2. **A generated `.alp` is not a working model.** It is a well-formed candidate. In this repository a
   file has already passed every static gate, compiled and run to the horizon while over-reporting
   throughput by 26 % (`troubleshooting.md` S7). Say "structurally valid", never "works".
3. **The console is the only oracle.** Ask for the full text, not a summary: defects 3 and 4 were each
   diagnosed from a single console line, and the entire suspension diagnosis came from reading a series
   of 52 weekly probe blocks rather than the final one.
4. **One agent, one heavy command.** Violating this has already made the machine unusable
   (`.clinerules` 8, 8.1).

## 2. Session start, in this order

| # | Read | Why | Skip if |
|---|---|---|---|
| 1 | `.clinerules` | the binding rules: folders, naming, gates, machine budget | never |
| 2 | this file | the procedure | never |
| 3 | `knowledge/README.md` | the map, and the evidence vocabulary | never |
| 4 | `knowledge/MODELING_RULES.md` + `MODEL_DESIGN_CHECKLIST.md` | what a valid design is | the task is not a model |
| 5 | `knowledge/PML_BLOCK_REFERENCE.md` | does the block I need have an instance here? | never for PML work |
| 6 | `knowledge/ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` | the pattern for the flow shape | never for PML work |
| 7 | `knowledge/troubleshooting.md` | has this exact error already been solved? | never - search it by console text |
| 8 | `knowledge/PROJECT_LOG.md` | what was the last state, what is open | never |
| 9 | `knowledge/SHIFT_AWARE_PROCESSING.md` | **if the model has a calendar** | there is no schedule |
| 10 | `knowledge/MODEL_VALIDATION_CHECKLIST.md` | what must be true before you claim anything | never |

Do **not** rescan `templates/`: read `catalog/*.json` and `catalog/STRUCTURE.md`. Do not trust
`search_codebase` for repository facts - it indexes a different root (`troubleshooting.md` W2); use
`Select-String` on the file.

Check the environment in two cheap commands before designing:

```powershell
Get-ChildItem 'C:\Program Files\AnyLogic 8.9 Personal Learning Edition\plugins' -Filter 'com.anylogic*' |
  Select-Object -ExpandProperty Name          # which libraries and which version
python -m app catalog                          # the catalog is self-consistent
```

## 3. The loop

1. **Restate the question.** One sentence: what does the model have to answer? (`MODELING_RULES.md` 1.1)
   If the answer is "the assignment wants a model", ask what decision it supports.
2. **Find the numbers.** Every parameter, value and source line. Missing numbers become numbered
   assumptions in a register (`knowledge/TELAIOTECH_ASSUMPTIONS_A1_A13.md` is the model to copy), never
   silent defaults.
3. **Compute the analytical answer first.** Capacity per stage, implied utilisation, bottleneck, expected
   throughput ceiling, expected lead time. If the analysis cannot produce a number, the model cannot be
   validated against anything, and that is the finding.
4. **Map to blocks.** For each process step, name the block class, check it has an instance
   (`PML_BLOCK_REFERENCE.md` s.1). No instance and no donor: the plan is blocked, exit code 2, state why
   (cookbook P13). Do not substitute a block that "looks equivalent".
5. **Write the specification**, not the XML: parameters table with sources, stage table with durations
   and pool sizes, routing table, assumption register, validation table.
6. **Write the generator** (`tools/build_<model>.py`), never hand-edit the `.alp`.
7. **Run `--check`.** It proves structure only. Then run the level-2.5 arithmetic from
   `MODEL_VALIDATION_CHECKLIST.md` **before** asking for a build - that is the step that catches the
   expensive defects, and it needs no AnyLogic.
8. **Ask the user for one Build + Run**, with the exact question stated in advance ("I expect
   `electrical` to saturate with a growing queue; if it reads about 66 % with a flat queue, the
   suspension pair did not take"). Never ask for a build to "see if it works".
9. **Read the console, then update the base** (section 7). A session that does not update the base has
   only produced a file.

## 4. Evidence discipline

Every claim carries one label, from `knowledge/README.md`. The label is not decoration: it tells the
next reader how much of the work has to be redone.

| Label | Means | Requires |
|---|---|---|
| `Verified in AnyLogic` | this machine, this version, observed | a run, with seed, horizon and the console text |
| `Verified from the working project` | read out of a real `.alp` here | the file path and, ideally, the byte size |
| `Verified from the library declaration` | read out of `library.xml` | the line number |
| `Verified from generated Java` | read out of `src.generated\*.java` | the file name and the method |
| `Verified from templates` | read out of `templates\` or `catalog\` | the template and section |
| `Manual-derived` / `Book-derived` | a document says it | page number; **not** evidence about 8.9.10 XML |
| `Observed` | a run happened, uncontrolled | say what was uncontrolled |
| `Inferred` | reasoning | name the premises |
| `Unverified` | untested | say what would test it |

**Three sentences never to write**: "the model works", "validated" (without the level), and "should
work" followed by a deliverable. Replace with *which level was reached* (`MODEL_VALIDATION_CHECKLIST.md`
levels 0-5).

**Two habits that pay for themselves**:

- when two numbers disagree, print both and name the test that arbitrates (Little's law, the capacity
  ceiling, work-content identity) instead of choosing one;
- when a run contradicts a prediction, say so first and in the same sentence as the prediction. The
  forecasts in `TELAIOTECH_ASIS_IMPLEMENTATION.md` s.4.3 that did not survive contact are recorded
  there, and that is the reason the next forecast is credible.

## 5. Working across the build/run boundary

The user owns three actions: open the project, Build, Run. Everything else is Cline's. Make those three
as cheap and as informative as possible.

**Before asking for a run**, give:

1. the absolute path that must be opened, and the instruction **close the tab without saving first** if
   the file was regenerated (`troubleshooting.md` W3);
2. the expected numbers, with a threshold that distinguishes the hypotheses;
3. the decision each outcome triggers.

**When the console comes back**, extract in this order: exceptions (none?), the final probe, then the
whole probe series. A single final block cannot distinguish a steady state from a transient, and it
cannot show a queue that stopped growing.

**If the console is huge**, ask for the last probe block and the probe series for the two or three KPIs
in question. Do not ask for a re-run to get a cleaner capture.

## 6. Writing a generator script

Contract used by `tools/build_telaiotech.py`, `build_supermarket.py` and `build_pmldonor1.py` - follow it,
do not invent a fourth shape:

| Requirement | Why |
|---|---|
| Standard library only, no third-party imports | the machine has no package manager in the loop |
| One `build()` that reads the skeleton, composes, and writes the target in a single write | a half-written `.alp` is worse than none |
| `--check` re-reads **its own output** and runs every gate | proves the file, not the intent |
| `--check` never writes | so it is safe to run before every build |
| A `.bak` kept of the previous build | the only way to compare two runs (`troubleshooting.md` W3) |
| Parameters resolved from `library.xml`, not typed by hand | parameter order and generic counts are the two places cloning breaks |
| Gates: well formed / unique ids / unique names / references resolve / ports legal / experiment target / libraries declared / every `on*` is a statement / every `Service` suspends | each one is a defect that happened |
| Every gate names the block it failed on | a gate without a name costs another round trip |

**Never** hand-edit `generated/` (`.clinerules` section 2) and never edit a `.alp` that is open in the
IDE - regenerate, close, reopen.

## 7. Keeping the base cumulative

When something new is learned, it goes to **one** place, chosen by what kind of thing it is:

| Discovery | File |
|---|---|
| a new error, its cause and its fix | `troubleshooting.md` (T/R/S/W section) |
| a serialization fact: parameter order, port, encoding, default | `PML_BLOCK_REFERENCE.md` |
| a reusable way of wiring blocks | `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` (new P-number) |
| a rule that should bind every future model | `MODELING_RULES.md` |
| a new check before publishing | `MODEL_VALIDATION_CHECKLIST.md` |
| how to run, replicate, warm up, report | `experimentation_and_kpis.md` / `randomness_and_statistics.md` |
| what happened, when, with which file and which console | `PROJECT_LOG.md` (append, never rewrite) |
| why a specification row is what it is | the assumption register (`TELAIOTECH_ASSUMPTIONS_A1_A13.md` pattern) |
| an unresolved question worth a future run | `MODEL_VALIDATION_CHECKLIST.md` gates section, as an open `G` |

Rules for the update itself:

- **One fact, one home.** Link, do not copy. If a fact must appear twice, the second copy is a pointer.
- **Correct, do not delete.** A superseded statement stays visible with the date it was superseded -
  readers need to know which sentence earlier sessions acted on.
- **Convert a defect into a gate**, then record it. A repair without a gate comes back
  (`troubleshooting.md` S1 regressed exactly this way between two builds of the same file).
- **No mock results as evidence.** A donor project's numbers say nothing about a production model; a
  supermarket run says nothing about TelaioTech.

## 8. Anti-patterns this repository has already paid for

| Anti-pattern | What it cost | Do instead |
|---|---|---|
| "It builds, so it works" | a model 26 % wrong, a round trip, a wrong forecast | level 2.5 arithmetic before the build |
| Raising a capacity to silence a blocked port | hides the bottleneck the queue existed to report | diagnose the protocol (R3) |
| Tuning a distribution to hit a benchmark | destroys the traceability of every number | find the structural cause; report both figures (`.clinerules` s.6) |
| Adding a block class with no donor "because the library has it" | invented XML, unpredictable failure | blocked plan + acquire the donor (cookbook P13) |
| Copying a `<Parameters>` list from memory | the order is the class declaration; a wrong entry silently unbinds the rest | resolve from `library.xml`, clone from a working instance |
| Measuring lead time with a shared FIFO queue | Little's law disagrees by 4.5x and nothing else notices | timestamp on the entity (P18) |
| Reading only the final probe block | a cumulative mean over an empty start can land inside the tolerance band for the wrong reason | read the series (S6) |
| Re-running a command because its output was dropped | wasted minutes, and the terminal may have been mid-write | redirect to a file and read it (W1) |
| Reporting a mean from one replication | not a result (`.clinerules` 4.6) | `>= 10` replications, or label it a demonstration |
| Editing the `.alp` by hand in the IDE after generating it | the next regeneration silently discards the edit; an IDE save can revert the regeneration | change the generator |

## 9. Before you say the task is done

- [ ] Every number in the deliverable traces to a specification line or a numbered assumption.
- [ ] `--check` (or `python -m app validate`) passes **and** its scope is stated: structure only.
- [ ] The level-2.5 arithmetic was run and its result is in the report.
- [ ] The file was opened, compiled and run by the user, and the console text is quoted.
- [ ] If it ran: agent conservation, Little's law, capacity ceiling, and the constraint's queue are all
      addressed - or explicitly listed as open.
- [ ] Replication count and warm-up window stated next to every mean.
- [ ] `knowledge/` updated: at least one entry in `PROJECT_LOG.md`, plus whichever of
      troubleshooting/cookbook/reference earned it.
- [ ] Open questions recorded as gates, with the experiment that would close them.
- [ ] Absolute paths of every file written are in the reply, and the folder tree is confirmed.

## 10. What is still missing from this base (do these when the occasion allows)

Ranked by how much future work they unblock:

1. **A donor for `Hold` / `Wait` / `TimeMeasureStart` / `TimeMeasureEnd`.** They block CONWIP gating and
   the native lead-time measurement, and they are the last seven entries in
   `PML_BLOCK_REFERENCE.md` s.6 that a normal factory model needs. One hand-built, run-once project.
2. **One 12-hour operation, logged at `enter`/`SUSPENDED`/`RESUMED`/`exit`.** Closes gate G5, the last
   open question about shift preemption, and it reuses the donor in item 1.
3. **Ten replications of a finished model** with a seed sweep, so gate G2 closes and a stochastic claim
   becomes a result rather than a demonstration.
4. **A parameter-variation or optimisation experiment.** Only `SimulationExperiment` has an instance here;
   `Manual-derived` sources describe the others, but no donor exists.
5. **A pedestrian or agent-based model built end to end.** The structural knowledge exists
   (`agent_based_modeling.md`, `statecharts_and_agent_behavior.md`), the run does not.
6. **A system-dynamics element.** No template contains one; nothing in this base is better than `Unverified`.


