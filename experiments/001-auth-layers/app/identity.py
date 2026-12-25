"""Identity proof: turns a password into a session. Stands in for a real identity provider."""

import hashlib
import hmac
import secrets

from .world import PASSWORD, USERS


class IdentityProvider:
    def __init__(self):
        self._salt = secrets.token_bytes(16)
        self._password_hash = self._hash(PASSWORD)
        self._sessions: dict[str, str] = {}

    def _hash(self, password: str) -> bytes:
        return hashlib.scrypt(password.encode(), salt=self._salt, n=2**14, r=8, p=1)

    def login(self, email: str, password: str) -> str | None:
        user_id = next((u for u, e in USERS.items() if e == email), None)
        valid = hmac.compare_digest(self._hash(password), self._password_hash)
        if user_id is None or not valid:
            return None
        session = secrets.token_urlsafe(32)
        self._sessions[session] = user_id
        return session

    def user_for(self, session: str) -> str | None:
        return self._sessions.get(session)

    def logout(self, session: str) -> None:
        self._sessions.pop(session, None)
