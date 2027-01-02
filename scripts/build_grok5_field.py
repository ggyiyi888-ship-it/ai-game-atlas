"""Bilingual project notes for the JavaScript King showcase, separate from our episodes."""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from scripts.creator_library import verified_mower

REFERENCE = "https://www.youtube.com/watch?v=x6FGEYNgBDY"
PATHS = ("/collections/grok5.html", "/en/collections/grok5.html")


def data_path(collections_path: Path) -> Path:
    return collections_path.with_name("grok5_field.json")


def _title(en: bool) -> str:
    return "Grok 5 Field Notes" if en else "Grok 5 创意观察"


def entry(en: bool, directory: str = "./collections") -> str:
    label = "20 projects" if en else "20 个作品"
    return (
        '<a class="nav-btn" style="display:inline-flex;align-items:center;gap:8px;margin:0 0 14px;'
        'color:var(--text);border-color:#345776;line-height:1.5;background:linear-gradient(100deg,#153249,#141e30)" '
        f'href="{directory}/grok5.html"><b style="color:#8cdcff">{_title(en)}</b><span>{label}</span> →</a>'
    )


def _read(path: Path) -> list[dict]:
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if sorted(row["n"] for row in rows) != list(range(1, 21)):
        raise ValueError(f"{path} must cover the 20 numbered sources exactly once")
    for row in rows:
        for key in ("source", "play", "more", "author_video", "earlier_build"):
            url = row.get(key)
            if not url and key != "source":
                continue
            parsed = urlsplit(url)
            if parsed.scheme not in ("https", "http") or not parsed.netloc:
                raise ValueError(f"Project {row['n']} has an invalid {key} link")
        for key in ("thumb", "clip"):
            if not re.fullmatch(r"assets/[\w./-]+", row[key]) or ".." in row[key]:
                raise ValueError(f"Unexpected preview path in {row['n']}")
        if row["kind"] not in ("game", "demo") or not re.fullmatch(r"\d\d:[0-5]\d", row["stamp"]):
            raise ValueError(f"Invalid project type or timestamp in {row['n']}")
        for lang in ("zh", "en"):
            if not all(row[lang][key].strip() for key in ("title", "idea", "method", "prompt")):
                raise ValueError(f"Project {row['n']} is missing {lang} notes")
    return sorted(rows, key=lambda row: (row["kind"] != "game", row["n"]))


def _link(url: str, label: str, css: str = "") -> str:
    return (
        f'<a class="{css}" href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
        f'{escape(label)} <span aria-hidden="true">↗</span></a>'
    )


def _card(row: dict, en: bool, copy_pre) -> str:
    base = "../../" if en else "../"
    item = row["en" if en else "zh"]
    minutes, seconds = map(int, row["stamp"].split(":"))
    stamp = _link(f"{REFERENCE}&t={60 * minutes + seconds}s", ("Video " if en else "原片 ") + row["stamp"], "fn-stamp")
    game = row["kind"] == "game"
    play = row.get("play") or ""
    playable = bool(game and play)
    if playable:
        status = "Playable" if en else "可试玩"
    elif game:
        status = "Demo only" if en else "仅演示"
    else:
        status = "Visual study" if en else "互动与视觉"
    if row.get("author_video"):
        actions = [_link(row["author_video"], "Creator video" if en else "作者原片"),
                   _link(row["source"], "Shared clip" if en else "转发片段")]
    else:
        actions = [_link(row["source"], "Original post" if en else "原帖")]
    if row.get("earlier_build"):
        actions.append(_link(row["earlier_build"], "Play earlier Opus 5.5 version" if en else "试玩旧版 · Opus 5.5"))
    if play:
        label = ("Play" if en else "试玩") if game else ("Explore" if en else "体验")
        actions.insert(0, _link(play, label, "fn-play"))
    if row.get("guide_id"):
        glabel = "5-Step Guide" if en else "5 步拆解教程"
        actions.insert(
            1 if play else 0,
            f'<a class="fn-guide" href="../guides/{escape(str(row["guide_id"]))}.html">{glabel} <span aria-hidden="true">→</span></a>',
        )
    if row.get("more") and row["more"] not in (play, row["source"]):
        repo = urlsplit(row["more"]).hostname == "github.com"
        label = ("GitHub" if en else "代码仓库") if repo else ("Project" if en else "项目链接")
        actions.append(_link(row["more"], label))
    title = escape(item["title"])
    preview = ("Preview " if en else "预览 · ") + title
    method = "Build notes &amp; prompt" if en else "做法与练习提示词"
    prompt = "Practice prompt by AI Game Atlas" if en else "练习提示词 · AI Game Atlas 整理"
    other_title = escape(row["zh" if en else "en"]["title"])
    return f"""
    <article class="fn-card" id="project-{row['n']:02}" data-kind="{row['kind']}"
             data-playable="{int(playable)}" data-search="{other_title}">
      <div class="fn-media">
        <video muted playsinline controls loop preload="none" poster="{base}{escape(row['thumb'])}"
               src="{base}{escape(row['clip'])}" aria-label="{preview}"></video>
        <button type="button" class="fn-preview" hidden aria-label="{preview}" aria-pressed="false">
          <span aria-hidden="true"></span>
        </button>
        <span class="fn-status">{status}</span>
      </div>
      <div class="fn-body">
        <div class="fn-meta"><b>{row['n']:02}</b><span>{escape(row['creator'])}</span>{stamp}</div>
        <h2>{title}</h2>
        <p>{escape(item['idea'])}</p>
        <div class="fn-links">{''.join(actions)}</div>
        <details>
          <summary>{method}</summary>
          <p>{escape(item['method'])}</p>
          <div class="fn-prompt">{prompt}</div>
          {copy_pre(item['prompt'], en)}
        </details>
      </div>
    </article>"""


def _body(rows: list[dict], en: bool, copy_pre) -> str:
    base = "../../" if en else "../"
    games = [row for row in rows if row["kind"] == "game"]
    playable = sum(bool(row.get("play")) for row in games)
    featured = next(row for row in rows if row["n"] == 14)
    name = escape(featured["en" if en else "zh"]["title"])
    caption = (
        "What changes when a lawn mower grows wider or golfers get jetpacks? "
        "Explore the ideas behind 20 projects and try a small build of your own."
        if en else
        "割草机能向两侧展开，高尔夫球手背上了喷气背包。看看创作者改了哪条规则，再用练习提示词试做一个小原型。"
    )
    labels = [
        ("all", "All" if en else "全部", len(rows)),
        ("game", "Games" if en else "游戏", len(games)),
        ("play", "Playable" if en else "可试玩", playable),
        ("demo", "UI &amp; visuals" if en else "互动与视觉", len(rows) - len(games)),
    ]
    buttons = "".join(
        f'<button type="button" data-view="{key}" aria-pressed="{str(key == "all").lower()}">'
        f'{label} <span>{count}</span></button>' for key, label, count in labels if count
    )
    search = "Find a title, creator or time" if en else "搜索作品、作者或时间"
    source = _link(REFERENCE, "Watch JavaScript King’s video" if en else "观看 JavaScript King 原片")
    picks = "Video Picks" if en else "视频合集"
    headline = "Field Notes" if en else "创意观察"
    collection = "20 creator projects" if en else "20 个创意项目"
    empty = "No matches. Try a different title or filter." if en else "没有匹配的作品，换个关键词或分类试试。"
    return f"""
    <style>{_CSS}</style>
    <div class="fn">
      <div class="bread"><a href="./index.html">{picks}</a> / {_title(en)}</div>
      <header class="fn-intro">
        <div>
          <strong class="fn-edition">{collection}</strong>
          <h1><span>Grok 5</span> {headline}</h1>
          <p>{caption}</p>
          {source}
        </div>
        <a class="fn-cover" href="#project-14">
          <img width="640" height="360" src="{base}{escape(featured['thumb'])}" alt="" fetchpriority="high">
          <span>{name} <i aria-hidden="true">↓</i></span>
        </a>
      </header>
      <div class="fn-controls" hidden>
        <div class="fn-filters" role="group" aria-label="{'Filter' if en else '筛选'}">{buttons}</div>
        <input type="search" placeholder="{search}" aria-label="{search}">
      </div>
      <p class="fn-empty" hidden role="status">{empty}</p>
      <section class="fn-grid" aria-label="{collection}">
        {''.join(_card(row, en, copy_pre) for row in rows)}
      </section>
    </div>
    <script>{_SCRIPT}</script>"""


def publish(path: Path, zh_dir: Path, en_dir: Path, repo_url: str, shell, copy_pre, active_games=()) -> None:
    rows = _read(path)
    mower = next((g for g in active_games if verified_mower(g)), None)
    if mower:
        project = next(r for r in rows if r["n"] == 2)
        project["play"] = mower["play_url"]
        project["zh"]["idea"] = "在《The Duke’s Grounds》的南草坪上展开刀盘割草，接近树丛时收起两侧刀盘穿过窄路。下方可直接试玩 Max Blade 的 Grok 5 版本。"
        project["en"]["idea"] = "Start on The South Lawn in Max Blade’s Grok 5 game The Duke’s Grounds. Lower the decks to cut a wide path and fold them back up to slip between the trees."
    for en, directory in ((False, zh_dir), (True, en_dir)):
        lead = (
            "20 Grok 5 projects with short previews, links to the creators, and practice prompts."
            if en else "按原片时间找到 20 个 Grok 5 作品、作者原帖、游戏试玩入口和练习提示词。"
        )
        page = shell(
            f"{_title(en)} · AI Game Atlas", lead, _body(rows, en, copy_pre),
            css_href="../../styles.css" if en else "../styles.css",
            home_href="../index.html", guides_href="../guides/index.html",
            collections_href="./index.html", about_href="../about.html",
            privacy_href="../privacy.html", disclaimer_href="../disclaimer.html",
            canonical_path=PATHS[int(en)], alt_zh_path=PATHS[0], alt_en_path=PATHS[1],
            switch_href="../../collections/grok5.html" if en else "../en/collections/grok5.html",
            lang="en" if en else "zh-CN", repo_url=repo_url,
        )
        (directory / "grok5.html").write_text("\n".join(line.rstrip() for line in page.splitlines()) + "\n", encoding="utf-8")


_CSS = r"""
.fn{padding:24px 0 60px;overflow-wrap:anywhere}
.fn [hidden]{display:none!important}
.fn :focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.fn-intro{display:grid;grid-template-columns:1fr .89fr;gap:32px;align-items:center;
  background:linear-gradient(115deg,#102738,#0c1420 65%);border-radius:20px;overflow:hidden;border:1px solid #29425b}
.fn-intro>div{padding:26px 0 26px clamp(20px,3.2vw,46px)}
.fn-edition{color:var(--mint);font-size:13px;letter-spacing:.07em}
.fn-edition:before{content:'';display:inline-block;width:22px;border-top:2px solid;vertical-align:middle;margin-right:10px}
.fn-intro h1{font-size:clamp(32px,4vw,52px);line-height:1.15;letter-spacing:-.04em;margin:10px 0 14px}
.fn-intro h1 span{color:#87d7ff}
.fn-intro p{font-size:16px;line-height:1.75;color:#c7d6e5;margin:0 0 16px;max-width:33em}
.fn-intro div a{color:var(--accent);font-size:14px;font-weight:600}
.fn-cover{position:relative;display:block;align-self:stretch;min-height:236px;isolation:isolate;overflow:hidden}
.fn-cover img,.fn-cover:after{position:absolute;inset:0;height:100%;width:100%;object-fit:cover;z-index:-2}
.fn-cover:after{background:linear-gradient(0deg,#020b16ed,transparent 56%),linear-gradient(90deg,#0c1420,transparent 24%);z-index:-1;content:''}
.fn-cover>span{position:absolute;left:9%;right:5%;bottom:8%;display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:18px;font-weight:700;color:#fff}
.fn-cover i{display:grid;place-items:center;background:var(--mint);color:#081b20;flex:none;height:34px;width:34px;border-radius:50%;font-style:normal}
.fn-controls{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-top:28px}
.fn-filters,.fn-links{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.fn-filters button,.fn-controls input{border-radius:10px;border:1px solid var(--border-hi);background:#101925;color:#c9d7ed;font-size:14px;padding:8px 14px}
.fn-filters button{white-space:nowrap;cursor:pointer;font-weight:600}
.fn-filters button span{font-size:12px;opacity:.84;font-weight:500;margin-left:4px}
.fn-filters button[aria-pressed=true]{background:#8cdcff;border-color:#8cdcff;color:#0c1e2c}
.fn-filters button:hover,.fn-controls input:focus{border-color:var(--accent)}
.fn-controls input{min-width:0;width:min(270px,100%)}
.fn-controls input::placeholder{color:var(--muted)}
.fn-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 20px;margin-top:20px}
.fn-grid:has(details[open]){align-items:start}
.fn-card{display:flex;flex-direction:column;border:1px solid var(--border);border-radius:16px;overflow:hidden;background:var(--surface);scroll-margin-top:112px}
.fn-card:hover,.fn-card:focus-within{border-color:var(--border-hi)}
.fn-card:target{border-color:var(--mint)}
.fn-media{aspect-ratio:16/9;position:relative;background:#090e16}
.fn-media video{object-fit:cover;position:absolute;inset:0;width:100%;height:100%;display:block}
.fn-preview{position:absolute;inset:0;cursor:pointer;background:none;border:none}
.fn .fn-preview:focus-visible{outline-offset:-4px}
.fn-preview span{display:grid;place-items:center;position:absolute;bottom:12px;right:12px;width:36px;height:36px;border-radius:50%;border:1px solid #ffffff90;background:#060b14bd;color:#fff}
.fn-preview span:after{content:'';border:6px solid transparent;border-right:0;border-left:10px solid;margin-left:3px}
.fn-preview[aria-pressed=true] span:after{margin:0;border:solid;border-width:0 3px;width:4px;height:12px}
.fn-status{position:absolute;top:12px;left:12px;font-size:12px;font-weight:700;padding:4px 9px;color:#f2f7ff;background:#07121fdb;border-radius:6px;pointer-events:none}
.fn-card[data-playable="1"] .fn-status{background:var(--mint);color:#08252a}
.fn-body{display:flex;flex:1;flex-direction:column;padding:16px 18px 0}
.fn-meta{display:flex;gap:9px;align-items:baseline;color:#adc1d7;font-size:13px;line-height:1.4}
.fn-meta b{flex:none;white-space:nowrap;font-variant-numeric:tabular-nums;letter-spacing:.06em;color:var(--mint);font-size:14px}
.fn-stamp{margin-left:auto;font-variant-numeric:tabular-nums;white-space:nowrap}
.fn-body h2{font-size:21px;line-height:1.28;margin:9px 0}
.fn-body p{margin:0 0 16px;color:#c5d1e3;line-height:1.72;font-size:14.5px}
.fn-links{margin-top:auto;padding-bottom:14px;gap:6px 16px;min-height:47px}
.fn-links a,.fn-body summary{font-size:14px;font-weight:600;color:var(--accent)}
.fn-links .fn-play{background:var(--mint-soft);color:var(--mint);border-radius:8px;padding:5px 14px}
.fn-links .fn-guide{background:#182a42;color:#8cdcff;border:1px solid #355d86;border-radius:8px;padding:4px 12px}
.fn-links .fn-guide:hover{border-color:#8cdcff;text-decoration:none}
.fn-links a:hover,.fn-stamp:hover,.fn-intro div a:hover{text-decoration:underline}
.fn-body details{border-top:1px solid var(--border)}
.fn-body summary{cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 0;color:#eef3fb}
.fn-body summary::-webkit-details-marker{display:none}
.fn-body summary:after{content:'+';font:20px/1 monospace;color:var(--accent)}
.fn-body details[open] summary:after{content:'−'}
.fn-prompt{color:#d6bdff;font-size:13px;font-weight:600}
.fn .code-copy-wrap pre{padding:44px 14px 14px;font-family:inherit;font-size:14px;line-height:1.7;word-break:normal;overflow-wrap:anywhere;margin-bottom:18px}
@media(max-width:1040px){.fn-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:820px){
  .fn-controls input{width:100%}.fn-intro{gap:12px}.fn-intro p{font-size:14px}
}
@media(max-width:680px){
  .fn{padding:16px 0 32px}.fn-intro,.fn-grid{grid-template-columns:minmax(0,1fr)}
  .fn-intro{gap:0}.fn-intro>div{padding:20px 18px 12px}
  .fn-cover{min-height:0;aspect-ratio:2.35/1}
  .fn-cover:after{background:linear-gradient(0deg,#020b16f0,transparent 63%),linear-gradient(180deg,#0f1f2e,transparent 25%)}
  .fn-cover>span{left:6%;font-size:16px}.fn-controls{gap:10px;margin-top:18px}
  .fn-filters{gap:6px}.fn-filters button{padding:8px 10px;font-size:13px}
  .fn-grid{gap:16px;margin-top:14px}
}
@media(max-width:450px){
  .fn-filters{display:grid;grid-template-columns:1fr 1fr;width:100%}
  .fn-filters button{padding:8px;white-space:normal}
}
"""


_SCRIPT = r"""
(() => {
  const root = document.querySelector('.fn');
  const cards = [...root.querySelectorAll('.fn-card')];
  const filters = [...root.querySelectorAll('[data-view]')];
  const search = root.querySelector('input[type=search]');
  let active = 'all';
  const matches = card => active === 'all' || active === card.dataset.kind ||
                          (active === 'play' && card.dataset.playable === '1');
  function show(view) {
    active = view;
    const normalized = value => value.toLowerCase().replace(/[’‘']/g, '');
    const term = normalized(search.value.trim());
    let count = 0;
    filters.forEach(btn => btn.setAttribute('aria-pressed', btn.dataset.view === view));
    cards.forEach(card => {
      const terms = normalized(card.dataset.search + ' ' + card.textContent);
      card.hidden = !(matches(card) && terms.includes(term));
      if (card.hidden) card.querySelector('video').pause();
      else count++;
    });
    root.querySelector('.fn-empty').hidden = count !== 0;
  }
  filters.forEach(btn => btn.addEventListener('click', () => show(btn.dataset.view)));
  search.addEventListener('input', () => show(active));
  root.querySelector('.fn-controls').hidden = false;
  root.querySelector('.fn-cover').addEventListener('click', () => {
    search.value = '';
    show('all');
  });
  function syncLink() {
    const current = cards.find(card => '#' + card.id === location.hash);
    const alternate = document.querySelector('.lang-switch');
    if (alternate) alternate.hash = current ? location.hash : '';
    if (current && current.hidden) {
      search.value = '';
      show('all');
      current.scrollIntoView();
    }
  }
  syncLink();
  window.addEventListener('hashchange', syncLink);
  const observer = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) if (!entry.isIntersecting) entry.target.pause();
  }) : null;
  let playing;
  cards.forEach(card => {
    const video = card.querySelector('video'), button = card.querySelector('.fn-preview');
    video.controls = false;
    button.hidden = false;
    if (observer) observer.observe(video);
    button.addEventListener('click', () => {
      if (!video.paused) return video.pause();
      if (playing && playing !== video) playing.pause();
      playing = video;
      video.play().catch(error => {
        if (error.name !== 'AbortError') {
          button.hidden = true;
          video.controls = true;
        }
      });
    });
    video.addEventListener('play', () => button.setAttribute('aria-pressed', 'true'));
    video.addEventListener('pause', () => button.setAttribute('aria-pressed', 'false'));
  });
})();
"""
