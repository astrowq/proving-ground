"""L0: the permission rules alone. No user, token or HTTP."""

import unittest

from app.permissions import allows


class UnitTest(unittest.TestCase):
    def test_policy(self):
        expected = {
            ("admin", "note.read"): True,
            ("admin", "note.delete"): True,
            ("viewer", "note.read"): True,
            ("viewer", "note.delete"): False,
            (None, "note.read"): False,
        }
        for (role, action), allowed in expected.items():
            with self.subTest(role=role, action=action):
                self.assertEqual(allows(role, action), allowed)
