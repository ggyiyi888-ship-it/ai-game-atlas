import json
from unittest.mock import patch

from scripts import build_grok5_field, build_maxblade, creator_library as c, daily_pipeline as dp
from scripts.common import load_json, save_json


def library():
    items = [
        {"kind": "game", "id": "grok-mower", "model": "grok", "test": "mower",
         "title": "Saturday", "url": "/g/grok-mower/"},
        {"kind": "game", "id": "grok5-mower", "model": "new", "test": "mower",
         "title": "The Duke's Grounds", "url": "/g/grok5-mower/"},
        {"kind": "print", "id": "new-print", "model": "new", "test": "fidget"},
    ]
    return "window.SLOP_LIBRARY = " + json.dumps(
        {"models": [{"id": "new", "name": "Grok 5"}], "items": items}) + ";"


def fake(url):
    if url == c.OPEN:
        return ('<a href="/@maxblade/ship" data-admin-title="MAYDAY">Play</a>'
                '<a href="/@maxblade/ship">MAYDAY</a><a href="/@someone/second">Other</a>')
    if url == c.LIB:
        return '<script src="/data/library.js?v=100"></script>'
    assert url == c.HOME + "/data/library.js?v=100"
    return library()


def init(root):
    save_json(root / "config/showcase_channels.json", {"maxblade": True})


def approval():
    target = c.parse_library(library())[0][1]
    return dict(target, play_verified=True, play_evidence="Cut grass and folded both decks",
                verified_grok5_mower=True, opening_scene="The South Lawn", folding_decks=True,
                preview_video="assets/media/mb-grok5-mower.mp4", preview_poster="assets/media/poster.webp")


def test_sources_dedupe_and_priority(tmp_path):
    init(tmp_path)
    r = c.collect_maxblade(tmp_path, fake)
    assert r["total"] == 3 and r["sources"]["slopmaxing"]["excluded"] == 1
    assert len(r["watch"]["matches"]) == 1 and r["watch"]["state"] == "verify_now"
    assert r["review"][0]["title"] == "The Duke's Grounds"
    assert all(not row["verified"] for row in r["review"])
    assert not (tmp_path / "data/games.json").exists()
    assert not c._match("The Duke's Lawn", "mower", "Claude Opus 5.5", "opus-mower")
    assert not c._match("Saturday", "mower", "Grok 4.7", "grok-mower")
    assert not c._match("MAYDAY", "other", "Grok 5", "og-mayday")


def test_outage_and_retry(tmp_path):
    init(tmp_path)
    c.collect_maxblade(tmp_path, fake)
    r = c.collect_maxblade(tmp_path, lambda url: fake(url) if url == c.OPEN else "")
    assert r["status"] == "partial" and r["watch"]["state"] == "incomplete"
    assert [x["title"] for x in r["review"]] == ["MAYDAY"]
    cache = tmp_path / "data/maxblade_candidates.json"
    before = cache.read_bytes()
    assert c.collect_maxblade(tmp_path, lambda url: "")["status"] == "error"
    assert before == cache.read_bytes()
    assert c.collect_maxblade(tmp_path, fake)["needs_review"] == 3


def test_guard_and_multiple_hosts(tmp_path):
    init(tmp_path)
    a = approval()
    for edit in (dict(play_verified=False), dict(folding_decks=False), dict(opening_scene="Other"),
                 dict(models=["Grok 4.7"]), dict(verified_grok5_mower=False), dict(stale=True),
                 dict(play_url=c.HOME + "/g/opus-mower/"), dict(play_url="https://slopmaxing.com.evil/g/g/"),
                 dict(play_url="https://opengame.io/@nobody/other")):
        assert not dp._normalize_approved_entry(dict(a, **edit), set(), "2027-01-01")["play_url"]
    accepted = dp._normalize_approved_entry(a, set(), "2027-01-01")
    assert c.verified_mower(accepted) and accepted["play_url"] == a["play_url"]
    second = dict(a, id="mb-og-mower", play_url="https://opengame.io/@maxblade/grounds")
    assert c.already_handled(second, [accepted], {})
    save_json(tmp_path / "data/games.json", [accepted])
    assert c.collect_maxblade(tmp_path, fake)["watch"]["state"] == "published"
    save_json(tmp_path / "data/games.json", [dict(accepted, play_url=c.HOME + "/g/old/")])
    assert c.collect_maxblade(tmp_path, fake)["review"][0]["status"] == "needs_recheck"
    seen = {"urls": {a["play_url"].rstrip("/"): "no_video"}}
    assert not c.already_handled(a, [], seen)
    assert c.already_handled(dict(a, source_channel="other"), [], seen)


def test_collect_and_pending(tmp_path):
    init(tmp_path)
    report = c.collect_maxblade(tmp_path, fake)
    with patch.object(dp, "collect_maxblade", return_value=report), \
         patch.object(dp, "collect_public_candidates", return_value=([], {})), \
         patch.object(dp, "_showcase_review", return_value=({"status": "ok", "instruction": ""}, [])):
        result = dp.run_collect_stage(tmp_path, skip_x=True)
    assert result["maxblade_report"]["mower_status"] == "verify_now"
    data = load_json(tmp_path / "data/candidates.json", {})
    assert data["candidates"] == [] and len(data["maxblade_review"]) == 3
    batch = tmp_path / "batch.json"
    save_json(batch, [approval()])
    pending = tmp_path / "data/pending.json"
    assert dp.run_commit_batch(tmp_path, batch, review_mode=True)["pending_added"] == 1
    save_json(batch, load_json(pending, []))
    with patch.object(dp, "_has_valid_preview_video", return_value=True), \
         patch.object(dp, "build_site", return_value={"active_count": 1}), \
         patch.object(dp, "detect_repo_slug", return_value="test"):
        result = dp.run_commit_batch(tmp_path, batch, skip_gifs=True)
        assert result["published_added"] == 1 and load_json(pending, []) == []
        assert dp.run_commit_batch(tmp_path, batch, skip_gifs=True)["published_added"] == 0
    rows = load_json(tmp_path / "data/games.json", [])
    assert rows[0]["id"] == approval()["id"] and c.verified_mower(rows[0])
    assert len(build_maxblade.members(rows)) == 1


def test_extra_creator_slot_and_early_x_lead(tmp_path):
    init(tmp_path)
    handles = [f"creator{i}" for i in range(13)]
    save_json(tmp_path / "config/creators.json", handles)
    item = {"title": "Early test", "play_url": c.HOME + "/g/trial/", "author": "@_MaxBlade"}
    report = c.collect_maxblade(tmp_path, fake)
    with patch.object(dp, "collect_maxblade", return_value=report), \
         patch.object(dp, "collect_x_candidates", return_value=([item], {"status": "ok"})) as x, \
         patch.object(dp, "prepare_candidates", return_value=([], [])), \
         patch.object(dp, "collect_public_candidates", return_value=([], {})), \
         patch.object(dp, "_showcase_review", return_value=({"status": "ok", "instruction": ""}, [])):
        result = dp.run_collect_stage(tmp_path)
    assert x.call_args.kwargs["max_creators"] == 11
    assert x.call_args.args[2][:11] == ["_MaxBlade"] + handles[:10]
    assert result["maxblade_watch"]["x_leads"][0]["play_url"] == item["play_url"]


def test_bilingual_grok_card_switch(tmp_path):
    from pathlib import Path
    zh = tmp_path / "zh"
    en = tmp_path / "en"
    zh.mkdir()
    en.mkdir()
    data = Path(__file__).resolve().parents[1] / "data/grok5_field.json"
    for approved in (False, True):
        rows = [approval()] if approved else []
        build_grok5_field.publish(data, zh, en, "", lambda a,b,body,**kw: body, lambda *a,**kw: "", rows)
        for folder in (zh, en):
            html = (folder / "grok5.html").read_text(encoding="utf8")
            assert (approval()["play_url"] in html) == approved
            assert "https://slopmaxing.com/g/opus-mower/" in html
