# Cline project rules: AnyLogic generator

These rules apply to every task in this workspace.

## 1. Read the knowledge base first

Before doing AnyLogic work, read only the relevant parts of:
- `ANYLOGIC_KNOWLEDGE.md`
- `VALIDATED_PATTERNS.md`
- `PROJECT_LOG.md`
- `specifications/anylogic_structure.md` (if present)
- the relevant generator source files

Do not repeat the original teaching phase or re-inspect all four reference projects unless the task specifically requires it.

## 2. Reference projects are immutable

The original reference projects are:
- Airport
- JOB SHOP
- market
- smallfactory

Treat them as read-only. Never edit, rename, delete, or overwrite them. Copy into a new output directory before making changes.

## 3. Resource limits

The development machine is a laptop with an Intel Core i7-1265U, 32 GB RAM, and no dedicated GPU. A previous Cline task consumed about 20 GB RAM and 95% CPU and made VS Code/Windows unresponsive.

Therefore:
- Use one agent only.
- Do not spawn subagents or parallel agents.
- Work sequentially.
- Do not recursively scan the entire workspace.
- Do not reread all reference projects for routine changes.
- Read only files needed for the current task.
- Run one build, probe, or validation process at a time.
- Prefer small, bounded tasks with explicit timeouts.
- Do not start expensive loops or repeated builds without approval.

## 4. Safe AnyLogic project generation

- Generate native, editable AnyLogic projects.
- Use actual structures from real AnyLogic-authored project files or verified donor components.
- Never invent `.alp` XML tags, parameter lists, IDs, ports, or component structures.
- When a component cannot be reproduced reliably, stop and request a minimal AnyLogic-authored donor example.
- Keep generated projects separate from reference projects.
- Do not claim a project compiles or runs unless it has actually been verified in AnyLogic.
- Static XML/Java checks are not equivalent to a successful AnyLogic build or runtime test.

## 5. Component donor policy

For components whose serialized structure is uncertain:
1. Ask for or create a minimal model in AnyLogic 8.9.10.
2. Add the required component using the AnyLogic GUI.
3. Save the donor project.
4. Inspect the AnyLogic-authored component structure.
5. Reuse that exact structure, changing only fields proven safe to change.
6. Add automated checks comparing generated component structure against the donor.

Do not copy a different component's XML and merely replace its class name unless that transformation has been verified.

## 6. Routing and queues

Do not assume `Queue.size()` represents every customer waiting for a resource. Inspect the actual process topology and determine whether waiting agents are held in:
- an explicit Queue block,
- an internal Seize queue,
- another block or resource queue.

The routing metric must measure the complete relevant waiting population. Distinguish customers waiting from customers currently being served. Explain the exact expression and its meaning.

For shortest-queue routing:
- compare all candidate checkout waiting populations,
- select a minimum,
- break ties randomly among only the minimum-length alternatives,
- ensure each arriving agent is routed exactly once,
- avoid random expressions that may be evaluated multiple times unexpectedly.

## 7. Changes and approvals

- Before implementation, provide a concise architecture/plan when requested.
- For risky or broad changes, wait for approval.
- Never regenerate a whole project to fix a localized defect.
- Preserve the existing model's intended behavior and parameters unless the user asks to change them.
- Make the smallest safe change.
- Report exact files and model components changed.
- Clearly separate verified facts, hypotheses, and remaining manual checks.

## 8. Validation

For every generated project:
- validate required files and project references,
- validate XML well-formedness where applicable,
- check names and references,
- check Java syntax where feasible,
- check component parameters against verified donors,
- produce a validation report,
- identify what still requires opening/building/running in AnyLogic.

Never describe static validation as proof of successful compilation.

## 9. Keep this knowledge current

After a successful generation, debugging session, or discovery:
- update `ANYLOGIC_KNOWLEDGE.md` with durable general knowledge,
- update `VALIDATED_PATTERNS.md` with reusable verified patterns,
- append a dated entry to `PROJECT_LOG.md`,
- include the AnyLogic version and edition,
- label each claim as `Observed`, `Verified in AnyLogic`, `Inferred`, or `Unverified`.

Do not silently promote a hypothesis to a verified fact.
