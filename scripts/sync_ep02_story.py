"""Import EP02 storyboard cards and final chapter marks without touching the exercises.

Run with the path to the video's studio folder. For in-progress storyboards use
--draft to import only available cards. Never estimate chapters from narration.
"""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
# Clip IDs in the editing project are stable. A new daily batch can reorder games.json.
CLIPS = {
    498: "el-grito-sagrado",
    682: "sunwind-aurelia",
    744: "duskward-cinder-warden-2",
    653: "slopwater-2",
    242: "uno-com-escada-a-fiat-uno-with-a-ladder-on-a-rac",
    802: "no-flat-ground",
    433: "les-glaneuses-2",
    184: "oil-paint-hand-painted-game",
    683: "vespers-of-the-drowned",
    234: "small-magic-wizard-sandbox",
    24: "wildbrush",
    299: "ruhrside-open-world-sandbox",
    505: "ashline",
}


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def read_times(rows):
    if [item["k"] for item in rows] != list(CLIPS):
        raise ValueError("Expected the final 13 chapters in episode order")
    times = {}
    last = -1
    for item in rows:
        value = item["timestamp"]
        if not re.fullmatch(r"\d{2}:[0-5]\d", value):
            raise ValueError(f"Bad chapter timestamp {value!r}")
        mins, sec = map(int, value.split(":"))
        if 60 * mins + sec <= last:
            raise ValueError("Chapter times must increase")
        times[item["k"]] = value
        last = 60 * mins + sec
    return times


def read_scene(path, key):
    scene = read(path)
    if scene["k"] != key:
        raise ValueError(f"Wrong clip in {path.name}")
    cards = []
    for beat in scene["beats"]:
        card = beat.get("card")
        if not card:
            continue
        if (len(card) != 3 or card[0] not in ("prompt", "method", "play", "code", "description")
                or not all(isinstance(x, str) and x.strip() for x in card)
                or re.search(r"[\u3400-\u9fff]", card[2])):
            raise ValueError(f"Invalid bilingual card in {path.name}: {card!r}")
        # The edit uses short visual labels. Attribute the web cards by the evidence.
        if key == 683 and card[0] == "prompt":
            card[0] = "description"  # the creator reported the request in a public post
        if key == 653 and "窗" in card[1]:
            card[0] = "play"  # an observation from the trailer
        cards.append(card)
    urls = list(dict.fromkeys(scene["sources"]))
    if not cards or not urls or any(urlsplit(x).scheme != "https" or not urlsplit(x).hostname for x in urls):
        raise ValueError(f"Missing cards or invalid links in {path.name}")
    return {"cards": cards, "sources": urls}


def sync(studio, data_dir, draft=False):
    col = next(x for x in read(data_dir / "collections.json") if x["slug"] == "ep02")
    if [it["game_id"] for it in col["items"]] != list(CLIPS.values()):
        raise ValueError("EP02 collection and storyboard order disagree")
    target = data_dir / "episode_guides" / "ep02.story.json"
    previous = read(target) if target.exists() else {}
    chapters = studio / "chapters.json"
    times = read_times(read(chapters)) if chapters.exists() or not draft else {}
    output = {}
    for key, gid in CLIPS.items():
        path = studio / f"{key}.json"
        old = previous.get(gid, {})
        entry = read_scene(path, key) if path.exists() or not draft else old
        if not entry:
            continue
        mark = times.get(key, old.get("timestamp"))
        if mark:
            entry["timestamp"] = mark
        output[gid] = entry
    if not output:
        raise ValueError("No storyboard files found")
    if output != previous:
        target.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"{len(output)} storyboards, {sum('timestamp' in x for x in output.values())} chapter marks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio", type=Path, help="Path to showcase_ep02_v7/studio")
    parser.add_argument("--draft", action="store_true", help="Allow partial cards and missing chapters")
    args = parser.parse_args()
    sync(args.studio, ROOT / "data", args.draft)
