import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_site import build_site
from scripts.episode_guides import load_episodes
from scripts.sync_ep02_story import CLIPS, read_times, sync


class TestEpisodeGuides(unittest.TestCase):
    def test_ep02_chapters_and_bilingual_navigation(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "data" / "collections.json"
        cols = json.loads(path.read_text("utf-8"))
        col = next(c for c in load_episodes(cols, path) if c["slug"] == "ep02")
        items = col["items"]
        self.assertEqual([x["num"] for x in items], list(range(1, 14)))
        self.assertEqual([x["game_id"] for x in items], list(CLIPS.values()))
        self.assertEqual(len(col["further_reading"]), 3)
        labs = [x["guide"]["lab"] for x in items if "lab" in x["guide"]]
        self.assertEqual(len(labs), 8)
        self.assertEqual(sum(len(x["steps"]) for x in labs), 24)
        workshops = [x["guide"]["workshop"] for x in items if "workshop" in x["guide"]]
        self.assertEqual([len(x["steps"]) for x in workshops], [3] * 5)
        self.assertEqual([x["num"] for x in items if "lab" in x["guide"]], list(range(1, 9)))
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
                    self.assertIn(f'#{item["num"]:02d} · {item["timestamp"]}', listing)
                    self.assertIn(item["timestamp"], hub)
                    self.assertLess(page.index('id="original"'), page.index('id="practice"'))
                    self.assertIn("Editor’s exercise" if base.name == "en" else "本站编辑练习", page)
                    self.assertEqual(page.count("data-origin="), len(item["story"]["cards"]))
                    for url in item["story"]["sources"]:
                        self.assertIn(url, page)
                    for tr in ("zh", "en"):
                        self.assertEqual(len(item["guide"][tr]["steps"]), 3)
                        self.assertTrue(item["guide"][tr]["try"])
                    if "lab" not in item["guide"]:
                        self.assertEqual(page.count('class="copy-code-btn"'), 3)
                        self.assertNotIn("./labs/", page)
                        self.assertNotIn(" download=", page)
                        continue
                    lab = item["guide"]["lab"]
                    self.assertEqual(page.count('class="copy-code-btn"'), len(lab["steps"]))
                    self.assertIn(f'./labs/{name}#1',page)
                    self.assertIn(' download="',page)
                    demo = (base / "guides" / "labs" / name).read_text("utf8")
                    self.assertIn("function draw(",demo)
                    self.assertIn("requestAnimationFrame",demo)
                    self.assertNotIn("@@",demo)
                    self.assertNotIn("<script src=",demo)
                sun = (base / "guides/ep02-sunwind-aurelia.html").read_text("utf8")
                self.assertIn("2131657235101045177", sun)
                self.assertIn("2131657587464478921", sun)
                self.assertIn("Rounds 2 and 3" if base.name == "en" else "第 2、3 轮", sun)
                cape = (base / "guides/ep02-vespers-of-the-drowned.html").read_text("utf8")
                self.assertIn('data-origin="description"', cape)
                self.assertNotIn('data-origin="prompt"', cape)
                lights = next(card for card in items[3]["story"]["cards"] if "窗" in card[1])
                self.assertEqual(lights[0], "play")

    def test_import_uses_final_timestamps_and_rejects_invalid_input(self):
        rows = [{"k": k, "timestamp": f"00:{i:02d}"} for i, k in enumerate(CLIPS)]
        self.assertEqual(read_times(rows)[505], "00:12")
        for invalid in (rows[::-1], rows[:-1], rows[:1] + [dict(rows[1], timestamp="00:00")] + rows[2:],
                        rows[:-1] + [dict(rows[-1], timestamp="00:60")]):
            with self.assertRaises(ValueError):
                read_times(invalid)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "episode_guides").mkdir()
            collection = [{"slug": "ep02", "items": [{"game_id": gid} for gid in CLIPS.values()]}]
            (folder / "collections.json").write_text(json.dumps(collection), "utf8")
            (folder / "chapters.json").write_text(json.dumps(rows), "utf8")
            for k in CLIPS:
                story = {"k": k, "beats": [{"seconds": 42, "card": ["play", "观察", "Observe"]}],
                         "sources": ["https://example.com/"]}
                (folder / f"{k}.json").write_text(json.dumps(story), "utf8")
            sync(folder, folder)
            path = folder / "episode_guides/ep02.story.json"
            content = path.read_bytes()
            self.assertEqual(json.loads(content)["ashline"]["timestamp"], "00:12")
            sync(folder, folder)
            self.assertEqual(path.read_bytes(), content)
            (folder / "505.json").write_text(json.dumps(dict(story, k=498)), "utf8")
            with self.assertRaises(ValueError):
                sync(folder, folder)
            self.assertEqual(path.read_bytes(), content)

    def test_missing_guide_is_detected_before_build(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "episode_guides"
            folder.mkdir()
            (folder / "ep.json").write_text("{}", encoding="utf8")
            with self.assertRaises(ValueError):
                list(load_episodes([{"slug": "ep", "items": [{"game_id": "g"}]}], Path(tmp) / "collections.json"))
