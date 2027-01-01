import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_site import build_site
from scripts.episode_guides import load_episodes


class TestEpisodeGuides(unittest.TestCase):
    def test_ep02_chapters_and_bilingual_navigation(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "data" / "collections.json"
        cols = json.loads(path.read_text("utf-8"))
        col = next(c for c in load_episodes(cols, path) if c["slug"] == "ep02")
        items = col["items"]
        self.assertEqual([x["num"] for x in items], list(range(1, 9)))
        self.assertEqual(len({x["game_id"] for x in items}), 8)
        self.assertEqual(len(col["further_reading"]), 7)
        self.assertEqual(sum(len(x["guide"]["lab"]["steps"]) for x in items), 24)
        times = [x["timestamp"] for x in items]
        self.assertEqual(times[0], "00:00")
        self.assertEqual(times, sorted(set(times)))
        with TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            build_site([], docs, Path(tmp) / "README.md", collections_path=path)
            sitemap = (docs / "sitemap.xml").read_text("utf8")
            for base in (docs, docs / "en"):
                listing = (base / "collections/ep02.html").read_text("utf8")
                hub = (base / "guides/index.html").read_text("utf8")
                self.assertIn('id="ep02"', hub)
                for extra in col["further_reading"]:
                    self.assertNotIn("timestamp",extra)
                    self.assertIn(extra["guide_file"],hub)
                    self.assertNotIn(extra["guide_file"],listing)
                    self.assertTrue((base/"guides"/extra["guide_file"]).exists())
                idx = 0
                for item in items:
                    name = item["guide_file"]
                    self.assertIn(f'href="../guides/{name}"', listing)
                    idx = hub.index(f'href="./{name}"', idx) + 1
                    page = (base / "guides" / name).read_text("utf8")
                    self.assertIn(item["timestamp"], page)
                    self.assertIn(f'ep02.html#game-{item["num"]:02d}', page)
                    self.assertIn(f"/guides/{name}", sitemap)
                    self.assertIn(f"/en/guides/{name}", sitemap)
                    lab = item["guide"]["lab"]
                    self.assertEqual(page.count('class="copy-code-btn"'), len(lab["steps"]))
                    self.assertIn(f'./labs/{name}#1',page)
                    self.assertIn(' download="',page)
                    demo = (base / "guides" / "labs" / name).read_text("utf8")
                    self.assertIn("function draw(",demo)
                    self.assertIn("requestAnimationFrame",demo)
                    self.assertNotIn("@@",demo)
                    self.assertNotIn("<script src=",demo)
                    for tr in ("zh", "en"):
                        self.assertEqual(len(item["guide"][tr]["steps"]), 3)
                        self.assertTrue(item["guide"][tr]["try"])

    def test_missing_guide_is_detected_before_build(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "episode_guides"
            folder.mkdir()
            (folder / "ep.json").write_text("{}", encoding="utf8")
            with self.assertRaises(ValueError):
                list(load_episodes([{"slug": "ep", "items": [{"game_id": "g"}]}], Path(tmp) / "collections.json"))
