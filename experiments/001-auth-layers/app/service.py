"""The notes service. It trusts signed tokens from the edge and nothing else."""

import re
from dataclasses import dataclass

import jwt

from .permissions import Permissions, allows
from .tokens import verify
from .world import NOTES

AUDIENCE = "notes"


@dataclass(frozen=True)
class Principal:
    user_id: str
    workspace: str
    role: str


@dataclass(frozen=True)
class TrustedIssuer:
    name: str
    public_key: object


class NotesService:
    # (method, path pattern) -> (required action, handler name)
    ROUTES = {
        ("GET", r"/workspaces/(?P<workspace>\w+)/notes/(?P<note_id>\w+)"): ("note.read", "read"),
        ("DELETE", r"/workspaces/(?P<workspace>\w+)/notes/(?P<note_id>\w+)"): ("note.delete", "delete"),
    }

    def __init__(self, trusted: TrustedIssuer, permissions: Permissions):
        self.trusted = trusted
        self.permissions = permissions
        self.notes = dict(NOTES)

    def serve(self, method: str, path: str, headers) -> tuple[int, dict]:
        token = (headers.get("Authorization") or "").removeprefix("Bearer ")
        try:
            claims = self.verify_token(token)
        except jwt.PyJWTError:
            return 401, {"error": "invalid token"}
        principal = Principal(claims["sub"], claims.get("workspace"), claims.get("role"))
        return self.handle(method, path, principal)

    def verify_token(self, token: str) -> dict:
        return verify(token, self.trusted.name, AUDIENCE, self.trusted.public_key)

    def handle(self, method: str, path: str, principal: Principal) -> tuple[int, dict]:
        for (route_method, pattern), (action, handler) in self.ROUTES.items():
            match = re.fullmatch(pattern, path)
            if route_method != method or not match:
                continue
            params = match.groupdict()
            if principal.workspace != params["workspace"]:
                return 403, {"error": "token is for another workspace"}
            if action and not self.authorize(principal, action):
                return 403, {"error": "not allowed"}
            return getattr(self, handler)(**params)
        return 404, {"error": "not found"}

    def authorize(self, principal: Principal, action: str) -> bool:
        return allows(self.permissions.role(principal.workspace, principal.user_id), action)

    def find(self, workspace: str, note_id: str) -> str | None:
        owner, text = self.notes.get(note_id, (None, None))
        return text if owner == workspace else None

    def read(self, workspace: str, note_id: str) -> tuple[int, dict]:
        text = self.find(workspace, note_id)
        return (404, {"error": "not found"}) if text is None else (200, {"text": text})

    def delete(self, workspace: str, note_id: str) -> tuple[int, dict]:
        if self.find(workspace, note_id) is None:
            return 404, {"error": "not found"}
        del self.notes[note_id]
        return 200, {"deleted": note_id}
