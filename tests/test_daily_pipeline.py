import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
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

    def test_commit_batch_skips_entries_without_valid_preview_video(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for d in ["config", "data", "docs/assets/media"]:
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
                            "id": "good-vid",
                            "title": "Good Video Game",
                            "title_zh": "有视频游戏",
                            "play_url": "https://good.example.com",
                            "is_open_source": False,
                            "summary_zh": "正常视频",
                            "how_it_was_made": "Canvas",
                            "status": "active",
                        },
                        {
                            "id": "poster-only",
                            "title": "Poster Only Game",
                            "title_zh": "无视频游戏",
                            "play_url": "https://poster.example.com",
                            "is_open_source": False,
                            "summary_zh": "只有封面图",
                            "how_it_was_made": "Canvas",
                            "status": "active",
                        },
                        {
                            "id": "corrupt-mp4",
                            "title": "Corrupt MP4 Game",
                            "title_zh": "坏视频游戏",
                            "play_url": "https://corrupt.example.com",
                            "is_open_source": False,
                            "summary_zh": "坏掉的视频",
                            "how_it_was_made": "Canvas",
                            "status": "active",
                        },
                    ]
                ),
                encoding="utf-8",
            )

            def fake_media(game, assets_dir):
                media_dir = assets_dir / "media"
                media_dir.mkdir(parents=True, exist_ok=True)
                gid = game["id"]
                if gid == "good-vid":
                    mp4 = media_dir / f"{gid}.mp4"
                    poster = media_dir / f"{gid}.webp"
                    subprocess.run(
                        [
                            "ffmpeg",
                            "-y",
                            "-f",
                            "lavfi",
                            "-i",
                            "testsrc2=size=320x180:duration=1.0",
                            "-c:v",
                            "libx264",
                            "-pix_fmt",
                            "yuv420p",
                            str(mp4),
                        ],
                        check=True,
                        capture_output=True,
                    )
                    poster.write_bytes(b"1" * 1024)
                    return f"assets/media/{gid}.mp4", f"assets/media/{gid}.webp"
                if gid == "poster-only":
                    poster = media_dir / f"{gid}.webp"
                    poster.write_bytes(b"1" * 1024)
                    return "", f"assets/media/{gid}.webp"
                # corrupt-mp4: returns path to invalid mp4 bytes
                mp4 = media_dir / f"{gid}.mp4"
                mp4.write_bytes(b"not-an-mp4" * 300)
                return f"assets/media/{gid}.mp4", ""

            with patch("scripts.daily_pipeline.ensure_game_hd_media", side_effect=fake_media):
                res = run_commit_batch(root, batch, review_mode=False, skip_gifs=False, do_push=False)

            self.assertEqual(res["published_added"], 1)
            self.assertEqual(res["skipped_no_video"], 2)
            saved_games = json.loads((root / "data/games.json").read_text(encoding="utf-8"))
            self.assertEqual([g["id"] for g in saved_games], ["good-vid"])

            seen = json.loads((root / "data/seen.json").read_text(encoding="utf-8"))
            self.assertEqual(seen["urls"]["https://good.example.com"], "accepted")
            self.assertEqual(seen["urls"]["https://poster.example.com"], "no_video")
            self.assertEqual(seen["urls"]["https://corrupt.example.com"], "no_video")

            # Orphaned files for skipped items should be cleaned up
            self.assertFalse((root / "docs/assets/media/poster-only.webp").exists())
            self.assertFalse((root / "docs/assets/media/corrupt-mp4.mp4").exists())
            self.assertTrue((root / "docs/assets/media/good-vid.mp4").exists())

    def test_commit_batch_backfills_when_early_entries_lack_valid_video(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for d in ["config", "data", "docs/assets/media"]:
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
                        {"id": f"g{i}", "title": f"Game {i}", "title_zh": f"游戏 {i}", "play_url": f"https://g{i}.example.com", "is_open_source": False, "summary_zh": "测试", "how_it_was_made": "Canvas", "status": "active"}
                        for i in range(1, 6)
                    ]
                ),
                encoding="utf-8",
            )

            called_ids: list[str] = []

            def fake_media(game, assets_dir):
                media_dir = assets_dir / "media"
                media_dir.mkdir(parents=True, exist_ok=True)
                gid = game["id"]
                called_ids.append(gid)
                if gid in ("g2", "g4"):
                    mp4 = media_dir / f"{gid}.mp4"
                    poster = media_dir / f"{gid}.webp"
                    subprocess.run(
                        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x180:duration=1.0", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4)],
                        check=True,
                        capture_output=True,
                    )
                    poster.write_bytes(b"1" * 1024)
                    return f"assets/media/{gid}.mp4", f"assets/media/{gid}.webp"
                return "", ""

            with patch("scripts.daily_pipeline.ensure_game_hd_media", side_effect=fake_media):
                res = run_commit_batch(root, batch, review_mode=False, max_new=2, skip_gifs=False, do_push=False)

            self.assertEqual(res["published_added"], 2)
            self.assertEqual(res["skipped_no_video"], 2)
            saved_games = json.loads((root / "data/games.json").read_text(encoding="utf-8"))
            self.assertEqual([g["id"] for g in saved_games], ["g2", "g4"])
            # g5 should NOT have been attempted or marked seen since quota max_new=2 was already met
            self.assertNotIn("g5", called_ids)
            seen = json.loads((root / "data/seen.json").read_text(encoding="utf-8"))
            self.assertEqual(seen["urls"]["https://g1.example.com"], "no_video")
            self.assertEqual(seen["urls"]["https://g3.example.com"], "no_video")
            self.assertNotIn("https://g5.example.com", seen["urls"])


if __name__ == "__main__":
    unittest.main()
