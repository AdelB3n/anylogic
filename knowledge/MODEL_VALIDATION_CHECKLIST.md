# Model validation checklist

Ordered by cost, cheapest first. Do not skip a level to reach a later one, and state which levels were
actually reached whenever the model is described.

## Level 0 - nothing has been run

- [ ] The word "works" appears nowhere in the deliverable.
- [ ] `VALIDATION.md` says `NOT COMPILED IN ANYLOGIC`.
- [ ] Any claim is labelled `Verified from templates`, `Observed`, `Inferred` or `Unverified`.

## Level 1 - static gates (seconds, no AnyLogic)

- [ ] `python tools/build_supermarket.py --check` -> `19/19 gates passed`, exit 0 (for the supermarket
      family).
- [ ] `python -m app validate --alp <file>` passes, **or** its failure is explained and recorded as a
      specification deviation. Known case: the supermarket fails
      `[FAIL] block classes known: Main/routeLane -> SelectOutput` because `catalog/` has no
      `SelectOutput`; that is specification D3, not a regression.
- [ ] `scripts/AlpEdit.ps1 -Command Test` equivalent: well formed / unique ids / unique block names /
      references resolve / ports legal / experiment target. (`catalog/STRUCTURE.md` section 14)
- [ ] `python -m unittest discover -s tests -t .` - and if a test fails, the failure is reported with its
      cause, not silenced. Current state of record: 54 of 55, `ParityTest` fails on a stale golden and on
      a path-bound line.

## Level 2 - structural review of the generated file

- [ ] `<Parameters>` of every block lists exactly the class's `Parameter` variables, in declaration order,
      with no `PlainVariable`. (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P6)
- [ ] Every routing block whose condition reads live state or draws a random number carries
      `choiceIsVolatile = true` and `conditionIsProbabilistic = false`.
- [ ] Every block has a unique `<Id>` and a unique `<Name>` within its class.
- [ ] Every connector's four reference elements name blocks and ports that exist.
- [ ] Every `ResourcePool` acquired by a `Seize` is released on every path.
- [ ] `<ModelTimeUnit>` and `FinalTime` agree with the specification's horizon and unit.
- [ ] No presentation resource is referenced but absent (`layout.png`, `3d/*.dae` inherited from the
      donor are the known case).

## Level 2.5 - semantic review, still no AnyLogic (minutes, arithmetic only)

Added 2026-12-03 after a file passed every level-1 and level-2 gate, compiled, ran to the horizon, and
was 26 % wrong. These are the checks that would have caught it **before** the run, and they cost one
line each. Nothing here needs AnyLogic: it needs the specification's capacity table.

- [ ] **Work-content identity**: for each stage, `shipped x mean work content` vs
      `utilisation x installed hours`. They must agree. A stage whose implied load exceeds 100 % while
      its reported utilisation is much lower is not charging its work
      (`troubleshooting.md` S1). Worked example: 232 machines x 44 h = 10 208 h needed from an 8 160 h
      resource, reported as 66.5 %.
- [ ] **Capacity ceiling**: `bottleneck installed hours / work content per unit` >= reported
      throughput, per stage and for the plant. Reported throughput above the ceiling is proof, not
      suspicion (S2).
- [ ] **Calendar honestly applied**: every `Service` running an operation longer than one shift block
      carries the P15 suspension pair, and every pool used by it names the `Schedule` in
      `capacityScheduleOnOff` (`MODELING_RULES.md` 3.6). A stage whose delay is longer than a shift
      block and which does **not** suspend cannot be reporting on-shift time.
- [ ] **The constraint is named and it is saturated**: identify the stage with the highest implied
      load, and state in advance that its queue must be non-stationary. If the model later reports that
      stage under 100 % with a flat queue, the model is wrong - not the analysis (S3).
- [ ] **Little's law is satisfiable**: the intended `wip` and lead-time definitions are consistent with
      each other, i.e. `WIP ~ throughput x lead time` for the values the specification expects. If they
      are not, one KPI is misdefined before the model is even built (S4).
- [ ] **Timestamp per entity, not per queue**: if lead time is instrumented with a shared
      `ArrayDeque`, the flow must be strictly FIFO end to end; otherwise use a variable on the entity
      (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P18, rule 1).
- [ ] **Event-count prediction**: write down the expected count of every cycle-triggered element
      *before* the run, and say which configuration it assumes (`uniform_discr(1,3)` alone vs with
      suspension), so the run cannot be judged against the wrong expectation (S5).
- [ ] **Warm-up plan**: state whether the reported mean is cumulative or over a post-warm-up window,
      and what the discard period is (`experimentation_and_kpis.md` section 6).

A model that fails any of these is not ready for the IDE. Fixing it there is cheaper than one build
round trip plus one run.

## Level 3 - AnyLogic build (user, GUI)


- [ ] The project opens in AnyLogic 8.9.10 PLE without an error dialog.
- [ ] Build succeeds; the console shows no unresolved-reference errors.
- [ ] Record the exact AnyLogic version shown in the IDE.

## Level 4 - one run

- [ ] Seed and stop time recorded.
- [ ] No exception; if one occurs, the **full console text** is captured - that text is what makes a fix
      possible (`PROJECT_LOG.md`, defects 3 and 4 were both diagnosed from one console line).
- [ ] Agent conservation: `Sink` arrivals + agents still in the system = agents created.
- [ ] Resource utilisation satisfies `rho = arrival rate x mean service time / servers` within noise.
- [ ] Per-lane or per-resource split is plausible; a 99 % / 0 % / 0 % split is a routing defect.
- [ ] Queue lengths behave: bounded queue stays bounded; unbounded queue may grow, but it must be
      *intended* - and the queue in front of the stage with the highest implied load **must** grow.
- [ ] `WIP counter` = `throughput rate x mean lead time` (Little). If it does not, one KPI is
      misdefined and neither may be quoted (`troubleshooting.md` S4).
- [ ] The probe series, not only the final block, was read: cumulative means over an empty start can sit
      below the truth for the whole horizon (S6).

## Level 5 - a result

- [ ] `>= 10` replications, seeds listed.
- [ ] Mean reported with a range, and the benchmark's direction (upper bound / target) restated.
- [ ] Verdict is one of *within bound*, *above bound - investigate*, *not comparable (assumptions differ)*.
- [ ] The observation window is stated, and warm-up status is stated.

## Gates in this repository

- [x] **G1** - **passed 2026-12-03**: `generated\Supermarket\probe\SelectOutputProbe.alp`, Run, gave 81 of 299
      agents (27.1 %) in `leftBranch` and no exception - the 25 % the expression asks for, and 7.9 sd away
      from the ~50 % that an unbound `condition` would produce. Numbers and arithmetic in
      `generated/Supermarket/VALIDATION.md`, "Gate results".
- [ ] **G2** - **open**: seeds `12345`-`12354` against the benchmark bounds. Only seed `12345` has been run
      (sink counts 84 / 78 / 65, no abort); nine seeds to go, and `Wq` / `Lq` / utilisation were not read.
- [x] **G3** - **closed 2026-12-03** for the model, not for the benchmark: `TelaioTech_ASIS.alp` compiled
      and ran twice to t = 8 760 h with no exception, 43 blocks alive, `Split`/`Combine` fork and join
      intact (released 402 / shipped 232 in run A; 411 / 166 in run B). What is still open is numerical:
      throughput 166 against a benchmark of 184, and the lead-time KPI fails Little's law
      (`troubleshooting.md` S4). Evidence: `TELAIOTECH_ASIS_IMPLEMENTATION.md` sections 4.3 and 7.
- [x] **G4** - **closed 2026-12-03**: the suspension pair (`suspendResumeEntities` +
      `PP_SEIZE_ANY_RESOURCE`) changes behaviour measurably. Two runs, one parameter pair apart:
      `electrical` utilisation 66.5 % -> 93.3 %, queue flat-at-2 -> 0..49 monotone, throughput
      232 -> 166. `Verified in AnyLogic`, `SHIFT_AWARE_PROCESSING.md` section 8.
- [ ] **G5** - **open**: does a resumed operation keep its remaining time or restart the delay?
      One 12-hour operation with four log lines settles it (`SHIFT_AWARE_PROCESSING.md` section 6).

A gate is closed by a run on this machine, never by a byte comparison, and a passed gate covers the
instance that was run - not the class. G2 must not be reported closed on one replication, and G3 must not
be quoted as "the model is validated": a run that completes is level 3, not level 5.

## Related

- `verification_validation.md` - what each level proves
- `MODEL_DESIGN_CHECKLIST.md` - the pre-generation list