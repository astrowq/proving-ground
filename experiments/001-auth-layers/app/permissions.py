"""Permissions: who has which role where, and what each role may do."""

from .world import MEMBERSHIPS

POLICY = {
    "viewer": {"note.read"},
    "admin": {"note.read", "note.delete"},
}


def allows(role: str | None, action: str) -> bool:
    return action in POLICY.get(role, set())


class Permissions:
    """Live membership lookup. Stands in for a relationship-based permission service."""

    def __init__(self, memberships=MEMBERSHIPS):
        self._memberships = dict(memberships)

    def role(self, workspace: str, user_id: str) -> str | None:
        return self._memberships.get((workspace, user_id))
