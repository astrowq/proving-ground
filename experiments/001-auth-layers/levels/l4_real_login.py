"""L4: the whole stack with real login. Covers what the test issuer replaces."""

import unittest

import jwt

from app.stack import Stack
from app.world import MEMBERSHIPS, USERS

NOTE = "/workspaces/acme/notes/a1"


def identity_claims(token):
    claims = jwt.decode(token, options={"verify_signature": False})
    return {k: v for k, v in claims.items() if k not in ("iat", "exp")}


class RealLoginTest(unittest.TestCase):
    def setUp(self):
        self.stack = Stack("real-login")
        self.addCleanup(self.stack.close)

    def test_wrong_password_is_rejected(self):
        self.assertIsNone(self.stack.identity.login(USERS["u-admin"], "wrong"))

    def test_session_stops_working_after_logout(self):
        session = self.stack.real_login("u-viewer")
        self.assertEqual(self.stack.call("GET", NOTE, session)[0], 200)
        self.stack.call("POST", "/logout", session)
        self.assertEqual(self.stack.call("GET", NOTE, session)[0], 401)

    def test_real_and_test_login_produce_the_same_claims(self):
        with Stack("test") as test_stack:
            for workspace, user in MEMBERSHIPS:
                with self.subTest(workspace=workspace, user=user):
                    path = f"/workspaces/{workspace}/notes/none"
                    self.stack.forwarded.clear()
                    test_stack.forwarded.clear()
                    self.stack.call("GET", path, self.stack.real_login(user))
                    test_stack.call("GET", path, test_stack.test_login(user))
                    self.assertEqual(
                        [identity_claims(t) for t in self.stack.forwarded],
                        [identity_claims(t) for t in test_stack.forwarded],
                    )
