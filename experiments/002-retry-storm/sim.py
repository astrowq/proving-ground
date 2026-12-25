"""Discrete-event simulation of client retries around a server outage."""

import heapq
import itertools
import random
from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Policy:
    name: str
    max_attempts: int = 1
    base_delay: float = 0.0
    jitter: bool = False
    budget_ratio: float | None = None
    budget_burst: float = 10.0

    def delay(self, failed_attempts: int, rng: random.Random) -> float:
        ceiling = self.base_delay * 2 ** (failed_attempts - 1)
        return rng.uniform(0, ceiling) if self.jitter else ceiling


@dataclass(frozen=True)
class Config:
    workers: int = 10
    mean_service: float = 0.1
    arrival_rate: float = 80.0
    timeout: float = 1.0
    outage_start: float = 30.0
    outage_end: float = 40.0
    horizon: float = 180.0
    seed: int = 1


@dataclass
class Request:
    arrived: float
    attempts: int = 0
    outcome: str | None = None


@dataclass
class Attempt:
    request: Request
    sent: float
    open: bool = True


@dataclass
class Result:
    requests: list[Request] = field(default_factory=list)
    queue_waits: list[float] = field(default_factory=list)

    @property
    def attempts(self) -> int:
        return sum(r.attempts for r in self.requests)

    def success_rate(self, start: float, end: float) -> float:
        window = [r for r in self.requests if start <= r.arrived < end]
        if not window:
            return 0.0
        return sum(r.outcome == "ok" for r in window) / len(window)


POLICIES = [
    Policy("none"),
    Policy("immediate", max_attempts=4),
    Policy("backoff", max_attempts=4, base_delay=0.5),
    Policy("backoff+jitter", max_attempts=4, base_delay=0.5, jitter=True),
    Policy(
        "backoff+jitter+budget",
        max_attempts=4,
        base_delay=0.5,
        jitter=True,
        budget_ratio=0.1,
    ),
]


def simulate(policy: Policy, config: Config = Config()) -> Result:
    # Separate streams keep the new-request sequence identical across policies.
    arrivals = random.Random(f"{config.seed}-arrivals")
    service = random.Random(f"{config.seed}-service")
    jitter = random.Random(f"{config.seed}-jitter")

    result = Result()
    events: list = []
    order = itertools.count()
    queue: deque[Attempt] = deque()
    idle = config.workers
    tokens = policy.budget_burst

    def schedule(time, kind, payload=None):
        heapq.heappush(events, (time, next(order), kind, payload))

    def start_work(now):
        nonlocal idle
        if config.outage_start <= now < config.outage_end:
            return
        while idle and queue:
            attempt = queue.popleft()
            idle -= 1
            result.queue_waits.append(now - attempt.sent)
            duration = service.expovariate(1 / config.mean_service)
            schedule(now + duration, "finish", attempt)

    def send(request, now):
        request.attempts += 1
        attempt = Attempt(request, now)
        queue.append(attempt)
        schedule(now + config.timeout, "timeout", attempt)
        start_work(now)

    schedule(arrivals.expovariate(config.arrival_rate), "arrive")
    schedule(config.outage_end, "restore")

    while events:
        now, _, kind, payload = heapq.heappop(events)

        if kind == "arrive":
            if now >= config.horizon:
                continue
            schedule(now + arrivals.expovariate(config.arrival_rate), "arrive")
            if policy.budget_ratio is not None:
                tokens = min(policy.budget_burst, tokens + policy.budget_ratio)
            request = Request(now)
            result.requests.append(request)
            send(request, now)

        elif kind == "retry":
            send(payload, now)

        elif kind == "restore":
            start_work(now)

        elif kind == "finish":
            idle += 1
            if payload.open:
                payload.open = False
                payload.request.outcome = "ok"
            start_work(now)

        elif kind == "timeout" and payload.open:
            payload.open = False
            request = payload.request
            allowed = request.attempts < policy.max_attempts
            if allowed and policy.budget_ratio is not None:
                allowed = tokens >= 1
                tokens -= allowed
            if allowed:
                schedule(now + policy.delay(request.attempts, jitter), "retry", request)
            else:
                request.outcome = "failed"

    return result


def recovery_time(
    result: Result, config: Config, window: float = 5.0, target: float = 0.95
) -> float | None:
    """Seconds from the end of the outage until success stays at or above target."""
    recovered = None
    start = config.outage_end
    while start + window <= config.horizon:
        if result.success_rate(start, start + window) < target:
            recovered = None
        elif recovered is None:
            recovered = start - config.outage_end
        start += window
    return recovered


def main():
    config = Config()
    print(config, end="\n\n")
    print(f"{'policy':<23}{'before':>8}{'outage':>8}{'last 30s':>10}"
          f"{'attempts/request':>18}{'recovered after':>17}")
    for policy in POLICIES:
        result = simulate(policy, config)
        recovered = recovery_time(result, config)
        print(
            f"{policy.name:<23}"
            f"{result.success_rate(0, config.outage_start):>8.1%}"
            f"{result.success_rate(config.outage_start, config.outage_end):>8.1%}"
            f"{result.success_rate(config.horizon - 30, config.horizon):>10.1%}"
            f"{result.attempts / len(result.requests):>18.2f}"
            f"{'never' if recovered is None else f'{recovered:.0f} s':>17}"
        )


if __name__ == "__main__":
    main()
