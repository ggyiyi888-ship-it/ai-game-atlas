"""Offline checks for the daily discovery boundary. No live catalog or network."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import daily_pipeline as daily
from scripts.common import save_json


def lead(n, status="needs_review", video="sampleA1234", **fields):
    return {
        "title": f"Game {n}", "post_url": f"https://x.com/creator/status/{n}",
        "play_url": "" if status == "demo_only" else f"https://demo.example/{n}",
        "status": status, "verified": False,
        "sources": [{"video_id": video, "timestamp": "00:38"}],
        **fields,
    }


def report(*rows, video="sampleA1234", errors=None):
    return {"videos": [{"videoId": video}], "candidates": list(rows), "errors": errors or []}


class ShowcaseIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "data"
        self.archive = self.data / "showcase_candidates.json"
        for name, value in (("games", []), ("pending", []), ("seen", {})):
            save_json(self.data / f"{name}.json", value)
        self.original = [{"title": "Ordinary", "play_url": "https://existing.example/"}]
        for name, value in [
            ("PROJECT_ROOT", self.root),
            ("collect_x_candidates", None),
            ("collect_public_candidates", None),
            ("prepare_candidates", None),
        ]:
            p = patch.object(daily, name, value) if value is not None else patch.object(daily, name)
            p.start()
            self.addCleanup(p.stop)
        daily.collect_x_candidates.return_value = ([], {"status": "cdp_unreachable", "found": 0})
        daily.collect_public_candidates.return_value = (self.original, {"total_found": 1})
        daily.prepare_candidates.return_value = (self.original, [])
        self.log = io.StringIO()
        self.stdout = io.StringIO()

    def run_stage(self, *args):
        with redirect_stdout(self.stdout), redirect_stderr(self.log):
            self.assertEqual(daily.main(list(args)), 0)
        return json.loads((self.data / "candidates.json").read_text("utf-8"))

    def test_scheduled_command_separates_unverified_leads_even_if_cdp_failed(self):
        snapshot = report(lead(1), lead(2, "demo_only"), lead(3, "collected"),
                          lead(4, "pending"), lead(5, "seen"))

        def subprocess_fixture(cmd, **kwargs):
            self.assertEqual(kwargs["cwd"], self.root)
            self.assertGreater(kwargs["timeout"], 0)
            self.assertIn("scripts.collect_showcases", cmd)
            self.assertEqual(cmd[cmd.index("--recent")+1], "2")
            out = Path(cmd[cmd.index("-o")+1])
            self.assertTrue(out.is_relative_to(self.root / ".tmp"))
            save_json(out, snapshot)

        with patch.object(daily.subprocess, "run", side_effect=subprocess_fixture) as run:
            data = self.run_stage("--collect", "--max-candidates", "55")
        run.assert_called_once()
        self.assertEqual(data["x_report"]["status"], "cdp_unreachable")
        self.assertEqual(data["candidates"], self.original)
        self.assertEqual(daily.prepare_candidates.call_args.args[0], self.original)
        self.assertEqual(daily.prepare_candidates.call_args.kwargs["max_candidates"], 55)
        self.assertEqual([g["title"] for g in data["showcase_review"]], ["Game 1"])
        self.assertFalse(data["showcase_review"][0]["verified"])
        self.assertEqual(data["showcase_report"]["status"], "ok")
        self.assertIn("showcase_review", self.stdout.getvalue())
        self.assertEqual(len(json.loads(self.archive.read_text("utf-8"))["candidates"]), 5)
        self.assertNotIn("data/showcase_candidates.json", daily.SAFE_GIT_STAGE_PATHS)
        self.assertEqual(list((self.root / ".tmp").iterdir()), [])
        self.assertFalse((self.data / "approved_batch.json").exists())
        self.assertFalse((self.root / "docs").exists())

    def test_multiple_days_merge_provenance_retain_unresolved_and_recheck_catalog(self):
        first = report(lead(1), lead(2), lead(3), lead(4), lead(5))
        next_id = "sampleB1234"
        partial = report(lead(1, video=next_id, play_url=""), lead(6),
                         video=next_id, errors=[{"post": "1", "error": "unavailable"}])
        with patch.object(daily, "_fetch_showcases", side_effect=[first, partial, partial]):
            self.run_stage("--collect")
            save_json(self.data / "games.json", [lead(3)])
            save_json(self.data / "pending.json", [lead(4)])
            save_json(self.data / "seen.json", {"tweets": {"5": "accepted"}})
            self.run_stage("--collect")
            data = self.run_stage("--collect")
        rows = data["showcase_review"]
        self.assertEqual([r["title"] for r in rows], ["Game 1", "Game 6", "Game 2"])
        self.assertEqual(rows[0]["play_url"], "https://demo.example/1")
        self.assertEqual(len(rows[0]["sources"]), 2)
        self.assertEqual(data["showcase_report"]["status"], "partial")
        self.assertIn("WARNING", self.log.getvalue())
        history = json.loads(self.archive.read_text("utf-8"))
        self.assertEqual(len(history["videos"]), 2)
        self.assertEqual(len(history["candidates"]), 6)

    def test_timeouts_and_bad_reports_leave_last_good_file_intact(self):
        save_json(self.archive, report(lead(1)))
        before = self.archive.read_bytes()
        for result in (subprocess.TimeoutExpired("search", 90), RuntimeError("private error"), {}, {"videos": [{}]}):
            with self.subTest(result=result), patch.object(daily, "_fetch_showcases", side_effect=[result]):
                data = self.run_stage("--collect", "--skip-x")
                self.assertEqual(data["showcase_report"]["status"], "error")
                self.assertEqual(data["candidates"], self.original)
                self.assertEqual(data["showcase_review"][0]["title"], "Game 1")
                self.assertEqual(self.archive.read_bytes(), before)
        self.assertIn("WARNING", self.log.getvalue())
        self.assertNotIn("private error", self.log.getvalue())
        daily.collect_x_candidates.assert_not_called()

    def test_shared_play_link_and_first_clip_alias_are_reviewed_once(self):
        one = lead(10, play_url="https://demo.example/shared?utm_medium=news")
        same = lead(10, post_url=one["post_url"] + "/video/1", play_url="https://demo.example/shared")
        relay = lead(50, video="sampleB1234", play_url="https://demo.example/shared/")
        other = lead(10, post_url=one["post_url"] + "/video/2", play_url="https://other.example")
        with patch.object(daily, "_fetch_showcases", side_effect=[report(one), report(same, relay, other)]):
            self.run_stage("--collect")
            data = self.run_stage("--collect")
        self.assertEqual(len(data["showcase_review"]), 2)
        self.assertEqual(len(data["showcase_review"][0]["sources"]), 2)
        self.assertEqual(len(json.loads(self.archive.read_text("utf-8"))["candidates"]), 3)

    def test_chapter_catches_mower_without_a_play_link(self):
        mower = lead(77, "demo_only", title="An expanding lawn mower", text="A clip from a streamer")
        charts = lead(78, "demo_only", title="Dashboard", text="A new chart")
        empty = {"videos": [], "skipped": [{"reason": "topic"}], "candidates": [], "errors": []}
        with patch.object(daily, "_fetch_showcases", side_effect=[report(mower, charts), empty]):
            for _ in range(2):
                data = self.run_stage("--collect")
                self.assertEqual(data["showcase_report"]["status"], "ok")
                self.assertEqual([x["title"] for x in data["showcase_follow_up"]], [mower["title"]])
                self.assertEqual(data["showcase_review"], [])
                self.assertEqual(data["candidates"], self.original)

    def test_malformed_archive_is_not_replaced(self):
        self.archive.write_text("{broken", encoding="utf-8")
        with patch.object(daily, "_fetch_showcases", return_value=report(lead(1))):
            data = self.run_stage("--collect")
        self.assertEqual(data["candidates"], self.original)
        self.assertEqual(data["showcase_report"]["status"], "error")
        self.assertEqual(self.archive.read_text("utf-8"), "{broken")

    def test_heuristic_never_receives_showcase_rows(self):
        with patch.object(daily, "_fetch_showcases", return_value=report(lead(1))), \
                patch.object(daily, "heuristic_enrich", return_value=self.original) as enrich, \
                patch.object(daily, "run_commit_batch", return_value={}) as commit:
            data = self.run_stage("--auto-heuristic", "--no-push")
        self.assertEqual(len(data["showcase_review"]), 1)
        self.assertEqual(enrich.call_args.args[0], self.original)
        self.assertEqual(json.loads((self.data / "approved_batch.json").read_text("utf-8")), self.original)
        self.assertEqual(commit.call_args.kwargs["max_new"], 15)
        self.assertFalse(commit.call_args.kwargs["do_push"])
