"""Checks that the lab can be trusted. Prints nothing about which level catches what."""

import unittest

from faults import FAULTS
from matrix import LEVELS, run_level


class LabTest(unittest.TestCase):
    def test_every_level_passes_on_the_correct_system(self):
        for level in LEVELS:
            with self.subTest(level):
                result = run_level(level)
                self.assertGreater(result.testsRun, 0)
                self.assertTrue(result.wasSuccessful(), result.failures + result.errors)

    def test_every_fault_is_real_and_is_undone(self):
        for fault in FAULTS:
            with self.subTest(fault.name):
                self.assertFalse(fault.probe(), "present before the patch")
                with fault.patch():
                    self.assertTrue(fault.probe(), "patch had no effect")
                self.assertFalse(fault.probe(), "present after the patch")

    def test_faults_break_assertions_rather_than_crash_tests(self):
        for fault in FAULTS:
            with fault.patch():
                for level in LEVELS:
                    with self.subTest(fault=fault.name, level=level):
                        self.assertEqual(run_level(level).errors, [])


if __name__ == "__main__":
    unittest.main()
