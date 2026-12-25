"""L1: the service's request handling. The caller is injected and permissions are faked."""

import unittest

from app.permissions import Permissions
from app.service import NotesService, Principal


def call(role, method, path):
    principal = Principal("u-1", "acme", role)
    permissions = Permissions({("acme", "u-1"): role})
    return NotesService(None, permissions).handle(method, path, principal)[0]


class SliceTest(unittest.TestCase):
    def test_each_role_on_each_route(self):
        note = "/workspaces/acme/notes/a1"
        expected = {
            ("admin", "GET"): 200,
            ("admin", "DELETE"): 200,
            ("viewer", "GET"): 200,
            ("viewer", "DELETE"): 403,
        }
        for (role, method), status in expected.items():
            with self.subTest(role=role, method=method):
                self.assertEqual(call(role, method, note), status)

    def test_another_tenants_note_is_not_found(self):
        self.assertEqual(call("admin", "GET", "/workspaces/acme/notes/g1"), 404)
