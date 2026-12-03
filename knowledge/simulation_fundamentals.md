# Simulation fundamentals

Status vocabulary: see `README.md` in this directory. Page numbers are printed page numbers, not
PDF page numbers (the PDF is offset by one: PDF page = printed page + 1).

## 1. What a model is

`Book-derived` (book p.25): modeling is one of the ways to solve problems that appear in the real
world; when experimenting with the real object is too expensive, dangerous or impossible, we build a
model of the real system - its representation in a modeling language. **That process assumes
abstraction: we throw away the details we think are irrelevant and keep what we think is important.
The model is always less complex than the original system.**

Two consequences the author insists on:

- `Book-derived` (book p.26): *building* the model - mapping the real world to the world of models,
  choosing the abstraction level and the modeling language - is the least formalised part of the
  whole process, "still more an art than a science".
- `Book-derived` (book p.26): the whole activity is about finding the way from problem to solution
  through a risk-free world where mistakes can be undone.

**Engineering consequence for this repository:** a generated model is a *representation of the
specification*, not the system. When a run disagrees with the spec, the first question is which
assumption the spec left implicit, not which block to change.

## 2. Types of models

`Book-derived` (book p.26-27, Figure 1.2): mental models, boxes-and-arrows diagrams, physical models,
formulas on paper, spreadsheets, computer simulation models. An org chart is a model. A model
railroad is a model. A spreadsheet is a model. They differ in what they can express, not in whether
they "are" models.

`Manual-derived` (manual p.7-8): same taxonomy, same conclusion - a model uses a modeling language to
represent the real system, and the abstraction step is what makes it useful.

## 3. Analytical vs simulation modeling

`Book-derived` (book p.27-29):

- Spreadsheet/analytic modeling links inputs to outputs through formulas: `Y = f(X)`. It is
  excellent for static dependencies.
- There is a large class of problems where the analytic solution does not exist or is very hard to
  find. It includes dynamic systems featuring **non-linear behaviour, "memory", non-intuitive
  influences between variables, time and causal dependencies, all of that combined with uncertainty
  and a large number of parameters.**
- The textbook example is fleet optimisation: vehicle availability at a location, date and time
  depends on a *sequence of events*, so answering "where do I send the idle vehicle" requires
  analysing future event sequences. No closed form exists.
- `Book-derived` (book p.29): **a simulation model is always an executable model.** Running it builds
  a trajectory of the system's state changes. Think of it as a set of rules that say how to obtain the
  next state from the current state - differential equations, statecharts, process flowcharts,
  schedules. Outputs are produced and observed *as the model runs*.
- `Book-derived` (book p.29): people with a spreadsheet background try to model dynamic systems in
  Excel, end up re-implementing a simulator, and the result is slow, unmaintainable and discarded.

`Manual-derived` (manual p.10-11) lists six advantages of simulation, three of which matter for us:
the model structure naturally reflects the system structure; measurements and statistics can be added
at any time; animation supports demonstration, **verification and debugging**.

## 4. The limits of analytical modeling: queuing theory

This is the part of the text that lets us sanity-check any output, so it is reproduced in full.

`Book-derived` (book p.29-30): queuing theory addresses average queue length, waiting-time
distribution and server utilisation. Single cashier, arrivals at rate `lambda` per hour, service rate
`mu` per hour (mean service time `1/mu`). The simple formulas rest on **two assumptions**: a Poisson
arrival stream, and **exponentially distributed service time**.

`Book-derived` (book p.30-31): the Poisson assumption is often acceptable; the exponential service
assumption usually is not, because real service has a non-zero minimum, a dominant mode and sometimes
a second peak. Relaxing it costs the closed form: `M/G/1` needs the Pollaczek-Khinchine formula;
`M/M/K` formulas exist **only** for exponential service; **`M/G/K` has no analytic solution at all**;
"any further complication of the bank service process does not have an analytic solution".

`Book-derived` (book p.32, Figure 1.6) - the four rows, as printed:

| Case | Formula |
|---|---|
| `M/M/1` | utilisation `rho = lambda / mu`; `W = rho / (mu - lambda)`; `L = lambda * W` (Little's law) |
| `M/G/1` | `W = lambda (1 + C_s^2) / (2 mu^2 (1 - rho))`, `C_s` = coefficient of variation of service time |
| `M/M/K` | `W = P / (K mu (1 - rho))` with `P` and `P_0` as printed |
| `M/G/K` | analytic solution does not exist |

`Book-derived` (book p.32, footnote): the utilisation and Little's-law formulas "are valid for all
cases" - only the waiting-time formulas depend on the distribution.

### How to use this in practice

1. Any reported utilisation must satisfy `rho = arrival rate * mean service time / servers`. If it
   does not, the model structure is wrong, not the statistics. This is exactly the check recorded in
   `VALIDATED_PATTERNS.md` section B (`0.7778` for the supermarket).
2. A waiting time can only be compared with a formula when the arrival process really is Poisson and
   the service really is exponential. For `triangular(2,4,8)` service the closed form does not apply.
3. `C_s^2 < 1` means less variability than exponential, so **the analytic `M/M/K` waiting time is an
   upper bound**, not a target. The supermarket benchmark (`Wq = 4.28 min`, `Lq = 2.14`) is recorded
   as an upper bound for exactly this reason.

## 5. Determinism, randomness, and why one run proves nothing

`Book-derived` (book p.46): service times and arrival times are usually drawn from probability
distributions, therefore discrete-event models are stochastic themselves, "which means that a model
must be run for a certain time, and/or needs a certain number of replications, before it produces a
meaningful output".

`Manual-derived` (manual p.12): a simulation model is stochastic, so a single run is one sample.

Repository rule that follows: `.clinerules` section 4.6/6 requires `>= 10` replications before a mean
is reported as a result; a 5-seed sweep is a demonstration (`ANYLOGIC_KNOWLEDGE.md` section 10 row 2
is the open discrepancy for the supermarket).

## 6. What this means for the generator

- A model that runs is not a model that is right. Keep the three proofs separate: static gates
  (`python tools/build_supermarket.py --check`) prove structure, a run proves behaviour, a
  replication set proves a number. Nothing proves all three at once.
- Do not promise a "validated model". Promise: structurally gated, opened in AnyLogic 8.9, run with
  seed X, compared against a stated bound - and say which of those actually happened.

## Related

- `conceptual_modeling.md` - the abstraction-level decision that precedes all of this
- `randomness_and_statistics.md` - distributions and replications in AnyLogic terms
- `verification_validation.md` - the gate ladder used in this repository
