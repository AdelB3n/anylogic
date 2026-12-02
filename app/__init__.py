"""Specification-driven AnyLogic .alp generation - standard library only.

The package is a port of the PowerShell pipeline in `scripts/`:

    app.jsonio        BOM-safe JSON, CRLF documents, sha256, repo root
    app.alpdoc        byte-preserving .alp reader/writer (expat index + text splices)
    app.catalog       read-only access to catalog/*.json + the cloneable-parameter whitelist
    app.spec          spec normalization (hand-written JSON or scripts\\Get-SpecGraph.ps1 output)
    app.planner       capability resolution, template ranking, operation list, PLAN.md
    app.builder       apply the operation list to a copy of a donor template
    app.validator     the structural gates
    app.docs          README.md / VALIDATION.md / GENERATED.md writers
    app.cli           command line: generate | plan | validate | inventory | catalog

`utilities/layout.py` is the deterministic geometry engine; the geometry itself lives in
`config/layout.xml`.

Nothing in this package invents XML: blocks and connectors are cloned from a real `.alp`
and only the text of elements that already exist is rewritten.
"""

__version__ = '1.0.0'
