# AnyLogic generator project log

Append new dated entries. Do not rewrite history; correct mistakes with a new entry.

## 2026-12-02 — Knowledge pack created from conversation

### Environment
- AnyLogic 8.9.10 Personal Learning Edition.
- Development environment: VS Code with Cline.
- Laptop: Intel Core i7-1265U, 32 GB RAM, no dedicated GPU.

### Existing reference projects
Airport, JOB SHOP, market, smallfactory. These were already supplied during the teaching phase.

### ProductionLine / JOB SHOP generation
Observed:
- Generated model opened in AnyLogic.
- Initial build errors: five duplicate connector names and unresolved `SourceDeliveryTrucks`.
- Runtime source-port blockage was reported in a subsequent run.
- Another run reached the PLE cap of 50,000 dynamically created agents.
- User stated the PLE cap did not need fixing for that test.

### Supermarket generation
Specification used:
- 480-minute simulation.
- 30 customers/hour, exponential interarrival mean 2 minutes.
- Three cashier counters.
- Triangular service time (2, 4, 8 minutes).
- Shortest-queue routing with random tie-breaking.

First observed run:
- Checkout 1 utilization approximately 99%.
- Checkouts 2 and 3 utilization 0%.
- Routing defect suspected.

Cline investigated SelectOutput serialization and proposed using a genuine AnyLogic-authored donor. The exact root cause should remain marked as unverified unless later confirmed by a controlled donor test.

Final screenshot observed:
- Simulation status: Finished.
- 233 customers arrived.
- 84, 78, and 65 customers completed through the three checkout lanes.
- Cashier utilization displayed as 81%, 77%, and 63%.
- Six customers appear to remain in the system at the displayed end time.

Interpretation:
- All three lanes were active in this run.
- This is evidence of working routing for this run, not proof of universal correctness or full statistical validation.

### Cline resource issue
A previous Cline task spawned too many agents and consumed approximately 20 GB RAM and 95% CPU, making Windows/VS Code unresponsive.

Permanent operating rule:
- One agent only.
- No parallel agents/subagents.
- Sequential bounded tasks.
- Avoid full workspace scans and repeated analysis.
