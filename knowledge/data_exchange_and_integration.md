# Data exchange and integration

Book chapter 11 (book p.430-467) and the AnyLogic 8 manual's Excel phase (manual p.231-246) are the
reference material. **Neither has been studied in detail for this base**; the structure is recorded in
`BOOK_STUDY_REPORT.md`. What follows is the verified repository position plus the transferable points that
do not depend on version-specific API.

## 1. What chapter 11 covers (from its contents page, book p.15-16)

| Section | Pages |
|---|---|
| 11.1 Text files: using a text file as a log, reading a table function from a text file, reading agent parameters from a CSV file | 431-436 |
| 11.2 Excel spreadsheets: reading data of various types from fixed cells, reading model parameters from Excel using Java reflection, displaying model output as a chart in Excel | 437-445 |
| 11.3 Databases: SQL queries, AnyLogic database connectivity objects, loading data with `ResultSet`, populations parameterized from a database, dumping simulation output into a table, prepared statements | 446-463 |
| 11.4 Working with the clipboard | 464 |
| 11.5 Standard output, the model log, and command line arguments | 466 |

`Manual-derived` (manual p.231-246): phase 6 of the airport model sets up flights from an MS Excel
spreadsheet - the same idea in AnyLogic 8 terms.

## 2. Why an integration requirement is a scope change

`Engineering recommendation`, from the repository's own evidence:

- Reading a CSV/Excel/DB at run time means the `.alp` must reference an **external file path** or a
  database connection. That is exactly the class of reference that breaks when the project moves between
  machines - the same failure mode as the parity test's absolute path
  (`generated/telaiotech_asis/PLAN.md` line 5, see `PROJECT_LOG.md`).
- The Process Modelling Library in `catalog/` contains no table-function or database markup. Adding it
  means inventing XML, which `.clinerules` 4 forbids.

**Rule**: a specification that requires external data is a **blocked plan** until a donor `.alp` that
actually reads a file or a table exists in `templates/`. The plan must say which block or class is missing,
not "assume it works".

## 3. The one form of integration that is safe today

Parameterisation. Every number a model needs should live in a `<Variable Class="Parameter">` on the class
(`Verified from templates`, `catalog/STRUCTURE.md` section 3), with its default in
`<Properties><DefaultValue><Code>`. That gives:

- one place to change a value,
- a value that is visible in the AnyLogic parameter editor,
- a spec-to-model traceability line (`specifications/<model>.md` value -> parameter name).

`Book-derived` (book p.191, chapter 4 phase 5 "Control panel"): the same principle at the user-interface
level - a slider or edit box bound to a model parameter, so the model can be re-run with new values
without editing code.

## 4. Traps

- `Verified in AnyLogic` / `specifications/supermarket.md` D5: inherited presentation assets referenced
  but absent (`layout.png`, `3d/*.dae`). Missing external resources do not fail a build, so they must be
  checked explicitly (`data_exchange` is the one area where "it opened" proves nothing).
- `Unverified`: the exact AnyLogic 8 API for reading a CSV (`new FileInputStream`, `readFromFile`, or a
  table function object) is version-specific and must not be guessed. Book chapter 11 describes
  AnyLogic 6 APIs; the class names may have changed.
- `Engineering recommendation`: never let a model depend on an absolute path. If a path is unavoidable it
  belongs in a parameter, and the run is only reproducible on a machine where that parameter is correct -
  state that in `VALIDATION.md`.

## Related

- `verification_validation.md` - why a build does not prove an external reference resolves
- `animation_and_visualization.md` - presentation assets
- `BOOK_STUDY_REPORT.md` - chapter 11 status