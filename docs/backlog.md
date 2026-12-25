# Backlog

Questions worth an experiment, in no fixed order. Pick the one whose answer you are least sure of.

| Skill | Question | What would count as evidence |
|---|---|---|
| Problem formulation | Give an agent the same feature as a one-line request and as a precise spec. Which defects does the spec prevent, and which survive? | Defects found by one hidden test suite, over several runs of each |
| Verification and evaluation | How many deliberately planted bugs does an agent-written test suite catch? | Share of mutants caught, plus a reason for each one missed |
| Debugging and root cause | An agent hides one fault in a small service. Can you find the cause using only its logs and metrics? | Your written diagnosis compared with the sealed answer, and the number of wrong hypotheses |
| Architecture and abstraction | Build one small system with two different module boundaries, then apply the same three changes to both. Which boundary holds up? | Files touched and tests broken per change; choose the changes before building |
| Security and auth | After [001](../experiments/001-auth-layers/): replace its stand-ins with real Ory Kratos, Oathkeeper and Keto. Which predictions stop holding? | The same bugs and levels, plus every misconfiguration met along the way |
| Security and auth | How should command-line tools, API keys and AI agents get access without sharing a person's login? | What a stolen credential can reach, and for how long, under each design |
| Security and auth | In a multi-tenant API, which authorization design still blocks cross-tenant access when a developer forgets a check? | Requests that leak data after removing one check at a time |
| Distributed systems | A payment worker can crash at any step. Which designs never charge twice, and which never lose a charge? | Outcomes after a crash at every step, not at random ones |
| Distributed systems | What breaks when a lock holder pauses for longer than its lease? | Conflicting writes accepted, with and without fencing tokens |
| System thinking | When does adding a cache make an outage worse? | Database load after the cache is emptied, at several hit rates |

## Choosing well

A good question can surprise you, fits in one folder, and has an answer that would change a design decision. If you are already sure of the answer, skip it.

## Review point

After four finished experiments, reread the predictions. If they are not getting sharper, or no result has changed a decision in real work, change the format or stop.
