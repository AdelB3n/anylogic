# Reusable prompt for future AnyLogic projects

Use this prompt in Cline after replacing the bracketed fields.

---

Create a new native, editable AnyLogic project for the following simulation.

Project name: [PROJECT_NAME]
Simulation type: [PROCESS MODELING / AGENT-BASED / SYSTEM DYNAMICS / OTHER]
Business scenario: [DESCRIBE THE SYSTEM]
Required behavior: [LIST THE MODEL LOGIC]
Parameters: [LIST VALUES, UNITS, DISTRIBUTIONS]
Resources/capacities: [LIST]
KPIs: [LIST]
Simulation duration and experiments: [LIST]

Before implementation:
1. Read `ANYLOGIC_KNOWLEDGE.md`, `VALIDATED_PATTERNS.md`, and the relevant project structure documentation.
2. Identify the closest reference project based on its actual components and model structure, not its name.
3. Identify components that require a genuine AnyLogic-authored donor.
4. Give a concise implementation plan and identify uncertainties.

Execution constraints:
- One agent only; no subagents or parallel work.
- Do not reread all four reference projects.
- Do not modify reference projects.
- Do not recursively scan the workspace.
- Work sequentially in small stages.
- Use exact structures from real projects or verified donor components.
- Never invent AnyLogic XML structures, component parameters, port IDs, or Java references.
- Generate into `generated/[PROJECT_NAME]/`.
- Preserve the specified parameters and intended behavior.
- Do not regenerate unrelated projects.
- Run one bounded validation/build process at a time.

Deliver:
- Complete native AnyLogic project.
- JSON specification.
- README explaining model logic, parameters, units, and KPIs.
- Validation report distinguishing static checks from actual AnyLogic IDE build/run verification.

Do not claim compilation or runtime success until verified in AnyLogic.
After successful user validation, update `ANYLOGIC_KNOWLEDGE.md`, `VALIDATED_PATTERNS.md`, and `PROJECT_LOG.md` with evidence and status labels.
