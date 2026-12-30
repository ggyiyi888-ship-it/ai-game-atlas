import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts.daily_pipeline import SAFE_GIT_STAGE_PATHS, _safe_git_sync_and_push, run_commit_batch


class TestDailyPipeline(unittest.TestCase):
    def test_git_stage_list_excludes_sensitive_paths(self):
        joined = " ".join(SAFE_GIT_STAGE_PATHS)
        self.assertNotIn(".x-profile", joined)
        self.assertNotIn("candidates.json", joined)
        self.assertNotIn("approved_batch.json", joined)
        self.assertIn("docs", SAFE_GIT_STAGE_PATHS)
        self.assertIn("data/games.json", SAFE_GIT_STAGE_PATHS)

    def test_commit_batch_respects_review_mode_and_updates_creators(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for d in ["config", "data", "docs/assets/gifs"]:
                (root / d).mkdir(parents=True, exist_ok=True)
            (root / "config/creators.json").write_text("[]", encoding="utf-8")
            (root / "config/sources.json").write_text("{}", encoding="utf-8")
            (root / "data/games.json").write_text("[]", encoding="utf-8")
            (root / "data/pending.json").write_text("[]", encoding="utf-8")
            (root / "data/seen.json").write_text('{"urls":{},"repos":{},"tweets":{}}', encoding="utf-8")
            (root / "data/run-log.json").write_text("[]", encoding="utf-8")

            batch = root / "batch.json"
            batch.write_text(
                json.dumps(
                    [
                        {
                            "id": "demo1",
                            "title": "Demo",
                            "title_zh": "示例",
                            "play_url": "https://demo.vercel.app",
                            "repo_url": "https://github.com/u/demo",
                            "is_open_source": True,
                            "post_url": "https://x.com/newcreator/status/99",
                            "author": "@newcreator",
                            "author_url": "https://x.com/newcreator",
                            "models": ["Claude"],
                            "tech_stack": ["Canvas 2D"],
                            "genre": "动作/平台",
                            "summary_zh": "测试游戏",
                            "how_it_was_made": "单文件实现",
                            "has_prompt_or_method": True,
                            "likes": 88,
                            "added_at": "2026-12-30",
                            "status": "active",
                        }
                    ]
                ),
                encoding="utf-8",
            )

            res_rev = run_commit_batch(root, batch, review_mode=True, skip_gifs=True, do_push=False)
            self.assertEqual(res_rev["pending_added"], 1)
            self.assertEqual(len(json.loads((root / "data/games.json").read_text(encoding="utf-8"))), 0)

            res_pub = run_commit_batch(root, batch, review_mode=False, skip_gifs=True, do_push=False)
            self.assertEqual(res_pub["published_added"], 1)
            self.assertIn("newcreator", json.loads((root / "config/creators.json").read_text(encoding="utf-8")))
            self.assertTrue((root / "docs/index.html").exists())
            self.assertTrue((root / "README.md").exists())

    def test_safe_git_sync_commits_before_pull_rebase_and_pushes(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            remote = base / "remote.git"
            repo = base / "repo"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=repo, check=True, capture_output=True)
            (repo / "README.md").write_text("# Init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "push", "-u", "origin", "main"], cwd=repo, check=True, capture_output=True)

            # Simulate pipeline modifying tracked safe path before sync
            (repo / "README.md").write_text("# Updated\n", encoding="utf-8")
            res = _safe_git_sync_and_push(repo, "data: update readme")
            self.assertTrue(res["committed"], res)
            self.assertTrue(res["pushed"], res)


if __name__ == "__main__":
    unittest.main()
