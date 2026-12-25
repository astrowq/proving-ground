"""The edge. Works out who is calling, then vouches for them with a short-lived signed token."""

import re
from http.cookies import SimpleCookie

import jwt

from .identity import IdentityProvider
from .permissions import Permissions
from .service import AUDIENCE, TrustedIssuer
from .tokens import Issuer, verify

TEST_AUDIENCE = "edge"


class Edge:
    audience = AUDIENCE

    def __init__(
        self,
        issuer: Issuer,
        identity: IdentityProvider,
        permissions: Permissions,
        forward,
        test_issuer: TrustedIssuer | None = None,
    ):
        self.issuer = issuer
        self.identity = identity
        self.permissions = permissions
        self.forward = forward
        self.test_issuer = test_issuer

    def serve(self, method: str, path: str, headers) -> tuple[int, dict]:
        if (method, path) == ("POST", "/logout"):
            self.identity.logout(self.session_cookie(headers))
            return 200, {}

        user_id = self.user_from_session(headers) or self.user_from_test_token(headers)
        if user_id is None:
            return 401, {"error": "not signed in"}

        match = re.match(r"/workspaces/(\w+)/", path)
        if not match:
            return 404, {"error": "not found"}
        workspace = match[1]
        if not self.may_enter(workspace, user_id):
            return 403, {"error": "not a member"}

        # Only the edge's own token goes upstream. Caller headers are dropped.
        token = self.issuer.sign(self.audience, **self.claims(workspace, user_id))
        return self.forward(method, path, {"Authorization": f"Bearer {token}"})

    @staticmethod
    def session_cookie(headers) -> str:
        cookie = SimpleCookie(headers.get("Cookie") or "").get("session")
        return cookie.value if cookie else ""

    def user_from_session(self, headers) -> str | None:
        return self.identity.user_for(self.session_cookie(headers))

    def user_from_test_token(self, headers) -> str | None:
        if self.test_issuer is None:
            return None
        token = (headers.get("Authorization") or "").removeprefix("Bearer ")
        try:
            trusted = self.test_issuer
            return verify(token, trusted.name, TEST_AUDIENCE, trusted.public_key)["sub"]
        except jwt.PyJWTError:
            return None

    def may_enter(self, workspace: str, user_id: str) -> bool:
        return self.permissions.role(workspace, user_id) is not None

    def claims(self, workspace: str, user_id: str) -> dict:
        role = self.permissions.role(workspace, user_id)
        return {"sub": user_id, "workspace": workspace, "role": role}
