import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import build_site
from scripts.daily_pipeline import SAFE_GIT_STAGE_PATHS
from scripts.deep_guide_helper import pick_next_deep_guide_target, validate_and_save_deep_guide


class TestDeepGuidePipeline(unittest.TestCase):
    def test_safe_git_stage_paths_includes_deep_guides(self):
        self.assertIn("data/deep_guides.json", SAFE_GIT_STAGE_PATHS)
        joined = " ".join(SAFE_GIT_STAGE_PATHS)
        self.assertNotIn("deep_guide_dossier.json", joined)
        self.assertNotIn("new_deep_guide.json", joined)

    def test_pick_next_target_skips_covered_and_prioritizes_recent_oss(self):
        games = [
            {
                "id": "worm-rider",
                "title": "Worm Rider",
                "is_open_source": True,
                "repo_url": "https://github.com/amirmushichge/worm-rider",
                "status": "active",
                "added_at": "2026-12-30",
                "likes": 9999,
                "stars": 500,
            },
            {
                "id": "already-done",
                "title": "Already Done",
                "is_open_source": True,
                "repo_url": "https://github.com/u/already-done",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 500,
                "stars": 100,
            },
            {
                "id": "old-popular",
                "title": "Old Popular",
                "is_open_source": True,
                "repo_url": "https://github.com/u/old-popular",
                "status": "active",
                "added_at": "2026-12-01",
                "likes": 2000,
                "stars": 300,
            },
            {
                "id": "fresh-oss",
                "title": "Fresh OSS",
                "is_open_source": True,
                "repo_url": "https://github.com/u/fresh-oss",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 50,
                "stars": 10,
            },
            {
                "id": "closed-source",
                "title": "Closed Source",
                "is_open_source": False,
                "repo_url": "",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 9999,
            },
        ]
        existing_deep = {"already-done": {"zh": {}, "en": {}}}
        picked = pick_next_deep_guide_target(games, existing_deep, today="2026-12-31")
        self.assertIsNotNone(picked)
        self.assertEqual(picked["id"], "fresh-oss")

        # Once fresh-oss is also covered, fall back to highest popularity uncovered OSS repo
        existing_deep["fresh-oss"] = {"zh": {}, "en": {}}
        picked2 = pick_next_deep_guide_target(games, existing_deep, today="2026-12-31")
        self.assertIsNotNone(picked2)
        self.assertEqual(picked2["id"], "old-popular")

    def test_validate_and_save_deep_guide_enforces_quality_and_renders_bilingual(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "data").mkdir(parents=True, exist_ok=True)
            games = [
                {
                    "id": "dungeonslash",
                    "title": "DungeonSlash",
                    "title_zh": "DungeonSlash 纯代码暗黑地牢肉鸽",
                    "play_url": "https://dungeonslash.noghartt.dev",
                    "repo_url": "https://github.com/noghartt/dungeonslash",
                    "is_open_source": True,
                    "author": "@Noghartt",
                    "models": ["AI 辅助编程"],
                    "tech_stack": ["HTML5 / JS", "纯代码无素材"],
                    "genre": "RPG/冒险",
                    "summary_zh": "暗黑地牢肉鸽。",
                    "how_it_was_made": "纯代码生成。",
                    "has_prompt_or_method": True,
                    "preview_video": "assets/media/dungeonslash.mp4",
                    "preview_poster": "assets/media/dungeonslash.webp",
                    "likes": 80,
                    "stars": 40,
                    "added_at": "2026-12-31",
                    "status": "active",
                }
            ]
            (root / "data/games.json").write_text(json.dumps(games), encoding="utf-8")

            # Reject English article containing Chinese characters
            bad_payload = {
                "game_id": "dungeonslash",
                "source_files_reviewed": ["src/main.js"],
                "zh": {
                    "headline": "《DungeonSlash》深度源码拆解",
                    "lead": "导语" * 20,
                    "sections": [
                        ["一、架构", "正文内容很详细" * 30],
                        ["二、渲染", "正文内容很详细" * 30],
                        ["三、音效", "正文内容很详细" * 30],
                    ],
                    "takeaways": ["要点一", "要点二", "要点三"],
                },
                "en": {
                    "headline": "DungeonSlash Breakdown 中文泄露",
                    "lead": "Detailed lead paragraph about procedural rendering and game architecture. " * 3,
                    "sections": [
                        ["1. Architecture", "Deep technical analysis of source files and systems. " * 10],
                        ["2. Rendering", "Deep technical analysis of pixel canvas rendering pipeline. " * 10],
                        ["3. Audio", "Deep technical analysis of Web Audio procedural synth. " * 10],
                    ],
                    "takeaways": ["Takeaway one", "Takeaway two", "Takeaway three"],
                },
            }
            with self.assertRaises(ValueError):
                validate_and_save_deep_guide(root, bad_payload)

            # Valid payload saves and renders into BOTH zh and en guides
            good_payload = json.loads(json.dumps(bad_payload))
            good_payload["en"]["headline"] = "DungeonSlash Source Breakdown: Zero-Asset Gothic Roguelike Architecture"
            res = validate_and_save_deep_guide(root, good_payload)
            self.assertTrue(res["saved"])
            self.assertEqual(res["game_id"], "dungeonslash")

            docs_dir = root / "docs"
            readme = root / "README.md"
            build_site(games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas", deep_guides_path=root / "data/deep_guides.json")

            zh_html = (docs_dir / "guides/dungeonslash.html").read_text(encoding="utf-8")
            en_html = (docs_dir / "en/guides/dungeonslash.html").read_text(encoding="utf-8")
            zh_hub = (docs_dir / "guides/index.html").read_text(encoding="utf-8")
            en_hub = (docs_dir / "en/guides/index.html").read_text(encoding="utf-8")

            self.assertIn("《DungeonSlash》深度源码拆解", zh_html)
            self.assertIn("src/main.js", zh_html)
            self.assertIn("深度源码精读", zh_hub)

            self.assertIn("DungeonSlash Source Breakdown: Zero-Asset Gothic Roguelike Architecture", en_html)
            self.assertIn("src/main.js", en_html)
            self.assertIn("Deep-Dive Breakdown", en_hub)
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_html.replace(">中文<", "><")))


if __name__ == "__main__":
    unittest.main()
