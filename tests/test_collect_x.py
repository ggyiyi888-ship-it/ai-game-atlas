import unittest
from scripts.collect_x import (
    detect_x_block_reason,
    parse_thread_links,
    collect_x_candidates,
)


class TestCollectX(unittest.TestCase):
    def test_login_wall_or_challenge_aborts_immediately(self):
        self.assertEqual(detect_x_block_reason("https://x.com/i/flow/login", "Sign in to X"), "auth_required")
        self.assertEqual(
            detect_x_block_reason("https://x.com/search?q=game", "Verify you are human / Arkose"),
            "challenge_blocked",
        )
        self.assertIsNone(detect_x_block_reason("https://x.com/search?q=game", "Play my WebGL game"))

    def test_parse_thread_links_recovers_author_self_reply_only(self):
        main = {"author": "alice", "text": "Made a 3D shooter with Claude!", "links": []}
        replies = [
            {
                "author": "random_user",
                "text": "Check out my spam https://spam.vercel.app",
                "links": ["https://spam.vercel.app"],
            },
            {
                "author": "alice",
                "text": "Play here + open source repo + prompt: build a retro FPS",
                "links": ["https://alice.vercel.app", "https://github.com/alice/fps"],
            },
        ]
        res = parse_thread_links(main, replies, ["vercel.app", "github.io"], ["x.com", "t.co"])
        self.assertEqual(res["play_url"], "https://alice.vercel.app")
        self.assertEqual(res["repo_url"], "https://github.com/alice/fps")
        self.assertIn("prompt", res["prompt_text"].lower())

    def test_cdp_unreachable_degrades_gracefully(self):
        class BrokenPW:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            class chromium:
                @staticmethod
                def connect_over_cdp(url, timeout=5000):
                    raise RuntimeError("connect ECONNREFUSED 127.0.0.1:9222")

        items, report = collect_x_candidates(
            {"cdp_url": "http://127.0.0.1:9222"},
            {"x_queries": ["claude game"]},
            [],
            playwright_factory=BrokenPW,
        )
        self.assertEqual(items, [])
        self.assertEqual(report["status"], "cdp_unreachable")

    def test_temporary_tab_always_closed_on_auth_block(self):
        closed = {"flag": False}

        class FakePage:
            url = "https://x.com/i/flow/login"

            def goto(self, *a, **k):
                pass

            def wait_for_timeout(self, ms):
                pass

            def inner_text(self, sel):
                return "Log in to X"

            def close(self):
                closed["flag"] = True

        class FakeContext:
            def new_page(self):
                return FakePage()

        class FakeBrowser:
            contexts = [FakeContext()]

        class FakePW:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            class chromium:
                @staticmethod
                def connect_over_cdp(url, timeout=5000):
                    return FakeBrowser()

        items, report = collect_x_candidates(
            {"cdp_url": "http://127.0.0.1:9222"},
            {"x_queries": ["q1", "q2"]},
            ["alice"],
            playwright_factory=FakePW,
        )
        self.assertEqual(items, [])
        self.assertEqual(report["status"], "auth_required")
        self.assertEqual(report["queries_run"], 1)
        self.assertTrue(closed["flag"])


if __name__ == "__main__":
    unittest.main()
