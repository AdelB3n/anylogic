# AnyLogic Project Creation with Cline + DeepSeek

A reusable, evidence-driven workflow for turning a natural-language
production-system description into a real, editable AnyLogic project
(`.alp`).

> **Scope:** The AnyLogic-specific details below were verified against
> AnyLogic 8.9.10 and its installed Process Modeling Library (PML)
> descriptor where stated. Re-check the installed version before relying
> on version-specific names or XML structures.

> **Where this file sits.** This is the generic workflow and the copy/paste master prompt for the task.
> The repository-specific session procedure - read order, evidence labels, generator contract, gates and
> the anti-patterns this repository has already paid for - is
> [`knowledge/ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md`](knowledge/ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md), and
> that one governs work in this repository where the two disagree.

## 1. Core principle

The goal is not to generate a plausible-looking XML file or a mock
model. The goal is to create a **real AnyLogic model** that:

1.  represents the process described by the user or assignment;
2.  uses valid AnyLogic elements and connections;
3.  opens in the target AnyLogic version;
4.  compiles successfully;
5.  runs in the Simulation experiment; and
6.  produces meaningful, traceable outputs and KPIs.

A successful build of an empty or synthetic project is **not** proof
that the requested model has been implemented.

## 2. Roles and operating contract

### Cline + DeepSeek must do

-   Inspect the entire project repository and identify the actual target
    project.
-   Read the assignment, process description, data files, and existing
    model before designing anything.
-   Inspect the installed AnyLogic version and local library
    descriptors/examples.
-   Translate the description into a process specification and
    implementation plan.
-   Implement the actual target model, not just a donor project or test
    scaffold.
-   Generate or modify the `.alp` project and all supporting files.
-   Validate the project, compile it, run it where the available
    automation permits, and inspect outputs.
-   Fix errors autonomously and repeat validation.
-   Report exactly what was changed, what was tested, and what remains
    unverified.

### The human must do

-   Open the generated `.alp` in AnyLogic if GUI validation is required.
-   Click **Run** when the model cannot be launched through available
    automation.
-   Send Cline the complete console output, errors, warnings, and any
    relevant screenshots.
-   Confirm whether the model's behavior matches the intended real-world
    process.

Do not delegate implementation work back to the human as a checklist
when Cline can perform it in the repository.

## 3. Mandatory discovery before implementation

Cline must not start by creating a new blank project.

First inspect:

-   repository root and project structure;
-   all `.alp` files and their relationships;
-   assignment PDFs, Word documents, spreadsheets, CSVs, and text
    specifications;
-   existing source code, Java actions, events, parameters, datasets,
    and experiments;
-   the installed AnyLogic version and relevant library versions;
-   any existing donor projects or examples.

Identify the **actual target model** and state its exact path. If the
target is ambiguous, ask one focused question before making structural
changes.

### Evidence hierarchy

Use evidence in this order:

1.  The user's assignment/specification and supplied data.
2.  The actual existing target project and its established conventions.
3.  The installed AnyLogic version's descriptors, local examples, and
    API/library metadata.
4.  Official documentation available to the environment.
5.  General AnyLogic knowledge, clearly marked as an assumption where
    not verified.

Do not invent block names, properties, XML paths, enum values, or APIs.
Search the installed library descriptor and examples when documentation
is unavailable.

## 4. Build a process specification from the description

Before editing the model, produce a concise specification covering:

-   entities/agents and their attributes;
-   arrival or release logic;
-   process stages and their order;
-   queues and queue disciplines;
-   resources, resource capacities, and schedules;
-   processing-time distributions and units;
-   routing, branching, rework, scrap, and quality checks;
-   failures, maintenance, downtime, and repair logic;
-   shift calendars, breaks, weekends, and holidays;
-   shipping/completion conditions;
-   warm-up, run length, replications, and random-seed policy;
-   required KPIs, units, definitions, and measurement points.

Create a mapping from every described operation to the corresponding
AnyLogic block or custom logic. Explicitly record unresolved
assumptions. Do not silently fill missing assignment data with arbitrary
values.

## 5. AnyLogic PML knowledge verified for version 8.9.10

The installed `ProcessModelingLibrary.jar` contains `library.xml`, which
was inspected directly. The descriptor was approximately 3.27 MB and
87,040 lines at the time of inspection.

Verified points:

-   The PML includes blocks such as `Service`, `SelectOutput`,
    `TimeMeasureStart`, `TimeMeasureEnd`, `Wait`, `Hold`, `Batch`,
    `Split`, `Combine`, `Match`, and `Assembler`.
-   The PML downtime block is named **`Downtime`**; do not assume there
    is a PML block named `Failure`.
-   `StopOption` occurs in more than one XML location, including:
    -   `Model/RunConfiguration/ModelTimeProperties/StopOption`
    -   `Experiments/SimulationExperiment/ModelTimeProperties/StopOption`
        These are different model/experiment settings. The exact XML
        path matters; do not globally replace a matching tag without
        understanding its parent.
-   Existing template projects can already contain action hooks. Inspect
    them before concluding that hooks are absent.
-   The default Service task preemption policy is `PP_NO_PREEMPTION`. A
    task configured this way does not pause merely because a resource
    schedule ends.
-   For a Service task that should suspend and later resume when its
    resource becomes unavailable, the task policy needs the appropriate
    preemption behavior (the inspected options included
    `PP_SEIZE_ANY_RESOURCE` / `PP_WAIT_FOR_ORIGINAL_RESOURCE`), and the
    Service's automatic suspend/resume behavior must be configured
    appropriately.
-   The exact remaining-processing-time behavior across
    downtime/preemption must be validated in a minimal experiment for
    the installed version. Do not infer it from a block's name or from a
    visual schedule alone.

**Version warning:** These are not universal guarantees for all AnyLogic
releases. Re-inspect the local descriptor and validate behavior after
changing versions.

## 6. Use a donor model correctly

A small donor project is useful for learning and testing a specific
feature, such as:

-   resource schedules;
-   Service preemption;
-   `Downtime`;
-   maintenance events;
-   tracing suspension and resumption.

But a donor is only a test harness. It is not the requested production
model.

Keep the following separate:

-   `donor/` or `tests/`: minimal experiments used to validate AnyLogic
    behavior;
-   actual target `.alp`: the real process model requested by the user.

Never report a donor's successful build or simulation as proof that the
actual target model is complete.

## 7. Implementation workflow

### Phase A --- Inspect

1.  List and inspect repository files.
2.  Find the actual target `.alp` and all supplied specifications.
3.  Determine AnyLogic version and available libraries.
4.  Inspect existing model structure before modifying it.
5.  Record a baseline and make a backup or use version control.

### Phase B --- Specify

1.  Extract process stages and business rules from the source material.
2.  Create a process-flow outline.
3.  Map each stage to PML blocks or justified custom logic.
4.  Define parameters and distributions with units.
5.  Define resources and schedules.
6.  Define KPIs precisely.
7.  List assumptions and missing information.

### Phase C --- Validate risky mechanics in isolation

Before embedding uncertain behavior in the full model, build a minimal
test for it. Examples:

-   Does a Service pause at the end of a shift?
-   Does it resume at the next shift?
-   Is remaining processing time preserved?
-   Does a `Downtime` block interrupt the intended resource or process?
-   Are maintenance events triggered at the intended times?
-   Are time units and calendar boundaries correct?

Add temporary trace statements with timestamps. Compare expected and
observed behavior. Keep the test project separate from the actual
target.

### Phase D --- Implement the actual model

1.  Modify the real target project.
2.  Use real assignment data and explicit parameters.
3.  Add queues, resources, schedules, routing, rework, quality,
    maintenance, and shipping logic as required.
4.  Add experiment settings and KPI collection.
5.  Keep code modular and name elements clearly.
6.  Remove temporary probes or gate them behind a debug parameter.
7.  Do not replace real logic with coin flips, arbitrary distributions,
    or placeholder blocks unless the specification explicitly calls for
    them.

### Phase E --- Validate

Perform all checks available in the environment:

-   `.alp` exists at the intended target path and is non-empty;
-   the project contains the expected model elements;
-   all flow connections are valid;
-   referenced parameters, functions, and agents exist;
-   the project opens in the target AnyLogic version;
-   the model compiles;
-   the Simulation experiment runs;
-   the run reaches its intended stop condition;
-   no unexpected runtime errors occur;
-   entity counts balance (released = completed + WIP + scrapped,
    adjusted for any explicitly defined categories);
-   resource utilization and queue metrics are plausible;
-   KPIs use consistent time units and denominators.

A successful XML write or file-generation script is not equivalent to a
successful AnyLogic compile and run.

### Phase F --- Report

Return a concise implementation report:

-   actual target `.alp` path;
-   files created or modified;
-   process stages implemented;
-   assumptions and source-data gaps;
-   AnyLogic version and libraries checked;
-   build/compile result;
-   simulation run result and duration;
-   KPIs produced;
-   tests performed;
-   remaining limitations and unverified behavior.

Clearly label each validation status as **verified**, **not verified**,
or **blocked**.

## 8. KPI definitions and interpretation

Do not report a KPI without defining its numerator, denominator, unit,
and measurement window.

Common production KPIs include:

  -----------------------------------------------------------------------
  KPI                                 Typical definition
  ----------------------------------- -----------------------------------
  Throughput                          Units completed/shipped during the
                                      measurement window

  Release rate                        Units released into the system
                                      during the window

  WIP                                 Units currently inside the system
                                      at the observation time

  Lead time                           Time from a defined release/start
                                      point to a defined completion point

  Resource utilization                Busy time divided by the resource's
                                      available scheduled time

  Queue length                        Number of entities waiting at a
                                      specified time or average over a
                                      period

  First-pass yield                    Units passing quality without
                                      rework divided by units inspected

  Scrap rate                          Scrapped units divided by the
                                      defined input or inspected
                                      population

  Downtime                            Time a resource/process is
                                      unavailable under the chosen
                                      definition

  Maintenance frequency               Number of maintenance interventions
                                      per defined period
  -----------------------------------------------------------------------

Important distinctions:

-   Final queue length is a snapshot; it is not average queue length.
-   Resource utilization should normally use scheduled available time,
    not blindly divide by total calendar time.
-   A high release rate with lower throughput can cause WIP
    accumulation.
-   A high utilization figure alone does not prove a bottleneck; inspect
    throughput, queue growth, blocking, starvation, and downstream
    constraints together.
-   Average lead time should state whether it includes only completed
    units or also estimates for unfinished WIP.
-   One simulation run is not enough for strong statistical conclusions.
    Use multiple replications and report variation or confidence
    intervals where appropriate.

## 9. Copy/paste master prompt for Cline + DeepSeek

``` text
You are responsible for implementing the user's actual AnyLogic project in this
repository. Do not merely explain what the user should do.

OBJECTIVE
Turn the user's natural-language description and supplied source materials into
a complete, editable, runnable AnyLogic project (.alp) that represents the real
requested system.

NON-NEGOTIABLE RULES
1. Inspect the repository and source materials before changing anything.
2. Identify the actual target project and state its exact path.
3. Do not create a mock, demo, donor, or synthetic scaffold in place of the
   requested model.
4. A donor model may be created only as a separate, clearly named test harness
   to validate uncertain AnyLogic behavior.
5. Do not claim completion because an .alp file exists or because an empty
   project builds.
6. Do not invent process data, block properties, XML paths, enum values, or API
   behavior. Verify AnyLogic-specific details against the installed version,
   local library descriptors, and examples.
7. Make the changes yourself. Do not return an implementation checklist for
   the user to execute.
8. Preserve existing project work. Back up or use version control before
   destructive changes.

WORK SEQUENCE
A. DISCOVER
- Inspect the repository, all .alp files, source code, assignment documents,
  spreadsheets, datasets, and existing project conventions.
- Determine the installed AnyLogic version and relevant libraries.
- Identify the real target .alp. If ambiguous, ask one concise question.

B. SPECIFY
- Extract entities, stages, arrivals/releases, queues, resources, capacities,
  schedules, process-time distributions, routing, rework, quality, failures,
  maintenance, shipping, run horizon, replications, and required KPIs.
- Map each requirement to actual model elements.
- Record every assumption and missing input. Do not silently invent values.

C. VERIFY UNCERTAIN FEATURES
- For risky AnyLogic mechanics, create a minimal separate test only if needed.
- Verify behavior through an executable experiment and timestamped traces.
- Never confuse test-harness behavior with behavior of the target model.

D. IMPLEMENT
- Implement the actual requested process in the real target project.
- Use the supplied data and requirements.
- Add meaningful KPI collection and clear element names.
- Keep temporary debugging probes separate or configurable.
- Do not use arbitrary coin flips or placeholder logic unless explicitly
  justified by the specification.

E. VALIDATE
- Confirm the correct .alp path and inspect its contents.
- Open/build/compile with the installed AnyLogic version using available tools.
- Run the Simulation experiment if possible.
- If GUI execution is required, prepare the project and tell the user only the
  exact minimal action needed (normally open the target .alp and click Run).
- When the user supplies console output or errors, diagnose and fix them
  autonomously, then repeat validation.
- Check entity conservation, queues, utilization, time units, and KPI
  definitions.

F. DELIVER
- Provide the exact target .alp path.
- List files changed.
- Summarize implemented process logic.
- Report compile and runtime status separately.
- Report KPIs with definitions and units.
- List assumptions and anything not verified.
- Never state that the actual model is complete if only a donor or scaffold
  was built.

Keep working through implementation and validation. Do not stop after
research, a plan, or a generated blank project.
```

## 10. Lessons from a failed implementation

A prior attempt generated `templates/PmlDonor1/PmlDonor1.alp` using a
script. It was a synthetic test scaffold, not the actual Telaiotech
production model. It included a simple Service, one resource pool,
coin-flip rework routing, trace probes, a weekly event, and downtime
blocks. The empty/limited project could build, but that did not mean the
requested real production system had been implemented.

The key lesson is to verify **project identity and model substance**,
not merely file creation or build success.

A small schedule/preemption test did produce traces showing a job
suspending and resuming across work periods. That demonstrated behavior
of that test configuration only; it did not validate the actual
production model.

## 11. Recommended repository layout

``` text
repository/
├── knowledge/
│   └── ANYLOGIC_CLINE_DEEPSEEK_PLAYBOOK.md
├── source_material/
│   ├── assignment.pdf
│   └── process_data.xlsx
├── tests/
│   └── pml_schedule_preemption_test/
├── model/
│   └── ActualProductionModel.alp
└── reports/
    ├── implementation_report.md
    └── validation_results.md
```

Adapt names to the existing repository. Do not move or rename an
established target project without a reason.
