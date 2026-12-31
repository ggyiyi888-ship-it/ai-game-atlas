import unittest
from scripts.enrich_and_verify import (
    _source_family,
    _stratify_by_source,
    check_url_live,
    clean_readme_text,
    heuristic_enrich,
    passes_quality_gate,
    patrol_existing_games,
    prepare_candidates,
)


class TestEnrichAndVerify(unittest.TestCase):
    def test_check_url_live_rejects_soft_404(self):
        ok, code, reason = check_url_live(
            "https://dead.vercel.app",
            opener=lambda u, t: (200, "<html>DEPLOYMENT_NOT_FOUND</html>", u),
        )
        self.assertFalse(ok)
        self.assertEqual(reason, "soft_404")

        ok2, code2, _ = check_url_live(
            "https://alive.vercel.app",
            opener=lambda u, t: (200, "<html><canvas id='game'></canvas></html>", u),
        )
        self.assertTrue(ok2)
        self.assertEqual(code2, 200)

    def test_quality_gate_allows_open_source_or_high_signal_blocks_ads(self):
        blocked = ["techcrunch.com", "producthunt.com"]
        ok_os, _ = passes_quality_gate(
            {"play_url": "https://a.github.io/g", "repo_url": "https://github.com/u/g", "likes": 1},
            set(),
            blocked,
        )
        self.assertTrue(ok_os)

        ok_low, _ = passes_quality_gate(
            {"play_url": "https://a.vercel.app", "repo_url": None, "likes": 2, "author": "@newbie", "raw_text": "check this out"},
            set(),
            blocked,
        )
        self.assertFalse(ok_low)

        ok_ad, reason_ad = passes_quality_gate(
            {"play_url": "https://techcrunch.com/ai-news", "likes": 5000},
            set(),
            blocked,
        )
        self.assertFalse(ok_ad)
        self.assertEqual(reason_ad, "blocked_domain")

    def test_prepare_candidates_dedupes_and_checks_liveness(self):
        raw = [
            {"title": "New OS", "play_url": "https://ok.github.io/g", "repo_url": "https://github.com/u/g", "likes": 5},
            {"title": "Dup OS", "play_url": "https://ok.github.io/g/?utm_source=x", "repo_url": "https://github.com/u/g", "likes": 10},
            {"title": "Dead", "play_url": "https://dead.vercel.app", "repo_url": "https://github.com/u/d", "likes": 50},
        ]
        sources_cfg = {"blocked_domains": ["techcrunch.com"]}
        kept, rejected = prepare_candidates(
            raw,
            existing_games=[],
            seen={"urls": {}, "repos": {}, "tweets": {}},
            tracked_creators=set(),
            sources_cfg=sources_cfg,
            max_candidates=10,
            url_checker=lambda u: (True, 200, "ok") if "ok.github.io" in u else (False, 404, "http_404"),
            fetch_readme=False,
        )
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["title"], "New OS")
        self.assertEqual(len(rejected), 1)

    def test_patrol_three_strike_offline_archival(self):
        games = [
            {"id": "g1", "play_url": "https://flaky.io", "status": "active", "fail_count": 1, "last_checked_at": "2026-12-01"},
            {"id": "g2", "play_url": "https://dead.io", "status": "active", "fail_count": 2, "last_checked_at": "2026-12-01"},
            {"id": "g3", "play_url": "https://ok.io", "status": "active", "fail_count": 2, "last_checked_at": "2026-12-02"},
        ]

        def fake_chk(url):
            return (True, 200, "ok") if url == "https://ok.io" else (False, 404, "http_404")

        stats = patrol_existing_games(games, today="2026-12-30", batch_size=10, url_checker=fake_chk)
        self.assertEqual(games[0]["status"], "active")
        self.assertEqual(games[0]["fail_count"], 2)
        self.assertEqual(games[1]["status"], "offline")
        self.assertEqual(games[2]["fail_count"], 0)
        self.assertEqual(stats["archived"], 1)

    def test_heuristic_enrich_assigns_tags_and_schema(self):
        enriched = heuristic_enrich(
            [
                {
                    "title": "Cyber FPS",
                    "play_url": "https://fps.vercel.app",
                    "repo_url": "https://github.com/u/fps",
                    "post_url": "https://x.com/u/status/1",
                    "author": "@u",
                    "raw_text": "Built this Three.js WebGL FPS with Claude Fable 5.2, prompt: single-file procedural arena",
                    "likes": 120,
                }
            ],
            set(),
            "2026-12-30",
        )
        self.assertEqual(len(enriched), 1)
        g = enriched[0]
        self.assertTrue(g["is_open_source"])
        self.assertTrue(g["has_prompt_or_method"])
        self.assertIn("Three.js", g["tech_stack"])
        self.assertEqual(g["genre"], "射击 FPS")

    def test_clean_readme_text_strips_html_and_markdown_noise(self):
        raw = '<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="logo.png"><img src="x.png"/></picture></p>\n# OpenFrontIO\nAn **online** [RTS](https://openfront.io) game!'
        cleaned = clean_readme_text(raw)
        self.assertNotIn("<p", cleaned)
        self.assertNotIn("<picture", cleaned)
        self.assertIn("OpenFrontIO", cleaned)
        self.assertIn("online RTS game", cleaned)

    def test_quality_gate_and_stratify_cover_new_sources(self):
        blocked = ["reddit.com", "techcrunch.com"]
        for cand in (
            {"play_url": "https://patch.gg/games/u/g1", "source_channel": "patch_gg", "likes": 0},
            {"play_url": "https://devinarcade.com/g/g2", "source_channel": "devin_arcade", "likes": 0},
            {"play_url": "https://websim.com/p/g3", "source_channel": "websim", "likes": 25},
            {"play_url": "https://huggingface.co/spaces/u/g4", "source_channel": "hf_spaces", "likes": 3},
            {"play_url": "https://demo.vercel.app", "source_channel": "reddit:threejs", "likes": 12, "raw_text": "Built with Three.js"},
        ):
            ok, reason = passes_quality_gate(cand, set(), blocked)
            self.assertTrue(ok, f"Expected pass for {cand['source_channel']}, got {reason}")

        self.assertEqual(_source_family({"source_channel": "patch_gg"}), "patch_gg")
        self.assertEqual(_source_family({"source_channel": "websim"}), "websim")
        self.assertEqual(_source_family({"source_channel": "devin_arcade"}), "devin_arcade")
        self.assertEqual(_source_family({"source_channel": "hf_spaces"}), "hf_spaces")
        self.assertEqual(_source_family({"source_channel": "reddit:WebGames"}), "reddit")

        ordered = _stratify_by_source(
            [
                {"title": "p1", "source_channel": "patch_gg", "likes": 50},
                {"title": "p2", "source_channel": "patch_gg", "likes": 40},
                {"title": "w1", "source_channel": "websim", "likes": 100},
                {"title": "d1", "source_channel": "devin_arcade", "likes": 20},
                {"title": "r1", "source_channel": "reddit:WebGames", "likes": 30},
            ]
        )
        # First 4 items should span 4 distinct source families (fair round-robin)
        self.assertEqual(len({_source_family(x) for x in ordered[:4]}), 4)


if __name__ == "__main__":
    unittest.main()
