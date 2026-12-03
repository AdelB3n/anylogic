# Animation and visualization

Book chapters 12-14 (presentation, controls, 3D animation; book p.468-564) have **not been studied** for
this base; their contents pages are indexed in `BOOK_STUDY_REPORT.md`. This file records why the topic
matters anyway and what the repository can actually do.

## 1. Why it is not decoration

`Book-derived` (book p.11, advantage 5 of simulation modeling): "The ability to play and animate the
system behavior in time is one of simulation's great advantages. You'll find animation useful for
demonstrations, **verification**, and debugging."

`Manual-derived` (manual p.11): same list, same wording.

So animation is a debugging instrument. A process model whose animation shows agents piling up in front of
one block has told you where the bottleneck is before any statistic does.

## 2. What the templates contain

`Verified from templates` (`catalog/STRUCTURE.md` sections 2, 11):

- Every `ActiveObjectClass` has a `<Presentation>` element. Nested `<EmbeddedObject>` elements also appear
  under `<Presentation>/.../<PolygonNode>` - those are **not** blocks, and `catalog/STRUCTURE.md` is
  explicit that the inventory only reads direct children of `<EmbeddedObjects>`.
- The library references 3 `ImageResourceReference` and 24 `ResourceReference` elements, and 45
  `TableReference` elements.

`Verified in AnyLogic` / repository note (`specifications/supermarket.md`, deviation D5): the supermarket
build inherits presentation assets from its donor template that are **referenced but absent on disk**
(`layout.png`, `3d/*.dae`). AnyLogic tolerates missing image resources at build time, so this does not
fail a gate - but it produces a model that silently has no graphics, which is exactly the kind of
half-truth the gates are supposed to catch. It is recorded, not fixed.

## 3. Rules

`Engineering recommendation`:

1. Never claim a generated model "looks right". Claim what was checked: 19 static gates, or a build, or a
   run.
2. If presentation assets are referenced, either ship them or remove the reference. A dangling
   `ResourceReference` is a defect even when AnyLogic ignores it.
3. Do not hand-write presentation markup. `Presentation` is one of the largest and least understood parts
   of the `.alp` schema in this library; the only copyable shapes are those already in `templates/`.
4. Animation of a *statistic* (a chart, a plot) is more useful for verification than 3D scenery, and it is
   far easier to generate correctly. `Book-derived` (book p.212, 214) treats "customizing the dataset
   collection" and plotting as part of the modelling loop.

## 4. If this is ever a requirement

The cheapest correct path is to start from the template that already has the presentation you want
(`Airoport` for 3D and pedestrian views, `JOB SHOP` for process/3D, `market` for charts) rather than to
generate presentation from scratch. That is consistent with the donor rule in `CLINE_RULES.md` section 5.

## Related

- `REFERENCE_PROJECT_FINDINGS.md` - which template carries which presentation
- `data_exchange_and_integration.md` - external files and missing assets