import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import main


class LocalWorkspaceTests(unittest.TestCase):
    def test_default_workspace_has_profile_and_empty_plans(self):
        data = main.default_workspace_data()
        self.assertIn("display_name", data["profile"])
        self.assertEqual(data["goals"], [])
        self.assertEqual(data["checklist"], [])

    def test_workspace_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "workspace.json")
            data = main.default_workspace_data()
            data["profile"]["display_name"] = "A Founder"
            data["goals"] = [{"text": "Ship a demo", "category": "Product", "due": "2026-12-08", "done": False}]
            data["checklist"] = [{"text": "Call users", "category": "Company", "done": True}]
            main.save_workspace_data(data, path)
            loaded = main.load_workspace_data(path)
            self.assertEqual(loaded, data)
            self.assertFalse(os.path.exists(path + ".tmp"))

    def test_invalid_workspace_is_safe_and_limits_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "workspace.json")
            with open(path, "w", encoding="utf-8") as output:
                json.dump({"profile": {"display_name": 2, "unexpected": "ignored"}, "goals": ["bad", *({"text": f"g{i}"} for i in range(505))]}, output)
            loaded = main.load_workspace_data(path)
            self.assertEqual(loaded["profile"]["display_name"], "LocalPilot Founder")
            self.assertNotIn("unexpected", loaded["profile"])
            self.assertEqual(len(loaded["goals"]), 500)

    def test_missing_or_corrupt_workspace_returns_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "missing.json")
            self.assertEqual(main.load_workspace_data(path), main.default_workspace_data())
            with open(path, "w", encoding="utf-8") as output:
                output.write("{")
            self.assertEqual(main.load_workspace_data(path), main.default_workspace_data())

    def test_workspace_merge_keeps_local_and_remote_items_without_uploading_chat(self):
        local = main.default_workspace_data()
        local["goals"] = [{"id": "local-1", "text": "Interview users", "done": False}]
        remote = main.default_workspace_data()
        remote["profile"]["display_name"] = "Remote Founder"
        remote["checklist"] = [{"id": "remote-1", "text": "Prepare demo", "done": True}]
        merged = main.merge_workspace_data(local, remote)
        self.assertEqual(merged["profile"]["display_name"], "Remote Founder")
        self.assertEqual([item["id"] for item in merged["goals"]], ["local-1"])
        self.assertEqual([item["id"] for item in merged["checklist"]], ["remote-1"])
        self.assertNotIn("chat", merged)

    def test_workspace_normalization_drops_unknown_fields_and_caps_text(self):
        normalized = main.normalize_workspace_data({
            "profile": {"display_name": "A" * 90, "password": "never store"},
            "goals": [{"id": "g", "text": "T" * 220, "unexpected": "drop"}],
        })
        self.assertEqual(len(normalized["profile"]["display_name"]), 60)
        self.assertNotIn("password", normalized["profile"])
        self.assertEqual(len(normalized["goals"][0]["text"]), 180)
        self.assertNotIn("unexpected", normalized["goals"][0])


class NetworkRequestTests(unittest.TestCase):
    class Response:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return self.body.encode("utf-8")

    def test_local_ollama_request_shape(self):
        with patch.object(main.urllib.request, "urlopen", return_value=self.Response('{"models":[]}')) as open_url:
            result = main.api("/api/tags")
        self.assertEqual(result, {"models": []})
        self.assertEqual(open_url.call_args.args[0].full_url, main.OLLAMA + "/api/tags")

    def test_supabase_auth_request_uses_publishable_key(self):
        with patch.object(main.urllib.request, "urlopen", return_value=self.Response('{"access_token":"session"}')) as open_url:
            result = main.supabase_request("/auth/v1/token?grant_type=password", {"email": "founder@example.test"})
        request = open_url.call_args.args[0]
        self.assertEqual(result["access_token"], "session")
        self.assertEqual(request.get_header("Apikey"), main.SUPABASE_PUBLISHABLE_KEY)
        self.assertNotIn("Authorization", request.headers)

    def test_signin_worker_emits_authenticated_session(self):
        class EventSink:
            def __init__(self):
                self.items = []

            def put(self, item):
                self.items.append(item)

        app = main.LocalPilot.__new__(main.LocalPilot)
        app.events = EventSink()
        response = {"access_token": "session", "user": {"id": "user-1"}}
        with patch.object(main, "supabase_request", return_value=response) as request:
            app._auth_worker("founder@example.test", "test-only-password", False)
        request.assert_called_once_with(
            "/auth/v1/token?grant_type=password",
            {"email": "founder@example.test", "password": "test-only-password"},
        )
        self.assertEqual(app.events.items, [("auth_success", response)])

    def test_signup_without_session_requests_email_confirmation(self):
        class EventSink:
            def __init__(self):
                self.items = []

            def put(self, item):
                self.items.append(item)

        app = main.LocalPilot.__new__(main.LocalPilot)
        app.events = EventSink()
        with patch.object(main, "supabase_request", return_value={}) as request:
            app._auth_worker("founder@example.test", "test-only-password", True)
        request.assert_called_once_with(
            "/auth/v1/signup",
            {"email": "founder@example.test", "password": "test-only-password"},
        )
        self.assertEqual(app.events.items, [("auth_info", "Account created. Check your email to confirm it, then sign in.")])

    def test_supabase_workspace_upsert_uses_user_session_and_minimal_return(self):
        data = {"profile": {}, "goals": [], "checklist": []}
        with patch.object(main.urllib.request, "urlopen", return_value=self.Response("")) as open_url:
            main.supabase_request(
                "/rest/v1/localpilot_workspaces?on_conflict=user_id",
                {"user_id": "user-1", "data": data},
                access_token="session-token",
                method="POST",
                extra_headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            )
        request = open_url.call_args.args[0]
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer session-token")
        self.assertEqual(request.get_header("Prefer"), "resolution=merge-duplicates,return=minimal")
        self.assertEqual(json.loads(request.data), {"user_id": "user-1", "data": data})

    def test_supabase_errors_are_readable(self):
        error = main.urllib.error.HTTPError("https://example.test", 400, "Bad Request", {}, io.BytesIO(b'{"msg":"Invalid login"}'))
        with patch.object(main.urllib.request, "urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "Invalid login"):
                main.supabase_request("/auth/v1/token", {"email": "x"})

    def test_cloud_chat_provider_payloads(self):
        messages = [{"role": "system", "content": "LocalPilot system"}, {"role": "user", "content": "hello"}]
        for provider, expected_url, result_body in (
            ("ChatGPT", "https://api.openai.com/v1/chat/completions", '{"choices":[{"message":{"content":"hello back"}}]}'),
            ("Claude", "https://api.anthropic.com/v1/messages", '{"content":[{"type":"text","text":"hello back"}]}'),
        ):
            with self.subTest(provider=provider), patch.object(main.urllib.request, "urlopen", return_value=self.Response(result_body)) as open_url:
                self.assertEqual(main.cloud_chat(provider, "test-key", messages), "hello back")
                request = open_url.call_args.args[0]
                self.assertEqual(request.full_url, expected_url)
                self.assertTrue(any("test-key" in value for value in request.headers.values()))
                self.assertGreaterEqual(len(json.loads(request.data)["messages"]), 1)

    def test_web_search_omits_non_https_sources(self):
        body = {"results": [{"title": "Safe", "url": "https://example.org/advisory", "content": "advisory"}, {"title": "Unsafe", "url": "http://example.org", "content": "skip"}]}
        with patch.object(main.urllib.request, "urlopen", return_value=self.Response(json.dumps(body))) as open_url:
            result = main.web_search("test topic", "test-key")
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, main.WEB_SEARCH_URL)
        self.assertIn("https://example.org/advisory", result)
        self.assertNotIn("http://example.org", result)


if __name__ == "__main__":
    unittest.main()
