"""L5: production settings. Checks that test-only trust did not ship."""

import unittest

from app.stack import Stack


class DeployedTest(unittest.TestCase):
    def setUp(self):
        self.stack = Stack("production")
        self.addCleanup(self.stack.close)

    def test_real_login_works(self):
        headers = self.stack.real_login("u-viewer")
        self.assertEqual(self.stack.call("GET", "/workspaces/acme/notes/a1", headers)[0], 200)

    def test_test_issuer_is_not_trusted(self):
        headers = self.stack.test_login("u-admin")
        self.assertEqual(self.stack.call("GET", "/workspaces/acme/notes/a1", headers)[0], 401)
