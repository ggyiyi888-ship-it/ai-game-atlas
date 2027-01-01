"""Bilingual companion guides indexed by collection slug and durable game ID."""

from html import escape as esc
from pathlib import Path
import json
from scripts.tutorial_labs import lesson, render_demo
import re
from urllib.parse import urlsplit


def filename(slug, game_id):
    for part in (slug, game_id):
        if not re.fullmatch(r"[a-z0-9_-]+", part):
            raise ValueError(f"Invalid episode identifier {part!r}")
    return f"{slug}-{game_id}.html"


def load_episodes(collections, path):
    if not path:
        return
    for col in collections:
        slug = col["slug"]
        if not re.fullmatch(r"[a-z0-9_-]+", slug):
            continue
        src = Path(path).parent / "episode_guides" / (slug + ".json")
        if not src.is_file():
            continue
        guides = json.loads(src.read_text(encoding="utf-8"))
        story_path = src.with_suffix(".story.json")
        story = json.loads(story_path.read_text("utf-8")) if story_path.is_file() else {}
        items = col["items"] + col.get("further_reading", [])
        if not items or len(items) != len(guides) or {it["game_id"] for it in items} != set(guides):
            raise ValueError(f"{slug} game list and companion guides disagree")
        for it in items:
            gid = it["game_id"]
            it["guide_file"] = filename(slug, gid)
            it["guide"] = guides[gid]
            if gid in story:
                it["story"] = story[gid]
                if story[gid].get("timestamp"):
                    it["timestamp"] = story[gid]["timestamp"]
        col["_lab_sources"] = src.parent / slug
        yield col


def chip_link(url, label, primary=False):
    if urlsplit(url).scheme != "https" or not urlsplit(url).netloc:
        raise ValueError(f"Expected HTTPS for {label}")
    cls = "btn btn-primary" if primary else "btn"
    return f'<a class="{cls}" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)} ↗</a>'


def hub(episodes, en):
    blocks = []
    for col in episodes:
        slug = col["slug"]
        chips = []
        for it in col["items"]:
            chapter = it.get("timestamp") or f'#{it["num"]:02d}'
            chips.append(
                f'<a href="./{it["guide_file"]}" class="qs-item" style="display:flex;align-items:center;gap:11px;color:#eef3fb">'
                f'<span style="color:var(--mint);font-size:13px;font-variant-numeric:tabular-nums">{esc(chapter)}</span>'
                f'<span style="font-size:14px;font-weight:600">{esc(it["title"])}</span></a>'
            )
        link = 'All games and breakdowns →' if en else '本期游戏与拆解 →'
        title = col['title_en' if en else 'title_zh']
        related = "".join(
            f'<a class="btn" href="./{it["guide_file"]}">{esc(it["title"])}</a>'
            for it in col.get("further_reading", [])
        )
        if related:
            caption = "Further reading" if en else "延伸阅读"
            related = f'<details style="margin-top:18px"><summary style="cursor:pointer;color:var(--accent)">{caption}</summary><div class="doc-actions">{related}</div></details>'
        blocks.append(f"""
        <section class="guide-quickstart" id="{slug}" style="scroll-margin-top:98px">
          <div style="display:flex;align-items:baseline;flex-wrap:wrap;gap:12px;justify-content:space-between;margin-bottom:16px">
            <h2 style="margin:0;font-size:21px">{esc(title)}</h2>
            <a style="color:var(--mint)" href="../collections/{slug}.html">{link}</a>
          </div>
          <div style="display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(268px,100%),1fr))">{''.join(chips)}</div>
        {related}</section>""")
    if blocks:
        blocks.append("<h2>" + ("Open-source projects" if en else "开源项目深度拆解") + "</h2>")
    return "".join(blocks).strip()


def story_cards(it, en):
    cards = it.get("story", {}).get("cards", [])
    if not cards:
        return ""
    lang = 0 if en else 1
    heading = "Inside the game" if en else "原作要点"
    labels = {
        "play": ("Gameplay", "玩法观察"),
        "method": ("Design and process", "创作做法 · 概述"),
        "description": ("Creator’s description", "作者自述"),
        "code": ("Implementation", "代码要点"),
        "prompt": ("Creator’s brief · summary", "作者公开需求 · 概述"),
    }
    blocks = []
    for tag, zh, english in sorted(cards, key=lambda row: row[0] not in ("prompt", "description")):
        brief = it["guide"].get("brief", {}).get(tag)
        if brief:
            label = brief[lang]
            source = chip_link(brief[2], "Source" if en else "原文")
        else:
            label = labels[tag][lang]
            source = ""
        text = "<br>".join(esc(line.strip()) for line in (english if en else zh).split("|"))
        blocks.append(
            f'<div class="qs-item" data-origin="{esc(tag)}">'
            f'<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap">'
            f'<strong style="color:var(--mint);font-size:14px">{esc(label)}</strong>{source}</div>'
            f'<div style="margin-top:7px;line-height:1.6">{text}</div></div>'
        )
    return (f'<section id="original" class="guide-quickstart"><h3>{heading}</h3>'
            f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr));gap:10px">'
            f'{"".join(blocks)}</div></section>')


def article(shell, col, idx, game, repo_url, en, related=False):
    slug = col["slug"]
    sequence = col["further_reading"] if related else col["items"]
    it = sequence[idx]
    guide = it["guide"]
    tr = guide["en" if en else "zh"]
    name = it["guide_file"]
    zh_path, en_path = "/guides/" + name, "/en/guides/" + name
    prefix = "../../" if en else "../"
    category = (("Code walkthrough" if en else "源码实读") if guide["kind"] == "source"
                else ("Build breakdown" if en else "创作过程拆解"))
    cols_label = "All games" if en else "本期合集"
    index_label = "Source Guides" if en else "源码拆解专栏"
    ref_label = "Sources and further reading" if en else "参考资料"
    play = it.get("play_url") or game.get("play_url")
    is_project = urlsplit(play).hostname == 'github.com'
    play_label = ("Open project" if en else "打开项目") if is_project else ("Play game" if en else "打开游戏")
    poster = it.get("preview_poster") or game.get("preview_poster")
    video = game.get("preview_video")
    img = f'<img src="{prefix}{esc(poster)}" alt="{esc(it["title"])}">' if poster else ""
    if video:
        attr = f' poster="{prefix}{esc(poster)}"' if poster else ''
        img = f'<video controls muted playsinline preload="none"{attr} src="{prefix}{esc(video)}"></video>'
    steps = "".join(f'<h2>{i:02d} · {esc(t)}</h2><p>{esc(p)}</p>' for i, (t,p) in enumerate(tr["steps"],1))
    links = {url: label for label, url in guide["links"]}
    for url in it.get("story", {}).get("sources", []):
        links.setdefault(url, urlsplit(url).hostname or "Source")
    refs = "".join(chip_link(url, label) for url, label in links.items())
    heading = "Try it yourself" if en else "动手验证"
    back = f'<a href="../collections/{slug}.html#game-{it["num"]:02d}" class="btn">{slug.upper()} · {cols_label}</a>'
    meta = ("Further reading" if en else "延伸阅读") if related else f'#{it["num"]:02d}'
    if it.get("timestamp"):
        meta += " · " + esc(it["timestamp"])
    if related:
        back = f'<a href="./index.html#{slug}" class="btn">{index_label}</a>'
    tutorial = lesson(it,en)
    jump = ""
    if tutorial:
        lab_label = "Editor’s exercise ↓" if en else "本站编辑练习 ↓"
        if guide.get("lab"):
            lab_label = "Editor’s exercise & demo ↓" if en else "本站编辑练习与可运行示例 ↓"
        jump = f'<a href="#practice" class="btn btn-os">{lab_label}</a>'
        tutorial = "\n".join(line.rstrip() for line in tutorial.splitlines()) + "\n      "
    nav = []
    for j in (idx - 1, idx + 1):
        if 0 <= j < len(sequence):
            nxt = sequence[j]
            label = ("← " if j < idx else "") + nxt["title"] + (" →" if j > idx else "")
            nav.append(f'<a class="btn" href="./{nxt["guide_file"]}">{esc(label)}</a>')
    models = " / ".join(it["models"])
    body = f"""
    <article class="doc-article" style="overflow-wrap:anywhere">
      <div class="bread"><a href="./index.html#{slug}">{index_label}</a> / <a href="../collections/{slug}.html">{slug.upper()}</a> / {meta}</div>
      <div class="doc-meta"><span class="tag model">{category}</span><span>{esc(it['author'])} · {esc(models)}</span></div>
      <h1>{esc(it["title"])} · {esc(tr["title"])}</h1>
      <div class="doc-lead">{esc(tr['lead'])}</div>
      <div class="doc-actions">{jump}{chip_link(play, play_label, True)}{back}</div>
      <div class="doc-media">{img}</div>
      {story_cards(it, en)}{steps}
      <section class="guide-quickstart"><h3>{heading}</h3><p>{esc(tr['try'])}</p></section>
      <h2>{ref_label}</h2>
      <div class="doc-actions">{refs}</div>
      {tutorial}<nav class="doc-actions" style="border-top:1px solid var(--border);padding-top:20px">{''.join(nav)}</nav>
    </article>"""
    return shell(
        it["title"] + " · " + tr["title"] + " | AI Game Atlas", tr["lead"], body.strip(),
        css_href=prefix + "styles.css", home_href="../index.html", guides_href="./index.html",
        about_href="../about.html", privacy_href="../privacy.html", disclaimer_href="../disclaimer.html",
        canonical_path=en_path if en else zh_path, alt_zh_path=zh_path, alt_en_path=en_path,
        switch_href=("../../guides/" if en else "../en/guides/") + name,
        lang="en" if en else "zh-CN", repo_url=repo_url,
    )


def publish(shell, episodes, games, repo_url, zh_dir, en_dir):
    by_id = {g["id"]: g for g in games if g.get("id")}
    for col in episodes:
        for pos, it in enumerate(col["items"] + col.get("further_reading", [])):
            related = pos >= len(col["items"])
            idx = pos - len(col["items"]) if related else pos
            name = it["guide_file"]
            for en, folder in ((False, zh_dir), (True, en_dir)):
                if it["guide"].get("lab"):
                    labs = folder / "labs"
                    labs.mkdir(exist_ok=True)
                    demo = render_demo(it, en, col["_lab_sources"])
                    (labs / name).write_text(demo, encoding="utf8")
                page = article(shell, col, idx, by_id.get(it["game_id"], {}), repo_url, en, related)
                (folder / name).write_text(page, encoding="utf-8")
            yield "/guides/" + name, "/en/guides/" + name
