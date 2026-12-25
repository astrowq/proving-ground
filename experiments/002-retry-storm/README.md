# 002: Retry storm

**Status:** Awaiting prediction

## Question

A service stops for 10 seconds, then comes back at full capacity. Clients time out and retry. Which retry policies let it recover, and how quickly?

This decides what a default retry policy should look like in a client library.

## Setup

`sim.py` simulates one service with a single first-come, first-served queue.

| Parameter | Value |
|---|---|
| Workers | 10 |
| Mean service time | 100 ms, so capacity is about 100 requests/s |
| Incoming load | 80 new requests/s |
| Client timeout | 1 s per attempt |
| Outage | From t=30 s to t=40 s; requests queue but none start |
| Arrivals stop | t=180 s |

Five policies face the same sequence of new requests:

| Policy | Attempts | Wait before retrying |
|---|---|---|
| `none` | 1 | n/a |
| `immediate` | up to 4 | None |
| `backoff` | up to 4 | 0.5 s, 1 s, 2 s |
| `backoff+jitter` | up to 4 | Random, from zero up to the backoff value |
| `backoff+jitter+budget` | up to 4 | As above, but retries are capped at about 10% of new requests, across all clients |

A service counts as recovered from the first 5-second window after the outage in which at least 95% of new requests succeed, provided every later window does too.

Assumptions: the server does not know when a client gives up, so it still processes abandoned attempts. The queue has no limit. Work already running when the outage starts is allowed to finish. New requests keep arriving at the same rate however badly the service is doing.

## Prediction

_Human only. Commit this before the first run._

| Policy | Recovers? | Roughly when? |
|---|---|---|
| `none` | | |
| `immediate` | | |
| `backoff` | | |
| `backoff+jitter` | | |
| `backoff+jitter+budget` | | |

- Why:
- Confidence (0–100%):
- What result would prove me wrong:

## Run

```bash
make test  # safe before predicting: checks the simulator, not the answer
make run   # shows the answer
```

## Result

_Command, commit and output._

## Explanation

_Human only._

- What happened, and the mechanism behind it:
- Where my prediction was wrong:
- What I would do differently in a real design:
- What this experiment cannot tell me:

## Then try

Predict each one before changing `sim.py`:

- What is the lowest incoming load at which your answer changes?
- What if the server drops requests that have already timed out?
- What if the outage lasts 1 second instead of 10?
