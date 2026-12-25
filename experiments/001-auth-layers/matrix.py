"""Runs every test level against every fault and prints which levels notice."""

import importlib
import io
import unittest

from faults import FAULTS

LEVELS = {
    "L0": "l0_unit",
    "L1": "l1_slice",
    "L2": "l2_service",
    "L3": "l3_test_login",
    "L4": "l4_real_login",
    "L5": "l5_deployed",
}


def run_level(level: str) -> unittest.TestResult:
    module = importlib.import_module(f"levels.{LEVELS[level]}")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    return unittest.TextTestRunner(stream=io.StringIO()).run(suite)


def main():
    print(f"{'fault':<26}" + "".join(f"{level:>8}" for level in LEVELS) + f"{'lowest':>10}")
    for fault in FAULTS:
        with fault.patch():
            results = {level: run_level(level) for level in LEVELS}
        cells = {
            level: "ERROR" if r.errors else "caught" if r.failures else "."
            for level, r in results.items()
        }
        lowest = next((level for level, cell in cells.items() if cell == "caught"), "none")
        print(f"{fault.name:<26}" + "".join(f"{c:>8}" for c in cells.values()) + f"{lowest:>10}")


if __name__ == "__main__":
    main()
