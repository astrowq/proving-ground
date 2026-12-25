"""L3: the whole stack, with only the identity proof faked by a test issuer."""

import unittest

from app.stack import Stack


class TestLoginTest(unittest.TestCase):
    def setUp(self):
        self.stack = Stack("test")
        self.addCleanup(self.stack.close)

    def status(self, user, method, path):
        return self.stack.call(method, path, self.stack.test_login(user))[0]

    def test_admin_can_read_and_delete(self):
        self.assertEqual(self.status("u-admin", "GET", "/workspaces/acme/notes/a1"), 200)
        self.assertEqual(self.status("u-admin", "DELETE", "/workspaces/acme/notes/a1"), 200)

    def test_viewer_cannot_delete(self):
        self.assertEqual(self.status("u-viewer", "DELETE", "/workspaces/acme/notes/a1"), 403)

    def test_outsiders_are_stopped_at_the_edge(self):
        for user in ("u-guest", "u-globex"):
            with self.subTest(user=user):
                self.assertEqual(self.status(user, "GET", "/workspaces/acme/notes/a1"), 403)
                self.assertEqual(self.stack.forwarded, [])

    def test_another_tenants_note_is_not_found(self):
        self.assertEqual(self.status("u-admin", "GET", "/workspaces/acme/notes/g1"), 404)

    def test_anonymous_caller_is_rejected(self):
        self.assertEqual(self.stack.call("GET", "/workspaces/acme/notes/a1")[0], 401)
