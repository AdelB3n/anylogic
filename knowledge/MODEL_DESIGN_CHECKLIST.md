# Model design checklist

Run this before writing a specification, and again before generating anything. Each item names the
knowledge file that explains it.

## A. The question

- [ ] The specification states the decision the model must support, not only the process it describes.
      (`conceptual_modeling.md` s.1)
- [ ] The abstraction level follows from that decision. If not, the model is either too detailed or too
      coarse. (`conceptual_modeling.md` s.1)
- [ ] The decision unit is named: customer, household, lot, machine, order. (`agent_based_modeling.md` s.2)
- [ ] Every KPI in the specification is named, with its population and time window.
      (`experimentation_and_kpis.md` s.1)

## B. The paradigm

- [ ] Is there a process flow of distinguishable entities competing for resources? -> discrete event.
      (`discrete_event_modeling.md`)
- [ ] Is there no visible process flow, but individual objects whose behaviour is known? -> agent based.
      (`agent_based_modeling.md` s.1)
- [ ] Is a virtual entity needed to make the sequence of operations causal? That is the signal the process
      paradigm is being strained. (`Book-derived`, book p.47)
- [ ] Does the state of the system feed back into arrivals or service (queue length discouraging
      arrivals)? Say it explicitly. (`Book-derived`, book p.38)
- [ ] Does the model need more than one paradigm? If yes, stop: multi-method generation is out of scope.
      (`multimethod_modeling.md` s.3)

## C. The library

- [ ] Every block class the design needs appears in `catalog/STRUCTURE.md` section 12. If one does not,
      the deliverable is a blocked plan (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P13), not a workaround.
- [ ] `Service` is not available -> the service is `Seize -> Delay -> Release`.
      (`catalog/STRUCTURE.md` section 13)
- [ ] `SelectOutput` is not available from templates -> plan a run before believing the route. Gate G1
      (passed 2026-12-03) verified the two supermarket instances, not the class.
      (`ANYLOGIC_IMPLEMENTATION_COOKBOOK.md` P6)
- [ ] Every port used appears in the vocabulary table. (`catalog/STRUCTURE.md` section 6)

## D. Resources and queues

- [ ] For every queue: which block holds the waiting agents, and is its capacity bounded?
      (`queues_resources_routing.md` s.1)
- [ ] For every resource: capacity, and whether one shared queue or one queue per server is intended.
      (`discrete_event_modeling.md` s.3)
- [ ] For every routing rule: is it total (a decision for every reachable state) and does it read the
      complete waiting population?
- [ ] Utilisation target computed from arrival rate x mean service time / servers, and stated in the spec.
      (`simulation_fundamentals.md` s.4)

## E. Randomness

- [ ] Every distribution states family, parameters, units and the implied mean.
      (`randomness_and_statistics.md` s.1)
- [ ] The unit of every parameter matches the model time unit (`Second` / `Minute` / `Hour`).
      (`experimentation_and_kpis.md` s.2)
- [ ] Seed, run length and replication count are stated; `>= 10` replications for any reported mean.
- [ ] Warm-up: either implemented explicitly (longer run, statistics taken from a window) or declared
      absent. The Process Modelling Library has no warm-up flag. (`randomness_and_statistics.md` s.3)

## F. Before generating

- [ ] The closest template is chosen by actual structure, not by its folder name.
- [ ] Deviations from that template are listed and numbered (D1, D2, ...).
- [ ] Assumptions are numbered (A1, A2, ...) and each names its consequence if wrong.
- [ ] The expected benchmark and its direction (upper bound / target / not comparable) are written down.
      (`simulation_fundamentals.md` s.4, `experimentation_and_kpis.md` s.3)

## Related

- `MODEL_VALIDATION_CHECKLIST.md` - run after generation
- `MODELING_RULES.md` - the same content as rules with sources