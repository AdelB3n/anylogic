# AnyLogic + Cline reusable knowledge base

This folder is a portable knowledge pack for the AnyLogic project-generation workspace.

## Install

1. Extract this folder into the root of your existing AnyLogic generator workspace.
2. Keep your four original reference projects where they already are:
   - Airport
   - JOB SHOP
   - market
   - smallfactory
3. Keep the existing generator and project files. Do not replace them with this pack.
4. Read `CLINE_RULES.md`. Merge its rules into your existing `.clinerules` file, or add it as a project rule using the Cline rules mechanism available in your installed version.
5. Keep `ANYLOGIC_KNOWLEDGE.md`, `VALIDATED_PATTERNS.md`, and `PROJECT_LOG.md` in the workspace so Cline can consult them for every future task.
6. Initialize Git in the workspace root if it is not already a repository.

## Important

This pack records what has actually been observed in this conversation. It does not claim that every AnyLogic component or arbitrary model type has been mastered. Treat the four reference projects as source material and the generated Supermarket as a demonstrated example, not as proof that all models can be generated automatically.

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
