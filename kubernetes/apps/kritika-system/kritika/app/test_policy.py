import hashlib
import hmac
import http.client
import json
import threading
import unittest
from unittest.mock import patch

import policy


PUBLIC_REPO = {
    "full_name": "osnabrugge/home-ops",
    "private": False,
    "visibility": "public",
    "owner": {"login": "osnabrugge"},
}


class HTTPPolicyTests(unittest.TestCase):
    def setUp(self):
        self.gateway = self.enterContext(patch("policy.forward_hook"))
        self.server = self.enterContext(policy.HTTPServer(("127.0.0.1", 0), policy.Handler))
        self.server.webhook_secret = "synthetic-webhook-key"
        worker = threading.Thread(target=self.server.serve_forever)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def hook(self, payload, event="ping", valid=True):
        body = json.dumps(payload).encode()
        signature = hmac.new(b"synthetic-webhook-key", body, hashlib.sha256).hexdigest()
        return self.request("POST", "/hooks/github", body, {
            "X-GitHub-Event": event,
            "X-Hub-Signature-256": "sha256=" + (signature if valid else "invalid"),
        })

    def test_only_signed_webhooks_are_forwarded(self):
        self.assertEqual(self.hook({}, valid=False)[0], 401)
        self.gateway.assert_not_called()
        self.assertEqual(self.hook({}), (202, {"accepted": True}))
        self.gateway.assert_called_once()

    def test_public_repository_events_keep_the_body_and_event_type(self):
        event = "pull_request_review_thread"
        for name in ("home-ops", "container-images", "SpoolmanDB"):
            with self.subTest(name=name):
                repo = {**PUBLIC_REPO, "full_name": f"osnabrugge/{name}"}
                self.assertEqual(self.hook({"repository": repo}, event)[0], 202)
                body, headers = self.gateway.call_args.args
                self.assertEqual(json.loads(body), {"repository": repo})
                self.assertEqual(headers["X-GitHub-Event"], event)

    def test_foreign_private_or_invalid_repositories_are_rejected(self):
        for repo in (
            {**PUBLIC_REPO, "full_name": "another-owner/home-ops"},
            {**PUBLIC_REPO, "full_name": "osnabrugge-other/home-ops"},
            {**PUBLIC_REPO, "full_name": "osnabrugge/"},
            {**PUBLIC_REPO, "full_name": "osnabrugge/a/b"},
            {**PUBLIC_REPO, "full_name": None},
            {**PUBLIC_REPO, "owner": {"login": "another-owner"}},
            {**PUBLIC_REPO, "private": True},
            {**PUBLIC_REPO, "visibility": "private"},
            [],
        ):
            with self.subTest(repo=repo):
                self.assertIn(self.hook({"repository": repo}, "pull_request")[0], (400, 403))
        self.gateway.assert_not_called()

    def test_oversize_webhook_and_non_webhook_paths_are_not_forwarded(self):
        self.assertEqual(self.request(
            "POST", "/hooks/github", b"", {"Content-Length": str(policy.MAX_HOOK_BODY + 1)}
        )[0], 413)
        for path in ("/", "/api/v1/meta", "/v1/models", "/hooks/github"):
            self.assertEqual(self.request("GET", path)[0], 404)
        self.assertEqual(self.request("POST", "/v1/chat/completions", b"{}")[0], 404)
        self.gateway.assert_not_called()

    def test_upstream_failure_is_not_an_acknowledgment(self):
        self.gateway.side_effect = policy.Refused(503, "Kritika webhook endpoint is unavailable")
        self.assertEqual(self.hook({}), (
            503, {"error": {"message": "Kritika webhook endpoint is unavailable"}}
        ))


if __name__ == "__main__":
    unittest.main()
