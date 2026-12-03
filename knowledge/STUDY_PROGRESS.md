# Study progress

Resumable record. Update this file, do not rewrite it.

## 0. The tooling problem, solved once

The book `The_Big_Book_of_Simulation_Modeling_M_z_library_sk,_1lib_sk,.pdf` (repo root, 614 pages,
12.8 MB) is a **scanned image PDF**:

- 612 of 614 pages contain one image and **no text layer** (`pypdf` `extract_text()` returns 0 characters).
  Only the cover (p.1) and the "about the author" page (p.614) yield text.
- The page images are **JBIG2**-encoded, so `pypdf`'s `page.images` extractor fails with
  `jbig2dec binary is not available`, and `pdftotext`, `qpdf`, `gs` and `tesseract` are **not** installed
  on this machine.

Two packages were installed to work around it (user-site pip, no repo change): **`pypdf`** for text pages
and page counts, **`pymupdf`** for rendering JBIG2 pages to PNG. Pages are then read visually. There is no
OCR on this machine, which is why the book cannot be processed as bulk text.

**Page mapping:** printed page = PDF page - 1. Verified at many points, e.g. PDF page 10 shows the printed
page number 9 in its header; PDF 14 shows 13. `book p.N` citations in the knowledge files are **printed**
page numbers.

**Correction 2026-12-03 - the two PDFs do not share one offset.** Re-measured on the manual:
`templates/anylogic-in-3-days.pdf` prints the physical PDF page number in its header ("50   AnyLogic 8 in
Three Days" on PDF page 50, "AnyLogic 8 in Three Days   51" on PDF 51, "...   83" on PDF 83). So for the
**manual** printed page = PDF page, offset 0, and `manual p.N` citations use that. The `- 1` offset above was
measured on the scanned textbook; `book p.N` keeps it. Never apply one file's offset to the other.

Helper scripts (they live outside the repo on purpose - this task must not add code to it):

```python
# render pages of the book to grayscale PNG at 130-140 dpi
import fitz
doc = fitz.open(r"...\The_Big_Book_of_Simulation_Modeling_M_z_library_sk,_1lib_sk,.pdf")
for p in range(first, last + 1):                      # 1-based
    pix = doc.load_page(p - 1).get_pixmap(dpi=130, colorspace=fitz.csGRAY)
    pix.save(r"%TEMP%\albk\pages\book_p%03d.png" % p)
```

```python
# text pages of AnyLogic 8 in Three Days (this one HAS a text layer)
import pypdf
r = pypdf.PdfReader(r"...\templates\anylogic-in-3-days.pdf")
print("".join(r.pages[i].extract_text() or "" for i in range(first - 1, last)))
```

Shell note for this machine: the VS Code terminal loses output on long commands. Run a pipeline that
writes its results to a file, then read the file; do not start a second command while the first is still
running, because that kills it.

## 1. Read and processed

| Source | Pages (printed) | Status |
|---|---|---|
| `anylogic-in-3-days.pdf` contents (manual p.5-6) | 5-6 | done |
| manual p.50-51: transition trigger types (timeout, rate, condition, message, internal) - includes the `1/rate` rule for `exponential` | 50-51 | done |
| manual p.83-84: probability-distribution table (`uniform`, `triangular`, `exponential( lambda, min )`, `normal`) and the Choose Probability Distribution button | 83-84 | done |
| manual p.7-12: modeling, analytical vs simulation, abstraction levels, three methods | 7-12 | done |
| book preface | 5-7 | done |
| book contents (all 16 chapters) | 9-18 | done |
| book ch.1 Modeling and simulation modeling | 25-32 | done |
| book ch.2.1 System dynamics (intro) | 38-39, 45 | done |
| book ch.2.2 Discrete event modeling | 45-49 | done |
| book ch.2.3 Agent based modeling | 49-55 | done |

Not yet read although inside those ranges: book p.33-37 (ch.1 review), p.40-44 (the SD example),
p.56 (ch.2 review). They are exercises/examples, not new concepts.

## 2. Next reading targets, in priority order

Priority is "changes what the generator does", not "interesting".

1. **book ch.8, Discrete events and Event model object (p.321-339)** - the only engine-level chapter.
   Read 8.1 "Discrete events" (p.321-323) and 8.2 "Event - the simplest low level model object"
   (p.324-334) first. It explains the event queue and may explain the pull protocol behind defect 4.
2. **book ch.15.3, Random number generators and reproducible experiments (p.583-588)** - closes the open
   `exponential(rate vs mean)` question (`randomness_and_statistics.md` section 5).
   *(Answered 2026-12-03 from the manual instead - see section 6 below. Read the chapter for the
   seed/replication material, not for this question.)*
3. **book ch.7, Designing state-based behavior: statecharts (p.287-320)** - needed before any statechart
   generation; 7.3 (triggers, guards, actions, p.294-304) first.
4. **book ch.4, How to build agent based models, field service example (p.142-194)** - the only complete
   walk-through of a model whose output is statistics and cost, including 4.7 optimisation (p.182-186).
5. **book ch.6, Multi-method modeling (p.240-286)** - only if a multi-paradigm request ever appears.
6. **book ch.11, Exchanging data with external world (p.430-467)** and **ch.12-14** (presentation, controls,
   3D, p.468-564) - low priority, nothing in the library supports them.
7. **manual p.132-246** (discrete-event job shop, pedestrian airport) - highest-value *manual* reading
   remaining, because both projects are in `templates/` and can be compared line by line with the actual
   `.alp`.

## 3. Cheaper alternative worth considering

`templates/anylogic-in-3-days.pdf` (AnyLogic 8, 251 pages, real text layer) covers the same three methods
against **the same reference projects** this repository owns (`market`, `JOB SHOP`, `Airoport`). For
version-accurate implementation knowledge it is a better source than a scanned AnyLogic 6 book, at roughly
1/50th the token cost per page, because it needs no image reading.

Suggested split for a future session: use the manual for *how AnyLogic 8 does it*, and the book for *why
the method is chosen*. Do not read the same topic twice from both.

## 4. Token accounting (approximate, this session)

| Activity | Estimate |
|---|---|
| toolkit recon, PDF probes, page rendering | small (text only) |
| 8 book contents pages read as images | ~10 k |
| 18 book content pages read as images | ~22 k |
| reading the 5 knowledge-pack files + `catalog/STRUCTURE.md` + `README.md` | ~18 k |
| writing the `knowledge/` files | ~18 k |
| 2026-12-03: text scan of the manual for `exponential`, page-header check, supermarket spec/probe grep | small (text only) |

Reading a scanned page costs roughly 1.2-1.5 k tokens, so a full 614-page read is out of the question; the
targeted-page approach above is the only workable one.

## 5. Rules for the next session

- Do not re-read anything listed in section 1.
- Do not read a page range "to be safe"; read the pages the TOC in `BOOK_STUDY_REPORT.md` section 1 points
  at.
- Save findings in the target file **before** moving to the next page range.
- Never transcribe a page you have not opened, and never cite a page number that is not in the contents
  index or in section 1 of this file.

## 6. Resolved questions

| # | Question | Answer | Evidence | Date |
|---|---|---|---|---|
| 1 | Does `exponential(x)` take a rate or a mean? | the **rate**: mean = `1/x` | `Manual-derived` manual p.50 (rate 0.2 -> mean 1/0.2 = 5 time units) and manual p.83 (signature `exponential( lambda, min )`); corroborated by `templates/smallfactory/smallfactory.alp` line 266 (`exponential( 1.0/10.0 )`, the division form); signature confirmed in the installed API reference `javadoc/com/anylogic/engine/UtilitiesRandom.html` | 2026-12-03 |
| 2 | Is the supermarket interarrival a unit defect? | no - it already writes `exponential(1.0/2.0)` (rate 0.5/min, mean 2 min) | `specifications/supermarket.md` s.2 lines 57-60, `generated/Supermarket/Supermarket.alp` line 729 | 2026-12-03 |
| 3 | What is the second argument of `exponential(lambda, min)`? | a truncation floor: samples below `min` are discarded and redrawn; `-infinity` means no limit | `Verified from the installed API reference`, `javadoc/com/anylogic/engine/UtilitiesRandom.html` (`min - the minimum x value ... truncated to return values above this`) | 2026-12-03 |

**Method, and why no probe was run.** The manual in `templates/` has a real text layer, so the answer came
from extracting its text with `pypdf` and reading the two pages that define the function, instead of from a
disposable model. The installed documentation was checked as well: the PLE ships the engine API reference as
HTML in `plugins/com.anylogic.engine_8.9.10.202609231424/javadoc/`, and
`javadoc/com/anylogic/engine/UtilitiesRandom.html` gives the signatures. Between the two, the documented
parameter meaning is answered without a probe; the runtime side stays `Manual-derived`, not observed on this
machine, and nothing in the repository depends on it.

**What stayed `Unverified`.** Nothing about the signature: the installed API reference
(`javadoc/com/anylogic/engine/UtilitiesRandom.html`) documents `exponential()`, `exponential(double lambda)`,
`exponential(double lambda, double min)` and the four-argument truncated form. What it does **not** document is
the mean: it calls `lambda` a "shape parameter" and never writes `mean = 1/lambda`. So the rate convention is
`Manual-derived` (manual p.50) with template corroboration, and is deliberately not promoted to
`Verified in AnyLogic` until a run observes it.

**Effect on the model files.** None. No `.alp`, no specification and no generator file was edited for this
answer; only the knowledge files and `.gitignore` changed.