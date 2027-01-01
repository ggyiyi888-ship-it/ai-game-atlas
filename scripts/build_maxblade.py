"""A bilingual gallery from the same active records as the main catalogue."""
from html import escape

from scripts.creator_library import LIB, OPEN, verified_mower

PATHS = ("/collections/max-blade.html", "/en/collections/max-blade.html")
LABELS = {"mower": ("庄园割草", "Mowing"), "subway": ("换轨跑酷", "Runners"),
          "onlyup": ("高空攀登", "Climbing"), "other": ("其他作品", "More games")}


def members(games):
    return [g for g in games if g.get("play_url") and g.get("preview_video")
            and g.get("status", "active") == "active" and g.get("author") == "@_MaxBlade"
            and (g.get("source_channel") == "maxblade" or g.get("id") == "the-dukes-lawn")]


def entry(en, directory="./collections"):
    text = "Max Blade games" if en else "Max Blade 作品库"
    return (f'<a class="nav-btn" href="{directory}/max-blade.html" '
            'style="display:inline-flex;margin:0 0 14px;color:var(--mint);border-color:#346257">'
            f'{text} →</a>')


def family(g):
    if g["id"] == "the-dukes-lawn":
        return "mower"
    return g["series"] if g.get("series") in LABELS else "other"


def _card(g, en, i):
    base = "../../" if en else "../"
    tag = family(g)
    title = escape(g["title"])
    play = "Play" if en else "去试玩"
    origin = "Source" if en else "出处"
    blurb = escape(g["summary_en" if en else "summary_zh"])
    model = escape(" · ".join(g.get("models") or [])) or "OpenGame"
    loading = "eager" if i < 3 else "lazy"
    poster = base + escape(g["preview_poster"] or g["gif"])
    prompt = "Preview" if en else "实录"
    return f"""<article class="mb-tile" id="{escape(g["id"])}" data-kind="{tag}">
      <button type="button" class="mb-preview" data-src="{base}{escape(g['preview_video'])}"
        aria-pressed="false" aria-label="{prompt} · {title}">
        <img width="640" height="360" src="{poster}" loading="{loading}" alt="">
        <span>▶ {prompt}</span>
      </button>
      <div class="mb-info">
        <small>{LABELS[tag][en]}　/　{model}</small>
        <h2>{title}</h2>
        <p>{blurb}</p>
        <div class="mb-row">
          <a target="_blank" rel="noopener noreferrer" href="{escape(g['post_url'] or g['author_url'])}">{origin}</a>
          <a class="mb-play" target="_blank" rel="noopener noreferrer" href="{escape(g['play_url'])}">{play} ↗</a>
        </div>
      </div>
    </article>"""


def _body(games, en, has_field):
    n = len(games)
    feature = next((g for g in games if verified_mower(g)), None)
    order = [feature["id"]] if feature else []
    order += ["mb-og-waffle-peak", "mb-helium-onlyup", "mb-neon-subway-blender", "mb-sol62-mower",
              "mb-chef-clash", "mb-og-mayday", "the-dukes-lawn", "mb-og-double-wide"]
    games = sorted(games, key=lambda g: order.index(g["id"]) if g["id"] in order else len(order))
    search = "Search game or model" if en else "搜索游戏名、模型或操作"
    filters = [("all", ("全部", "All"), n)] + [(k, t, sum(family(g) == k for g in games))
                                               for k, t in LABELS.items()]
    buttons = "".join(f'<button data-filter="{k}" aria-pressed="{str(k == "all").lower()}">'
                      f'{t[en]} <b>{count}</b></button>' for k, t, count in filters if count)
    status = ("Grok 5 mower · Play The Duke’s Grounds" if en else "Grok 5 割草机 · 试玩 The Duke’s Grounds") if feature else (
        "Grok 5 mower · The Duke’s Grounds has no verified play link yet." if en
        else "Grok 5 割草机《The Duke’s Grounds》尚未核实到公开试玩入口。")
    href = "#" + feature["id"] if feature else "./grok5.html#project-02"
    link = f'<a class="mb-status" href="{href}">{status} ↗</a>' if has_field or feature else status
    heading = "Max Blade games" if en else "Max Blade 作品库"
    intro = ("Compare different takes on the same game. Click a still to watch our gameplay clip, or play on the creator’s site."
             if en else "同一道题，换个模型，游戏会变成什么样？点击画面看实录，或直接去作者网站试玩。")
    collection = "Games" if en else "游戏列表"
    empty = "No matches. Try another game or model." if en else "没有匹配的游戏，换个关键词试试。"
    artwork = next((g for g in games if g["id"] == "mb-sol62-mower"), games[0])
    base = "../../" if en else "../"
    return f"""<style>{CSS}</style>
    <div class="mb">
      <section class="mb-head">
        <div><small>CREATOR　/　@_MAXBLADE　·　{n} {"GAMES" if en else "款可试玩"}</small>
          <h1>{heading}</h1>
          <p>{intro}</p>
          <div class="mb-origin"><a href="{LIB}" target="_blank" rel="noopener">Slopmaxing ↗</a>
          <a href="{OPEN}" target="_blank" rel="noopener">OpenGame ↗</a></div>
        </div>
        <a class="mb-feature" href="#{escape(artwork['id'])}">
          <img src="{base}{escape(artwork['preview_poster'])}" width="640" height="360" alt="" fetchpriority="high">
          <strong>{escape(artwork['title'])}　↓</strong>
        </a>
      </section>
      <aside>{link}</aside>
      <div class="mb-filter" hidden>{buttons}<input type="search" aria-label="{search}" placeholder="{search}"></div>
      <p role="status" hidden>{empty}</p>
      <section class="mb-grid" aria-label="{collection}">
        {''.join(_card(g, en, i) for i, g in enumerate(games))}
      </section>
    </div>
    <script>{SCRIPT}</script>"""


def publish(games, zh_dir, en_dir, repo_url, shell, has_field):
    for en, folder in ((False, zh_dir), (True, en_dir)):
        title = "Max Blade games" if en else "Max Blade 作品库"
        desc = (f"Try {len(games)} Max Blade games with gameplay clips and controls." if en
                else f"实测 {len(games)} 款 Max Blade 游戏，按模型找游戏，查看操作方法、实机预览和原作试玩地址。")
        page = shell(
            title + " · AI Game Atlas", desc, _body(games, en, has_field),
            css_href="../../styles.css" if en else "../styles.css",
            home_href="../index.html", guides_href="../guides/index.html",
            collections_href="./index.html", about_href="../about.html",
            privacy_href="../privacy.html", disclaimer_href="../disclaimer.html",
            canonical_path=PATHS[int(en)], alt_zh_path=PATHS[0], alt_en_path=PATHS[1],
            switch_href="../../collections/max-blade.html" if en else "../en/collections/max-blade.html",
            lang="en" if en else "zh-CN", repo_url=repo_url,
        )
        (folder / "max-blade.html").write_text("\n".join(line.rstrip() for line in page.splitlines()) + "\n", encoding="utf8")


CSS = """
.mb{padding:24px 0 52px;overflow-wrap:anywhere}
.mb [hidden]{display:none!important}
.mb-head{display:grid;grid-template-columns:1.2fr 1fr;border:1px solid #355453;border-radius:18px;overflow:hidden;background:linear-gradient(120deg,#163737,#101b2b)}
.mb-head>div{padding:clamp(24px,4vw,50px);align-self:center}
.mb small{color:var(--mint);font-weight:650;letter-spacing:.05em}
.mb h1{font-size:clamp(28px,4vw,48px);line-height:1.12;margin:18px 0 10px;letter-spacing:-.035em}
.mb p{font-size:15px;line-height:1.65;color:#c2cfdb}
.mb-origin{display:flex;flex-wrap:wrap;gap:16px;margin-top:18px;font-size:14px}
.mb a{color:var(--mint);text-decoration:none}
.mb a:hover{text-decoration:underline}
.mb-feature{position:relative;display:block;min-height:200px}
.mb-feature img{width:100%;height:100%;position:absolute;inset:0;object-fit:cover}
.mb-feature strong,.mb-preview span{position:absolute;right:14px;bottom:14px;border-radius:20px;background:#08101eda;color:white;padding:7px 14px;font-size:14px}
.mb aside{margin:12px 0 24px;font-size:14px}
.mb aside a{color:#f6d19a}
.mb-filter,.mb-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.mb-filter{margin-bottom:18px}
.mb button,.mb input{font:inherit;cursor:pointer;color:inherit}
.mb-filter>*{background:#121e2e;border:1px solid #35455b;border-radius:20px;padding:9px 14px;font-size:14px!important}
.mb .mb-filter button[aria-pressed=true],.mb a.mb-play{background:var(--mint);color:#09201b;font-weight:700}
.mb-filter b{opacity:.8;margin-left:4px}
.mb input{cursor:text;max-width:100%;margin-left:auto;min-width:0}
.mb-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.mb-tile{display:flex;flex-direction:column;overflow:hidden;border-radius:15px;background:var(--surface);border:1px solid var(--border);scroll-margin:100px}
.mb-tile:target,.mb-tile:hover{border-color:var(--mint)}
.mb-preview{display:block;padding:0;position:relative;border:0;background:#070e16;aspect-ratio:16/9;width:100%}
.mb-preview img,.mb-preview video{display:block;width:100%;height:100%;object-fit:cover}
.mb-preview video{position:absolute;inset:0}
.mb-preview[aria-pressed=true] span{display:none}
.mb-preview:focus-visible{outline:3px solid var(--mint);outline-offset:-3px}
.mb-info{padding:18px;flex:1;display:flex;flex-direction:column}
.mb h2{font-size:21px;line-height:1.32;margin:8px 0}
.mb-info p{margin:0 0 18px;font-size:14px}
.mb-row{margin-top:auto;justify-content:space-between;font-size:14px}
.mb-play{padding:9px 16px;border-radius:9px}
@media(max-width:940px){.mb-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.mb input{margin-left:0}}
@media(max-width:650px){.mb-head,.mb-grid{grid-template-columns:minmax(0,1fr)}.mb input{width:100%}.mb-filter button{padding:8px 12px}.mb-feature{min-height:165px}}
"""

SCRIPT = """
(() => {
  const root = document.querySelector('.mb');
  const cards = [...root.querySelectorAll('.mb-tile')];
  const filters = [...root.querySelectorAll('[data-filter]')];
  const search = root.querySelector('input');
  let kind = 'all', active;
  function stop() {
    if (!active) return;
    active.setAttribute('aria-pressed', 'false');
    const v = active.querySelector('video');
    v.pause(); v.removeAttribute('src'); v.load(); v.remove(); active = null;
  }
  function update() {
    stop();
    const text = search.value.trim().toLowerCase();
    cards.forEach(c => c.hidden = (kind !== 'all' && c.dataset.kind !== kind) ||
      !c.textContent.toLowerCase().includes(text));
    filters.forEach(b => b.setAttribute('aria-pressed', b.dataset.filter === kind));
    root.querySelector('[role=status]').hidden = cards.some(c => !c.hidden);
  }
  root.querySelector('.mb-filter').hidden = false;
  search.addEventListener('input', update);
  filters.forEach(b => b.onclick = () => { kind = b.dataset.filter; update(); });
  root.querySelectorAll('a[href^="#"]').forEach(a => a.onclick = () => {
    kind = 'all'; search.value = ''; update();
  });
  root.querySelectorAll('.mb-preview').forEach(b => b.onclick = () => {
    const same = active === b;
    stop();
    if (same) return;
    const v = document.createElement('video');
    v.muted = true; v.loop = true; v.playsInline = true; v.src = b.dataset.src;
    b.appendChild(v); b.setAttribute('aria-pressed', 'true'); active = b;
    v.play().catch(() => { if (v.isConnected) stop(); });
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
})();
"""
