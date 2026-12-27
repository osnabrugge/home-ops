"""Forward only signed GitHub events for the owner's public repositories."""

import hashlib
import hmac
import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


REPOSITORY_OWNER = "osnabrugge"
MAX_HOOK_BODY = 128 * 1024
WEBHOOK_PATH = "/hooks/github"
WEBHOOK_URL = "http://kritika-api-direct:8080" + WEBHOOK_PATH
EVENTS = {
    "pull_request", "pull_request_review", "pull_request_review_comment",
    "pull_request_review_thread", "issue_comment", "push", "repository",
}


class Refused(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def approved_hook(body, headers, secret):
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(headers.get("X-Hub-Signature-256", ""), expected):
        raise Refused(401, "A valid GitHub SHA-256 signature is required")
    try:
        payload = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise Refused(400, "Invalid JSON") from None
    if not isinstance(payload, dict):
        raise Refused(400, "Expected a webhook object")
    event = headers.get("X-GitHub-Event", "")
    if event == "ping":
        return
    repo = payload.get("repository") or {}
    if not isinstance(repo, dict) or not isinstance(repo.get("owner", {}), dict):
        raise Refused(400, "Invalid repository object")
    owner = repo.get("owner", {})
    name = repo.get("full_name")
    if (
        event not in EVENTS
        or not isinstance(name, str)
        or not re.fullmatch(REPOSITORY_OWNER + r"/[A-Za-z0-9_.-]+", name)
        or owner.get("login") != REPOSITORY_OWNER
        or repo.get("private") is not False
        or repo.get("visibility", "public") != "public"
    ):
        raise Refused(403, "Only signed events for the approved owner's public repositories are accepted")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def forward_hook(body, headers):
    request = urllib.request.Request(WEBHOOK_URL, data=body, headers=headers)
    try:
        with OPENER.open(request, timeout=15):
            pass
    except urllib.error.HTTPError as error:
        raise Refused(error.code if error.code in (429, 503) else 502,
                      "Kritika refused the webhook") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise Refused(503, "Kritika webhook endpoint is unavailable") from None


class Handler(BaseHTTPRequestHandler):
    server_version = "kritika-policy"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass

    def send(self, status, body):
        raw = json.dumps(body, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def fail(self, error):
        self.send(error.status, {"error": {"message": error.message}})

    def body(self):
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
            raise Refused(400, "Exactly one Content-Length is required")
        try:
            length = int(lengths[0])
        except ValueError:
            raise Refused(400, "Invalid Content-Length") from None
        if length < 1 or length > MAX_HOOK_BODY:
            raise Refused(413, "Request exceeds the configured size bound")
        body = self.rfile.read(length)
        if len(body) != length:
            raise Refused(400, "Incomplete request")
        return body

    def do_GET(self):
        if self.path == "/healthz":
            self.send(200, {"status": "ok"})
        else:
            self.fail(Refused(404, "Not found"))

    def do_POST(self):
        try:
            if self.path != WEBHOOK_PATH:
                raise Refused(404, "Not found")
            body = self.body()
            approved_hook(body, self.headers, self.server.webhook_secret)
            headers = {
                name: self.headers[name]
                for name in ("X-Hub-Signature-256", "X-GitHub-Event", "X-GitHub-Delivery")
                if name in self.headers
            }
            headers["Content-Type"] = "application/json"
            forward_hook(body, headers)
            self.send(202, {"accepted": True})
        except Refused as error:
            self.fail(error)


def main():
    secret = os.environ["GITHUB_WEBHOOK_SECRET"]
    if not secret:
        raise RuntimeError("The GitHub webhook secret must be nonempty")
    with HTTPServer(("0.0.0.0", 8081), Handler) as server:
        server.webhook_secret = secret
        server.serve_forever()


if __name__ == "__main__":
    main()
