"""L2: one service over real HTTP, with real tokens and permissions. No edge."""

import unittest

from app.permissions import Permissions
from app.service import AUDIENCE, NotesService, TrustedIssuer
from app.stack import EDGE_ISSUER, HttpServer, request
from app.tokens import Issuer

NOTE = "/workspaces/acme/notes/a1"


class ServiceTest(unittest.TestCase):
    def setUp(self):
        self.issuer = Issuer.create(EDGE_ISSUER)
        trusted = TrustedIssuer(EDGE_ISSUER, self.issuer.public_key)
        self.server = HttpServer(NotesService(trusted, Permissions()))
        self.addCleanup(self.server.close)

    def status(self, method="GET", path=NOTE, issuer=None, audience=AUDIENCE, lifetime=60, **claims):
        claims = {"sub": "u-viewer", "workspace": "acme", "role": "viewer"} | claims
        token = (issuer or self.issuer).sign(audience, lifetime, **claims)
        return request(self.server.url, method, path, {"Authorization": f"Bearer {token}"})[0]

    def test_valid_token_is_accepted(self):
        self.assertEqual(self.status(), 200)

    def test_missing_token_is_rejected(self):
        self.assertEqual(request(self.server.url, "GET", NOTE)[0], 401)

    def test_forged_token_is_rejected(self):
        self.assertEqual(self.status(issuer=Issuer.create(EDGE_ISSUER)), 401)

    def test_token_for_another_service_is_rejected(self):
        self.assertEqual(self.status(audience="billing"), 401)

    def test_expired_token_is_rejected(self):
        self.assertEqual(self.status(lifetime=-60), 401)

    def test_token_for_another_workspace_is_rejected(self):
        self.assertEqual(self.status(sub="u-agency", workspace="globex", role="admin"), 403)

    def test_demoted_admin_cannot_delete(self):
        self.assertEqual(self.status("DELETE", role="admin"), 403)
