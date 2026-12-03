# Experimentation and KPIs

## 1. What a discrete-event model should report

`Book-derived` (book p.46) - the standard output list of the method. Use it as the KPI menu:

| KPI | Population it is measured over | Notes |
|---|---|---|
| utilisation of resources | each resource (pool) | `ResourcePool` reports it (`book p.47`) |
| time spent in the system | each finished entity | timestamp at entry, compare at exit (`book p.47`) |
| waiting times | each entity that waited | must state *which* queue holds the wait (`queues_resources_routing.md` s.1) |
| queue lengths | each queue, over time | report max and time-average, not just final |
| system throughput | finished entities over the window | needs the window stated |
| bottlenecks | the resource with the highest utilisation | one run is not enough (`queues_resources_routing.md` s.4) |
| cost of processing | depends on the cost model | out of scope here |

`Engineering recommendation`: the supermarket's KPI table (`ANYLOGIC_KNOWLEDGE.md` section 5) mixes
entity-level statistics (waiting time per customer) with system-level ones (arrivals, average number in
system). Both are legitimate, but a mean over customers is not the same as a time average over the run,
and the specification must say which one it means.

## 2. Experiment configuration as it exists in this library

`Verified from templates` (`catalog/STRUCTURE.md` section 10):

```
<Experiments>
  <SimulationExperiment ActiveObjectClassId="1728052131405">
    <Name><![CDATA[Simulation]]></Name>
    <RandomNumberGenerationType>fixedSeed</RandomNumberGenerationType>
    <SeedValue>11042023</SeedValue>
    <ModelTimeProperties>
      <StopOption>Stop at specified date</StopOption>
      <FinalTime>28800.0</FinalTime>
    </ModelTimeProperties>
  </SimulationExperiment>
</Experiments>
```

- `ActiveObjectClassId` must equal the `<Id>` of an existing class - this is a level-1 gate.
- Every template uses `fixedSeed`; `StopOption` is `Never` with `FinalTime = 100.0` in five of six.
  - **Correction 2026-12-03:** that sentence describes only the *experiment* node. Each `.alp` also
    carries a second `StopOption` at `/AnyLogicWorkspace/Model/RunConfiguration/ModelTimeProperties/`,
    which is `Stop at specified time` in 7 of 7 files. Always read `StopOption` by full XML path -
    see `ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P10. Which node governs a run is `Unverified`.
- `<FinalTime>` is in the model's `<ModelTimeUnit>` (`Second`, `Minute`, ...). Changing the unit without
  rescaling `FinalTime` silently changes the horizon by a factor of 60.

`Manual-derived` (manual p.119-131, 182-186): the manual's own experiment ladder is parameter variation,
calibration, and the optimiser. AnyLogic 8 supports all three as separate experiment types; **this
library contains only `SimulationExperiment`**, so generating another experiment type is out of scope
(`Unverified`).

## 3. Seeds, replications, and the reporting rule

- `Engineering recommendation`: a run is identified by (model, seed, stop time, unit, parameter set).
  Anything less is not reproducible.
- `.clinerules` 4.6/6: `>= 10` replications before a mean is a result. A 5-seed sweep is a demonstration.
- Report the *number of replications* next to every mean, and the *bound* it is compared to.

Supermarket example: benchmark `Wq = 4.28 min`, `Lq = 2.14` are **upper bounds** (the analytic formula
assumes exponential service; our service is triangular with `C_s^2 < 1`). A run that lands *below* the
bound is expected; a run *above* it is a finding worth reporting, not automatically an error.

## 4. Parameter and warm-up traps in this repository

- `Verified in AnyLogic` / `ANYLOGIC_KNOWLEDGE.md` section 5: the requested 30-minute warm-up of the
  supermarket is **not implemented** - the Process Modelling Library has no warm-up flag. Every statistic
  includes the empty start.
- `ANYLOGIC_KNOWLEDGE.md` section 10 row 1: `.clinerules` 4.1 requires hours as the time unit for the
  TelaioTech line, while the supermarket runs in minutes. Recorded as an open discrepancy; a generated
  model must state its unit in `GENERATED.md` and in the spec header.
- `ANYLOGIC_KNOWLEDGE.md` section 10 row 3: the gate table in `.clinerules` section 6 lists lead time,
  WIP, throughput and rework; the supermarket reports waiting time, utilisation, queue length and
  per-lane share. Adding supermarket rows to that table is an open action.

## 5. Reporting template

`Engineering recommendation` - a result line is only acceptable in this shape:

```
<model>, <n> replications, seeds <list>, stop at <t> <unit>, warm-up <none|t0>:
<kpi> = <mean> +/- <range>, benchmark <value> (<upper bound|target>), <verdict>
```

and the verdict is one of: *within bound*, *above bound - investigate*, *not comparable (assumptions
differ)*.

## 6. Warm-up, quantified on a real model (2026-12-03)

The repository's rule used to be "the PML has no warm-up flag, so say so". TelaioTech AS-IS shows what
that costs and how to report around it. `Verified in AnyLogic` + `Run arithmetic`.

**The problem, in numbers.** A plant that starts empty, 8 760 h horizon, saturated constraint:

| Reading | Run A | Run B | Why it is what it is |
|---|---|---|---|
| cumulative lead time, calendar days | 82.61 | 120.32 | mean over a run that begins with an empty plant; never settles |
| benchmark | 89.5 | 89.5 | accept 80.6-98.5 |
| WIP at year end | 170, still rising | 245, still rising | arrivals 402-411/year, shipments 232-166/year |
| Little's law on the marginal rate | 170 / 0.0278 = 6 116 h = 255 days | see `troubleshooting.md` S4 | the truth for a machine that enters now |

Run A's 82.61 sits *inside* the benchmark band while the model is 26 % wrong on throughput. That is the
whole danger: a cumulative mean over a start-up transient can land in the band for the wrong reason.

**The weekly series is what makes it visible.** Shipped machines at the probes
(t = 168, 1 680, 3 360, 5 040, 6 720, 8 736 h): `0, 34, 80, 127, 176, 232`. Marginal rate over the last
2 016 h = 56 machines / 2 016 h = 243/year against arrivals of 402/year. A rate that differs from
arrivals by 40 % cannot have a stable mean, and a stable WIP.

**Three reporting options, in order of preference**:

1. **Discard a warm-up window.** For this model about 12 weeks: the plant needs roughly one lead time
   to fill, and the marginal rate is still rising at week 12. Report the mean over the remaining weeks
   and say so. The PML has no flag, so the window is applied at *reading* time - keep every probe and
   recompute from the series, never from the model's own accumulator.
2. **Start with the WIP the plant would have.** About 102 machines for this specification. This removes
   the transient rather than discarding it, and it changes what the experiment measures, so it must be
   stated as a modelling decision (assumption A13).
3. **Quote the Little's-law figure for a machine entering now** (`WIP / throughput rate`) and label it
   "post-warm-up estimate"; do not mix it with the model's cumulative accumulator.

**Rule**: every reported average states (a) the window it covers, (b) whether that window includes the
empty start, and (c) the marginal rate over the last quarter. A report with a mean and no window is not a
result (`MODELING_RULES.md` 8.9).

For an unsaturated system, none of this bites: a model whose throughput equals its arrival rate settles
and the cumulative mean converges. **Warm-up matters in proportion to utilisation**, which is why it is a
constraint question and not a statistics footnote.

## Related

- `randomness_and_statistics.md` - distributions and seeds
- `verification_validation.md` - the levels of proof
- `MODEL_VALIDATION_CHECKLIST.md` - the pre-publication list