"""Runs the edge and the service as two HTTP servers on localhost."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .edge import TEST_AUDIENCE, Edge
from .identity import IdentityProvider
from .permissions import Permissions
from .service import NotesService, TrustedIssuer
from .tokens import Issuer
from .world import PASSWORD, USERS

EDGE_ISSUER = "https://edge.example"
# .invalid is reserved, so no real deployment can ever serve this address.
TEST_ISSUER = "https://test-issuer.invalid"

# The deployment settings. The only difference between modes is this one switch.
DEPLOYMENTS = {
    "test": {"trust_test_issuer": True},
    "real-login": {"trust_test_issuer": False},
    "production": {"trust_test_issuer": False},
}


def request(base: str, method: str, path: str, headers=None) -> tuple[int, dict]:
    call = urllib.request.Request(base + path, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(call, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        with error:
            return error.code, json.load(error)


class HttpServer:
    def __init__(self, app):
        class Handler(BaseHTTPRequestHandler):
            def respond(self):
                status, body = app.serve(self.command, self.path, self.headers)
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_DELETE = respond

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        # A short poll keeps shutdown fast; the matrix starts many stacks.
        threading.Thread(target=self._server.serve_forever, args=(0.01,), daemon=True).start()

    def close(self):
        self._server.shutdown()
        self._server.server_close()


class Stack:
    def __init__(self, deployment: str):
        settings = DEPLOYMENTS[deployment]
        self.edge_issuer = Issuer.create(EDGE_ISSUER)
        self.test_issuer = Issuer.create(TEST_ISSUER)
        self.identity = IdentityProvider()
        permissions = Permissions()
        self.service = NotesService(
            TrustedIssuer(EDGE_ISSUER, self.edge_issuer.public_key), permissions
        )
        self.service_server = HttpServer(self.service)
        self.forwarded: list[str] = []
        trusted = TrustedIssuer(TEST_ISSUER, self.test_issuer.public_key)
        self.edge = Edge(
            self.edge_issuer,
            self.identity,
            permissions,
            self._forward,
            trusted if settings["trust_test_issuer"] else None,
        )
        self.edge_server = HttpServer(self.edge)

    def _forward(self, method, path, headers):
        self.forwarded.append(headers["Authorization"].removeprefix("Bearer "))
        return request(self.service_server.url, method, path, headers)

    def test_login(self, user_id: str) -> dict:
        """Fakes the identity proof: no password, just a token from the test issuer."""
        return {"Authorization": f"Bearer {self.test_issuer.sign(TEST_AUDIENCE, sub=user_id)}"}

    def real_login(self, user_id: str) -> dict:
        session = self.identity.login(USERS[user_id], PASSWORD)
        return {"Cookie": f"session={session}"}

    def call(self, method: str, path: str, headers=None) -> tuple[int, dict]:
        return request(self.edge_server.url, method, path, headers)

    def close(self):
        self.edge_server.close()
        self.service_server.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
