# TelaioTech - assumptions register A1-A13

Stage 2A deliverable (Part 4). Written 2026-12-03. Provisional: every row is accepted **as an
assumption**, none of them is an assignment fact, and none may be quoted back to the professors as
if the document said it.

Source of the assignment text: `..\TelaioTech_Assignment\EN_TelaioTech Spa.pdf`, 8 pages, extracted
to text (24 704 characters). Quotations below are verbatim from that extraction.

Provenance note: the Stage 1 list was delivered in chat and is not stored in this repository, so
the numbering A1-A13 here is **re-derived from the source document in document order**. The
content of each row is what stands; if your copy of the Stage 1 message numbered them differently,
the rows still bind, only the labels move.

---

## 1. Assignment requirements - NOT assumptions

These are stated by the document and must never be "resolved" by a modelling choice.

| # | Requirement | Verbatim |
|---|---|---|
| R1 | Target throughput | "34 machines/month with no increase in headcount" (p.2) |
| R2 | Target lead time | "Average release-to-shipment lead time < 65 calendar days" (p.2) |
| R3 | Target quality | "Machines with at least one FAT rework < 8%" (p.2) |
| R4 | Target WIP | "Average WIP in plant < 75 equivalent machines" (p.2) |
| R5 | Calendar | "The plant operates one daily shift, Monday through Friday ... 8:00-17:00. The production calendar includes a lunch break from 12:00 to 13:00." (p.3) |
| R6 | Horizon | "For the AnyLogic simulation, consider an observation horizon of 12 months." (p.3) |
| R7 | Waiting times | "The reported waiting times must be used for VSM mapping and for analyzing process criticalities. Unless otherwise indicated, they must not instead be introduced into the simulation model as additional waiting times or deterministic delays. In the AnyLogic model, waiting resulting from the dynamics represented in the model, such as resource availability and queue formation, will emerge directly from the operation of the simulated system." (p.3) |
| R8 | Reference product | "a custom T720 machine is used as the reference product" (p.3) |
| R9 | Release rate | "The average release rate is approximately one order every five effective working hours (and therefore annual demand is approximately 408 custom T720 machines, equivalent to approximately 34 machines per month)." (p.4) |
| R10 | Assumption licence | "Where some operational details are not available, reasonable assumptions may be formulated, if necessary for the analysis, provided that they are clearly stated." (p.3) |

R7 is a **spec-schema requirement**, not a note: a generated model that inserts the document's
waiting times as delays is wrong even if it produces the target numbers. R10 is what makes this
register legitimate - the document asks for it.

---

## 2. The register

Status vocabulary is the repository's: `Assumption` (a decision taken because the document is
silent), `Conflict` (the document states two things that cannot both hold), `Open` (needs a run or
a donor to settle). Each row names what it changes if it is wrong.

| # | Ambiguity | Resolution as an assumption | Type |
|---|---|---|---|
| A1 | R9 gives the rate in "effective working hours", but the simulation clock runs continuously | Interarrival `exponential(1.0/5.0)` in **model hours**, drawn by a Source gated on the R5 calendar. The 12-month horizon is 8 760 clock hours, of which about 2 080 are working hours. | Assumption |
| A2 | Mix is "55% standard T720, 30% custom T720, 15% high-speed T950" (p.2) while demand and targets are custom-T720 specific | Model **only** custom T720 at 34/month. The mix is background, not an input. If the other 45% really load the same resources, capacity is understated. | Assumption |
| A3 | Clock semantics: calendar hours or effective working hours | Calendar hours, continuous clock, non-working time elapses. It is the only axis on which R2 (65 calendar days) and R6 (12 months) agree with R5. | Assumption |
| A4 | FAT rework rate vs the rework-type taxonomy: 15% of machines, but percentages over "100 non-conformities" | 15% of machines get **one** rework, and the 29/42/13/10/6 split applies **per rework**. See section 3 - highest impact in the list. | Conflict |
| A5 | After a rework, FAT is repeated: full test or partial? | Full FAT repeated (`triangular(14,18,22)`), because "FAT is repeated until the related non-conformity is closed" and no shorter duration is given. | Assumption |
| A6 | Opening the order loops back in 18% of cases: which activities repeat? | Both repeat (ERP update, then verification), i.e. the loop returns to the start of the stage; termination is geometric with p = 0.18 per pass. | Assumption |
| A7 | Kit check: 54% complete, otherwise shortage management - is it a loop? | Single pass: check -> (46%) shortage activity -> next stage. Only the 18% order-data loop repeats, because only that sentence says "until". | Assumption |
| A8 | Shared people: one planner does three activities; the 5 pre-assembly operators also do leak rework; assemblers, electricians, automation technicians and testers each absorb their own rework type | One `ResourcePool` per department, used by both the main stage and its rework branch. Capacity = the stated headcount. | Assumption |
| A9 | R7 suppresses all waiting times, yet the document reports 9 days for shortage management and 2 days for rework | No waiting time enters the model anywhere. Long waits must emerge from the calendar plus resource contention. If lead time lands far above 65 days, re-check this row before touching any distribution. | Assumption |
| A10 | Booth maintenance counted in "cycles", where a suspension splits one operation into two cycles | Native mapping: `Downtime` trigger "Cycles between occurrences" = `uniform_discr(1,3)`, with the Service on a suspending preemption policy so a shift end really adds a cycle. See section 4. | Conflict |
| A11 | "One stoppage every 3 months" - calendar or working time? | Calendar: 2 190 hours between failures. The working-time reading is about 510 hours, i.e. 4.3x more failures. | Assumption |
| A12 | WIP is "< 75 **equivalent** machines", lead time is in calendar days | WIP = entities between release and shipment, weight 1.0 for custom T720 (single product, so no weighting is possible). Lead time = (exit time - release time) / 24. | Assumption |
| A13 | Initial condition and warm-up for a 12-month run | Plant starts empty at t = 0, no warm-up, and any sensitivity run reports the last 6 months separately. | Open |

On A13: with the plant empty at t = 0, the first machines see an unrealistically short lead time.
The repository rule is that a stochastic claim needs `>= 10` replications (`.clinerules` 6), so the
warm-up question costs a second reading of the same 10 runs, not 10 more runs.

---

## 3. A4 in detail - the two readings of the rework data, and why they differ by 6.7x

The document says two things that cannot both be true without a choice:

> When defects or anomalies are detected (15% of cases), the machine undergoes a specific rework
> intervention ... The analysis of 100 non-conformities detected during FAT shows a heterogeneous
> composition of problems. (p.7)

The split is 29 wiring / 42 mechanical / 13 software / 10 pneumatic-hydraulic / 6 documentation, and
it sums to 100 non-conformities. But only 15 machines in 100 reach rework. So the 100
non-conformities were recorded on about 15 machines, i.e. **6.67 non-conformities per failing
machine** - or the 15 % and the 100 describe two different populations and one rework per machine
was intended.

Mean durations of the document's own distributions (triangular mean = (a + b + c) / 3, uniform mean
= (a + b) / 2):

| Rework type | Distribution | Mean | Share of non-conformities |
|---|---|---|---|
| wiring / labelling | triangular(6, 9, 12) | 9 h | 29 % |
| mechanical misalignment | triangular(8, 12, 16) | 12 h | 42 % |
| software parameter | uniform(3, 7) | 5 h | 13 % |
| pneumatic / hydraulic leak | triangular(4, 6, 8) | 6 h | 10 % |
| test documentation | uniform(3, 5) | 4 h | 6 % |

Expected rework time per non-conformity = `0.29*9 + 0.42*12 + 0.13*5 + 0.10*6 + 0.06*4 = 9.14 h`.

| Reading | Rework hours per machine | Repeated FAT hours per machine | Tester load per machine |
|---|---|---|---|
| One rework per failing machine (this register) | `0.15 * 9.14 = 1.37 h` | `0.15 * 18 = 2.70 h` | `18 + 2.70 = 20.7 h` |
| 6.67 reworks per failing machine | `0.15 * 6.67 * 9.14 = 9.14 h` | `0.15 * 6.67 * 18 = 18.0 h` | `18 + 18.0 = 36.0 h` |

The second reading multiplies both the rework load and the repeated-FAT load by 6.67, and it changes
the answer to "is the plant able to ship 34 machines a month at all". This is why A4 is the row to
argue about before the model is trusted, and why it is recorded as a `Conflict` rather than an
`Assumption`.

`Inferred` consequence from the document's own means and R5, worth knowing before any run: with
2 080 working hours per person-year, two testers provide 4 160 h, while 408 machines a year need
`408 * 18 = 7 344 h` of first FAT alone - 176 % of the testers. Painting needs
`408 * 8 = 3 264 h` against 2 080 h for the single booth - 157 %. Electrical needs
`408 * 44 = 17 952 h` against `4 * 2 080 = 8 320 h` for four electricians - 216 %. Testers, the
paint booth and the electricians are over capacity **before any rework is added**. That is a result
about the case, not a defect of the model, and it is the reason the target is stated as "with no
increase in headcount".

## 4. A10 in detail - what "a cycle" costs

The rule, verbatim (p.5):

> For counting routine maintenance, each period of booth operation following the acceptance of a
> machine is considered a cycle. If processing is suspended at the end of the shift or for a break,
> the period of work already started is counted. When the booth resumes the same operation, the
> resumed period is also counted as an additional cycle. Therefore, an operation spanning two
> shifts contributes two cycles to the count that determines the next maintenance intervention.

Consequences, all `Inferred` from the rule and R5:

1. The trigger is `uniform_discr(1,3)`, mean **2 cycles**, each followed by 0.5 h of maintenance.
2. A painting operation is `uniform(6,10)`, mean 8 h, against an 8-hour working day broken at
   12:00-13:00. Almost every operation is split at least once: one started at 08:30 is interrupted
   at 12:00 and resumed at 13:00, so it contributes **2 cycles** by itself.
3. Cycles per machine therefore land near 2, which means maintenance roughly **every machine** and
   about `0.5 h * 408 = 204 h` of booth downtime per year. Counting one cycle per machine instead
   gives every second machine and 102 h - a 2x difference on a resource already at 157 % load.
4. The mechanism that makes the count grow is the suspension. With the stock `PP_NO_PREEMPTION` on
   the Service block the operation is never suspended (`SHIFT_AWARE_PROCESSING.md` section 2), the
   count is 1 per machine, and the model quietly implements the **wrong** maintenance rule.

Native implementation, `Verified from the library declaration`: the `Downtime` element's
`cyclesBetweenOccurrences` trigger ("Cycles between occurrences") counts "each cycle of servicing
other agents of any type" and states that "suspending servicing work because of preemption increases
the number of cycles". That is the rule above, natively, once the Service block is configured for
suspension.

Two things stay `Unverified` and are settled by the donor run described in
`DONOR_ACQUISITION_GUIDE.md` section 12: whether a mid-operation suspension increments the counter
by exactly one, and whether the resumed period resumes the remaining time or restarts it.

Stage 2B (2026-12-03) settled neither. The donor project was inspected and found to be an empty file
- created, compiled and saved with zero elements - so there was no booth, no schedule and no
`Downtime` to observe (`DONOR_ACQUISITION_GUIDE.md` section 15). A10 therefore keeps its `Conflict`
status, the 204 h against 102 h figures above remain `Inferred` from the assignment rule plus the
library declaration, and no number in this register has been replaced by a measurement.

## 5. How each row gets closed

| Row | Closed by |
|---|---|
| A1, A3 | the first 12-month run: if throughput lands near 34/month and lead time near 65 days, the clock convention is consistent |
| A2 | one sentence in the final report: "the model represents the custom T720 stream only" |
| A4, A5 | a written decision from the professors; until then both readings are costed in section 3 |
| A6, A7 | the spec text; both are pure flowchart shapes and visible in the model |
| A8 | a headcount table in the report, one row per `ResourcePool` |
| A9 | a check that no `Delay` value equals a documented waiting time |
| A10, A11 | the donor run (`DONOR_ACQUISITION_GUIDE.md` section 12) plus `SHIFT_AWARE_PROCESSING.md` |
| A12 | the KPI definition in the report, with the `/24` conversion stated |
| A13 | 10 replications, last 6 months reported separately |

**No row was closed on 2026-12-03 (Stage 2B).** The donor run that the last two rows depend on did not
happen: the project exists but holds no elements, so the register is unchanged from Stage 2A. Rows
A1, A3 and A13 need a 12-month TelaioTech run, which is a later stage and not part of donor
acquisition; A10 and A11 need the donor. One unplanned result of the inspection does touch the run
mechanics rather than the register: at the editor default (`realTimeScaled`, scale `1.0`) a 12-month
horizon takes a year of wall clock, so the first TelaioTech run must set Execution mode = **As fast as
possible** (`SHIFT_AWARE_PROCESSING.md` section 6).

## Related

- `SHIFT_AWARE_PROCESSING.md` - the AnyLogic mechanics behind A10
- `DONOR_ACQUISITION_GUIDE.md` - the project whose run closes A10, A11 and the stop-condition row
- `MODELING_RULES.md` - the standing rules this register must not contradict
- `..\TelaioTech_Assignment\EN_TelaioTech Spa.pdf` - the source of every quotation above
