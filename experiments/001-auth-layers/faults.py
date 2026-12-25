"""Deliberate auth bugs. Each has a patch that introduces it and a probe that proves it is real."""

from dataclasses import dataclass
from typing import Callable
from unittest import mock

import jwt

from app import permissions, stack
from app.edge import Edge
from app.identity import IdentityProvider
from app.service import AUDIENCE, NotesService
from app.stack import EDGE_ISSUER, Stack, request
from app.tokens import ALGORITHM, Issuer
from app.world import USERS

NOTE = "/workspaces/acme/notes/a1"
DELETE_ROUTE = next(route for route in NotesService.ROUTES if route[0] == "DELETE")


@dataclass(frozen=True)
class Fault:
    name: str
    patch: Callable
    probe: Callable[[], bool]


def _decode(self, token, **options):
    return jwt.decode(
        token,
        self.trusted.public_key,
        algorithms=[ALGORITHM],
        issuer=self.trusted.name,
        audience=AUDIENCE,
        options=options,
    )


def _user_email(self, headers):
    return USERS.get(self.identity.user_for(self.session_cookie(headers)))


def _export(self, workspace):
    return 200, {"notes": [text for owner, text in self.notes.values() if owner == workspace]}


def _status(user, method, path, deployment="test"):
    with Stack(deployment) as s:
        login = s.test_login if deployment == "test" else s.real_login
        return s.call(method, path, login(user))[0]


def _direct(method="GET", forged=False, audience=AUDIENCE, lifetime=60, role="viewer"):
    """Calls the service without going through the edge."""
    with Stack("test") as s:
        issuer = Issuer.create(EDGE_ISSUER) if forged else s.edge_issuer
        token = issuer.sign(audience, lifetime, sub="u-viewer", workspace="acme", role=role)
        headers = {"Authorization": f"Bearer {token}"}
        return request(s.service_server.url, method, NOTE, headers)[0]


def _session_works_after_logout():
    with Stack("real-login") as s:
        session = s.real_login("u-viewer")
        s.call("POST", "/logout", session)
        return s.call("GET", NOTE, session)[0] == 200


def _guest_reaches_service():
    with Stack("test") as s:
        s.call("GET", NOTE, s.test_login("u-guest"))
        return bool(s.forwarded)


def _production_accepts_test_token():
    with Stack("production") as s:
        return s.call("GET", NOTE, s.test_login("u-admin"))[0] == 200


FAULTS = [
    Fault(
        "logout-keeps-session",
        lambda: mock.patch.object(IdentityProvider, "logout", lambda self, session: None),
        _session_works_after_logout,
    ),
    Fault(
        "session-uses-email",
        lambda: mock.patch.object(Edge, "user_from_session", _user_email),
        lambda: _status("u-viewer", "GET", NOTE, "real-login") != 200,
    ),
    Fault(
        "edge-skips-membership",
        lambda: mock.patch.object(Edge, "may_enter", lambda self, workspace, user_id: True),
        _guest_reaches_service,
    ),
    Fault(
        "edge-wrong-audience",
        lambda: mock.patch.object(Edge, "audience", "notes-api"),
        lambda: _status("u-viewer", "GET", NOTE) != 200,
    ),
    Fault(
        "signature-not-verified",
        lambda: mock.patch.object(
            NotesService,
            "verify_token",
            lambda self, token: _decode(
                self, token, verify_signature=False, verify_aud=True, verify_exp=True, verify_iss=True
            ),
        ),
        lambda: _direct(forged=True) == 200,
    ),
    Fault(
        "audience-not-checked",
        lambda: mock.patch.object(
            NotesService, "verify_token", lambda self, token: _decode(self, token, verify_aud=False)
        ),
        lambda: _direct(audience="billing") == 200,
    ),
    Fault(
        "expiry-not-checked",
        lambda: mock.patch.object(
            NotesService, "verify_token", lambda self, token: _decode(self, token, verify_exp=False)
        ),
        lambda: _direct(lifetime=-60) == 200,
    ),
    Fault(
        "viewer-may-delete",
        lambda: mock.patch.dict(permissions.POLICY, viewer={"note.read", "note.delete"}),
        lambda: _status("u-viewer", "DELETE", NOTE) == 200,
    ),
    Fault(
        "delete-skips-check",
        lambda: mock.patch.dict(NotesService.ROUTES, {DELETE_ROUTE: (None, "delete")}),
        lambda: _status("u-viewer", "DELETE", NOTE) == 200,
    ),
    Fault(
        "role-claim-trusted",
        lambda: mock.patch.object(
            NotesService,
            "authorize",
            lambda self, principal, action: permissions.allows(principal.role, action),
        ),
        lambda: _direct("DELETE", role="admin") == 200,
    ),
    Fault(
        "new-export-route",
        lambda: mock.patch.multiple(
            NotesService,
            create=True,
            export=_export,
            ROUTES=NotesService.ROUTES
            | {("GET", r"/workspaces/(?P<workspace>\w+)/export"): (None, "export")},
        ),
        lambda: _status("u-viewer", "GET", "/workspaces/acme/export") == 200,
    ),
    Fault(
        "lookup-ignores-tenant",
        lambda: mock.patch.object(
            NotesService,
            "find",
            lambda self, workspace, note_id: self.notes.get(note_id, (None, None))[1],
        ),
        lambda: _status("u-admin", "GET", "/workspaces/acme/notes/g1") == 200,
    ),
    Fault(
        "production-trusts-test",
        lambda: mock.patch.dict(stack.DEPLOYMENTS, production={"trust_test_issuer": True}),
        _production_accepts_test_token,
    ),
]
