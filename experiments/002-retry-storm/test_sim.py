"""Checks that the simulator can be trusted. These do not reveal the result."""

import unittest
from dataclasses import replace
from math import factorial

from sim import POLICIES, Config, Request, Result, recovery_time, simulate

CONFIG = Config()
NO_OUTAGE = replace(CONFIG, outage_start=0.0, outage_end=0.0)


def expected_queue_wait(config):
    """Mean wait in an M/M/c queue, from the Erlang C formula."""
    c = config.workers
    offered = config.arrival_rate * config.mean_service
    top = offered**c / factorial(c) * c / (c - offered)
    p_wait = top / (sum(offered**k / factorial(k) for k in range(c)) + top)
    return p_wait / (c / config.mean_service - config.arrival_rate)


class SimulatorTest(unittest.TestCase):
    def test_queue_wait_matches_theory(self):
        config = replace(NO_OUTAGE, horizon=5000.0, timeout=1e6)
        waits = simulate(POLICIES[0], config).queue_waits
        expected = expected_queue_wait(config)
        self.assertAlmostEqual(sum(waits) / len(waits), expected, delta=expected * 0.1)

    def test_healthy_service_meets_target_under_every_policy(self):
        for policy in POLICIES:
            with self.subTest(policy.name):
                result = simulate(policy, NO_OUTAGE)
                self.assertGreater(result.success_rate(0, CONFIG.horizon), 0.99)

    def test_same_seed_gives_same_run(self):
        for policy in POLICIES:
            with self.subTest(policy.name):
                self.assertEqual(simulate(policy), simulate(policy))

    def test_policies_face_the_same_new_requests(self):
        runs = [[r.arrived for r in simulate(p).requests] for p in POLICIES]
        for run in runs[1:]:
            self.assertEqual(run, runs[0])

    def test_every_request_ends_within_its_attempt_limit(self):
        for policy in POLICIES:
            with self.subTest(policy.name):
                for request in simulate(policy).requests:
                    self.assertIn(request.outcome, ("ok", "failed"))
                    self.assertLessEqual(request.attempts, policy.max_attempts)

    def test_every_attempt_is_served_once(self):
        for policy in POLICIES:
            with self.subTest(policy.name):
                result = simulate(policy)
                self.assertEqual(len(result.queue_waits), result.attempts)

    def test_retry_budget_is_respected(self):
        policy = next(p for p in POLICIES if p.budget_ratio is not None)
        result = simulate(policy)
        new = len(result.requests)
        limit = policy.budget_burst + policy.budget_ratio * new
        self.assertLessEqual(result.attempts - new, limit)

    def test_recovery_must_last(self):
        config = replace(CONFIG, outage_end=0.0, horizon=20.0)
        outcomes = ["ok", "failed", "ok", "ok"]
        result = Result([Request(i * 5.0, 1, o) for i, o in enumerate(outcomes)])
        self.assertEqual(recovery_time(result, config), 10.0)
        result.requests[-1].outcome = "failed"
        self.assertIsNone(recovery_time(result, config))


if __name__ == "__main__":
    unittest.main()
