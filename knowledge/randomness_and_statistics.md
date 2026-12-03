# Randomness and statistics

Book chapter 15 ("Randomness in AnyLogic models", book p.565-588) has **not** been studied for this base;
its contents page structure is recorded in section 4 below. What is here comes from chapter 1-2 of the
book, the AnyLogic 8 manual, and repository evidence.

## 1. Distributions in the specification

`Book-derived` (book p.46): service and arrival times are usually drawn from probability distributions,
so the model is stochastic and needs a run length and/or replications before the output means anything.

**Rule** (`Engineering recommendation`): every distribution in a specification states three things - the
family, the parameters with their units, and the mean that the parameters imply. A parameter list without
the implied mean cannot be checked against utilisation or against a benchmark.

Worked example already in this repository:

| Field | Value | Implied mean |
|---|---|---|
| interarrival | exponential, 30 customers/hour | 2 minutes |
| service | triangular(min 2, mode 4, max 8) minutes | `(2 + 4 + 8) / 3 = 4.6667` minutes |
| servers | 3 cashiers, capacity 1 each | - |
| utilisation | - | `30 * 4.6667 / (60 * 3) = 0.7778` |

`Book-derived` (book p.30): the coefficient of variation of the service time is what separates `M/M/K`
from the rest. For `triangular(2,4,8)`, `C_s^2 < 1`, so the exponential-service formula **overstates**
the waiting time. That is why the supermarket benchmark is labelled an upper bound.

## 2. Seeds and reproducibility

`Verified from templates` (`catalog/STRUCTURE.md` section 10): every template's `SimulationExperiment`
uses `RandomNumberGenerationType = fixedSeed` with an explicit `<SeedValue>` (for example `11042023`).
`StopOption` is `Never` with `FinalTime = 100.0` in five of six templates.

**Correction 2026-12-03:** that is the *experiment* node only. Every `.alp` in `templates/` carries a
second `StopOption` at `/AnyLogicWorkspace/Model/RunConfiguration/ModelTimeProperties/StopOption`,
whose value is `Stop at specified time` in 7 of 7 files. Reading the tag by name therefore mixes two
opposite answers; read it by full path (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md`, P10). Nothing is
"invented" by writing `Stop at specified time` - the literal already exists in every template - but
which of the two nodes a run honours is still `Unverified`, so the generator must not write either
until the donor run described in `DONOR_ACQUISITION_GUIDE.md` section 12 reports the end-of-run clock.

`Engineering recommendation`: a generated model keeps `fixedSeed` and records the seed in
`GENERATED.md` and `VALIDATION.md`. A run whose seed is not recorded cannot be reproduced and therefore
cannot be cited.

Repository state: the supermarket sweep uses seeds `12345`-`12349`; `.clinerules` section 6 requires
`>= 10` before a mean is a result, so gate G2 needs five more seeds (`12350`-`12354`). This is
`ANYLOGIC_KNOWLEDGE.md` section 10 row 2, still open.

## 3. Replications, run length and warm-up

`Book-derived` (book p.46): the model "must be run for a certain time, and/or needs a certain number of
replications".

Two distinct requirements, often conflated (`Engineering recommendation`):

- **Run length** answers "is the horizon long enough for the question". A 480-minute supermarket run has
  a 30-minute empty start; the start-up transient is part of the reported average.
- **Replication count** answers "how precise is the mean". One run gives one sample of the daily average,
  no matter how long it is - unless the horizon contains many independent cycles and the statistics are
  reset.

`Verified in AnyLogic` / `ANYLOGIC_KNOWLEDGE.md` section 5: the Process Modelling Library has **no
warm-up flag**, so every statistic includes the empty start. A steady-state reading therefore needs a
longer run (960 minutes) with the last 480 taken from a time plot, not a "warm-up" parameter.

## 4. What chapter 15 covers (from its contents page, book p.18)

| Section | Pages |
|---|---|
| 15.1 Probability distributions: distribution functions, distribution fitting, custom (empirical) distributions | 565-570 |
| 15.2 Sources of randomness in the model: process models, agent-based models, agents randomly distributed in an area or over a set of locations, system dynamics, randomness in AnyLogic's simulation engine | 573-582 |
| 15.3 Random number generators, reproducible and unique experiments, the seed, reproducible experiment with a stochastic process model | 583-585 |

Reading priority for a future session: 15.3 first (it is the only part that changes how we run models),
then 15.1's "distribution fitting" (p.570) because it answers the question "where did this distribution
come from" that our specifications currently answer with an assumption register.

## 5. Open question in this base (`Unverified`)

**Resolved 2026-12-03 - the argument is the RATE, `mean = 1/argument`.** The paragraph below is kept for the
record, but its quotation of the supermarket specification was wrong and is superseded by this block.

Evidence (`Manual-derived`, read from the text layer of `templates/anylogic-in-3-days.pdf` with `pypdf`):

- manual p.50, transition trigger type *Rate*: "the time interval is drawn from an exponential distribution
  parameterized with the given rate. For example, if the rate is 0.2 the timeouts will have mean values of
  1/0.2 = 5 time units." The manual itself computes the mean as `1/rate`.
- manual p.83, probability-distribution table: signature `exponential( lambda, min )`, described as "the
  times between events in a Poisson process, i.e. when events occur independently at a constant average
  rate". The first parameter is named `lambda`, the rate.

Corroboration (`Verified from templates`): `templates/smallfactory/smallfactory.alp` line 266 writes
`exponential( 1.0/10.0 )` for a 10-minute mean - an AnyLogic-authored model divides by the mean to get the
rate.

What this changes:

- `exponential(2)` is a mean of **0.5** time units (rate 2 per unit); `exponential(0.5)` is a mean of 2.
- There is **no unit defect in the supermarket model**. `specifications/supermarket.md` s.2 (lines 57-60) and
  `generated/Supermarket/Supermarket.alp` line 729 both write `exponential(1.0/2.0)`, i.e. rate 0.5 per
  minute, mean 2 minutes, 30 customers/hour. The claim that "the specification writes `exponential(2)`" was a
  misquotation of this base, not a finding about the model.
- `MODELING_RULES.md` rule 6.5 is no longer `Unverified`; rules 6.6 and 6.7 were added with it.

Second argument, now closed too. The installed API reference
(`plugins/com.anylogic.engine_8.9.10.202609231424/javadoc/com/anylogic/engine/UtilitiesRandom.html`) declares
`exponential()`, `exponential(double lambda)`, `exponential(double lambda, double min)` and a four-argument
truncated form, and documents `lambda - the shape parameter`, `min - the minimum x value ... truncated to return
values above this`. So `min` is a truncation floor, not a second distribution parameter (`MODELING_RULES.md`
rule 6.7). Note what the API reference does **not** say: it calls `lambda` a *shape* parameter and never states
the mean, so it confirms the signature but not the rate convention. The rate convention rests on manual p.50
and on the template expression, and stays `Manual-derived` - not `Verified in AnyLogic`, because no run on this
machine observed it. Nothing in the repository depends on the runtime side of it.

Superseded text, kept for the record:

AnyLogic's `exponential(...)` takes the **rate**, not the mean, in the model's time unit. The supermarket
specification writes `exponential(2)` for a 2-minute mean at 30 customers/hour, which is only correct if
the argument is a rate in per-minute units (0.5). This has **not** been verified against AnyLogic in this
base.

**Action before the next model is generated**: run one experiment with `exponential(0.5)` and read the
observed mean interarrival. If it is 2 minutes, the rate convention is confirmed and must be written into
`MODELING_RULES.md`; if it is 0.5 minutes, the supermarket specification has a unit defect that changes
the whole benchmark. Do not assume either way.

## Related

- `simulation_fundamentals.md` section 4 - the analytical bounds
- `experimentation_and_kpis.md` - run length, seeds and KPI reporting
- `verification_validation.md` - what a run proves