# AnyLogic + Cline reusable knowledge base

This folder is a portable knowledge pack for the AnyLogic project-generation workspace.

## Install

1. Extract this folder into the root of your existing AnyLogic generator workspace.
2. Keep your six original reference projects where they already are:
   - `Airoport` (spelled that way on disk - there is no `templates/Airport`)
   - `JOB SHOP`
   - `market`
   - `smallfactory`
   - `WOM`
   - `agent_based`
3. Keep the existing generator and project files. Do not replace them with this pack.
4. Wiring is already in place in this workspace: `.clinerules` at the repository root opens with a
   `Knowledge pack (read before generating)` section that points here and declares this pack
   advisory. `CLINE_RULES.md` restates the same precedence from this side. If you copy the pack into a
   different workspace, add that pointer yourself - a pack in a subfolder is not auto-loaded.
5. Keep `ANYLOGIC_KNOWLEDGE.md`, `VALIDATED_PATTERNS.md`, and `PROJECT_LOG.md` in the workspace so Cline can consult them for every future task.
6. Initialize Git in the workspace root if it is not already a repository.

## Important

This pack records what has actually been observed in this conversation. It does not claim that every AnyLogic component or arbitrary model type has been mastered. Treat the six reference projects as source material and the generated Supermarket as a demonstrated example, not as proof that all models can be generated automatically.

## Suggested Git setup

From the workspace root in PowerShell:

```powershell
git init
git add .
git commit -m "Baseline AnyLogic references and generator knowledge"
```

After each successful project generation or important correction:

```powershell
git add .
git commit -m "Document validated AnyLogic generation improvement"
```

Before allowing Cline to modify the generator, create a checkpoint commit. Never commit API keys, credentials, personal data, or large temporary build outputs.
