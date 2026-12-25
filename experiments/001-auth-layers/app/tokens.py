"""Signed tokens. All cryptography is PyJWT's; this file only fixes the parameters."""

import time
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

ALGORITHM = "ES256"


@dataclass(frozen=True)
class Issuer:
    name: str
    private_key: ec.EllipticCurvePrivateKey

    @classmethod
    def create(cls, name: str) -> "Issuer":
        return cls(name, ec.generate_private_key(ec.SECP256R1()))

    @property
    def public_key(self) -> ec.EllipticCurvePublicKey:
        return self.private_key.public_key()

    def sign(self, audience: str, lifetime: float = 60, **claims) -> str:
        now = time.time()
        payload = {"iss": self.name, "aud": audience, "iat": now, "exp": now + lifetime}
        return jwt.encode(payload | claims, self.private_key, algorithm=ALGORITHM)


def verify(token: str, issuer: str, audience: str, public_key) -> dict:
    return jwt.decode(
        token,
        public_key,
        algorithms=[ALGORITHM],
        issuer=issuer,
        audience=audience,
        options={"require": ["iss", "aud", "exp", "sub"]},
    )
