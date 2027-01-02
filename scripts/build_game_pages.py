"""Generate bilingual (zh-CN + en) standalone SEO detail pages and directory indexes for all active games."""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

from scripts.i18n_en import (
    derive_english_fields,
    has_cjk,
    translate_genre_en,
    translate_tag_en,
)

BASE_URL = "https://xiayxi.com"
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _safe_game_id(game: dict[str, Any]) -> str:
    raw = str(game.get("id") or "").strip()
    if raw and _SAFE_ID_RE.match(raw):
        return raw
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-")
    return cleaned or "game"


def _en_safe_text(text: str, fallback: str = "") -> str:
    s = str(text or "").strip()
    if not s or has_cjk(s):
        return fallback
    return s


def _en_models(models: list[str]) -> list[str]:
    out: list[str] = []
    for m in models:
        t = translate_tag_en(str(m))
        if t and not has_cjk(t):
            out.append(t)
    return out or ["AI Coding Model"]


def _en_tech(techs: list[str]) -> list[str]:
    out: list[str] = []
    for t in techs:
        tr = translate_tag_en(str(t))
        if tr and not has_cjk(tr):
            out.append(tr)
    return out or ["HTML5 / JS"]


def _pick_related(
    game: dict[str, Any],
    by_genre: dict[str, list[dict[str, Any]]],
    all_games: list[dict[str, Any]],
    limit: int = 6,
) -> list[dict[str, Any]]:
    gid = str(game.get("id") or "")
    genre = str(game.get("genre") or "")
    models = set(str(m) for m in (game.get("models") or []))
    picks: list[dict[str, Any]] = []
    seen = {gid}

    for cand in by_genre.get(genre, []):
        cid = str(cand.get("id") or "")
        if cid in seen:
            continue
        if models and models.intersection(str(m) for m in (cand.get("models") or [])):
            picks.append(cand)
            seen.add(cid)
            if len(picks) >= limit:
                return picks

    for cand in by_genre.get(genre, []):
        cid = str(cand.get("id") or "")
        if cid in seen:
            continue
        picks.append(cand)
        seen.add(cid)
        if len(picks) >= limit:
            return picks

    for cand in all_games:
        cid = str(cand.get("id") or "")
        if cid in seen:
            continue
        picks.append(cand)
        seen.add(cid)
        if len(picks) >= limit:
            return picks
    return picks


def _render_game_detail(
    game: dict[str, Any],
    related: list[dict[str, Any]],
    has_guide: bool,
    is_en: bool,
    page_shell: Callable[..., str],
    repo_url: str,
    css_ver: str,
) -> str:
    gid = _safe_game_id(game)
    raw_title = str(game.get("title") or gid).strip()
    title_zh = str(game.get("title_zh") or raw_title).strip()
    title_en = _en_safe_text(raw_title, gid)

    models_zh = [str(m) for m in (game.get("models") or []) if str(m).strip()] or ["AI 辅助编程"]
    tech_zh = [str(t) for t in (game.get("tech_stack") or []) if str(t).strip()] or ["HTML5 / JS"]
    models_en = _en_models(models_zh)
    tech_en = _en_tech(tech_zh)

    genre_zh = str(game.get("genre") or "其他")
    genre_en = translate_genre_en(genre_zh)

    summary_zh = str(game.get("summary_zh") or "可在浏览器直接打开体验的 AI 代码小游戏。").strip()
    how_zh = str(game.get("how_it_was_made") or "结合大语言模型与前端 Web 技术构建，支持浏览器即点即玩。").strip()
    summary_en = str(game.get("summary_en") or "").strip()
    how_en = str(game.get("how_it_was_made_en") or "").strip()
    if not summary_en or not how_en or has_cjk(summary_en) or has_cjk(how_en):
        summary_en, how_en = derive_english_fields(game)

    author_raw = str(game.get("author") or "").strip()
    author_display = _en_safe_text(author_raw, "Community Creator") if is_en else (author_raw or "社区开发者")
    author_url = str(game.get("author_url") or "").strip()
    play_url = str(game.get("play_url") or "").strip()
    game_repo_url = str(game.get("repo_url") or "").strip()
    post_url = str(game.get("post_url") or "").strip()
    added_at = str(game.get("added_at") or "").strip()
    posted_at = str(game.get("posted_at") or added_at).strip()
    is_demo = str(game.get("kind") or "game") == "demo"

    asset_prefix = "../../" if is_en else "../"
    preview_video = str(game.get("preview_video") or "").lstrip("./")
    preview_poster = str(game.get("preview_poster") or game.get("gif") or "").lstrip("./")
    og_image_url = f"{BASE_URL}/{preview_poster}" if preview_poster else ""

    if preview_video:
        poster_attr = f' poster="{html.escape(asset_prefix + preview_poster)}"' if preview_poster else ""
        media_html = (
            f'<div class="doc-media">'
            f'<video src="{html.escape(asset_prefix + preview_video)}"{poster_attr} controls muted loop playsinline preload="metadata"></video>'
            f'</div>'
        )
    elif preview_poster:
        media_html = (
            f'<div class="doc-media">'
            f'<img src="{html.escape(asset_prefix + preview_poster)}" alt="{html.escape(title_en if is_en else title_zh)}" loading="lazy">'
            f'</div>'
        )
    else:
        media_html = ""

    display_title = title_en if is_en else title_zh
    models_str = " / ".join(models_en if is_en else models_zh)
    tech_str = " · ".join(tech_en if is_en else tech_zh)
    genre_str = genre_en if is_en else genre_zh

    if is_en:
        page_title = f"{title_en} · Playable AI Browser Game ({models_en[0]}) - AI Game Atlas"
        page_desc = f"{summary_en[:155]} Built with {models_str} & {tech_str}. Play free in your browser."
        bread_html = '<a href="../index.html">Home</a> / <a href="./index.html">All Games</a> / ' + html.escape(title_en)
        lead_text = summary_en
        h_how = "How It Was Built & Practice Notes"
        how_text = how_en
        lbl_model, lbl_tech, lbl_genre, lbl_author, lbl_date = "AI Model", "Tech Stack", "Genre", "Creator", "Indexed"
        btn_play = "Watch Demo ↗" if is_demo else "Play Now in Browser ↗"
        btn_repo = "GitHub Source ↗"
        btn_post = "Original Post ↗"
        btn_guide = "Read Full Source Breakdown →"
        h_prompt = "Original Creator Prompt"
        h_related = "More Similar AI-Coded Games"
        prompt_text = _en_safe_text(str(game.get("prompt_excerpt") or ""))
    else:
        page_title = f"{title_zh} · 在线试玩与 AI 制作拆解 - AI Game Atlas"
        page_desc = f"{summary_zh[:135]}（模型：{models_str}，技术栈：{tech_str}）浏览器免下载直接试玩。"
        bread_html = '<a href="../index.html">首页</a> / <a href="./index.html">全部游戏</a> / ' + html.escape(title_zh)
        lead_text = summary_zh
        h_how = "AI 制作方法与练习拆解"
        how_text = how_zh
        lbl_model, lbl_tech, lbl_genre, lbl_author, lbl_date = "使用模型", "技术栈", "玩法分类", "作者", "收录日期"
        btn_play = "打开演示页面 ↗" if is_demo else "立即在线试玩 ↗"
        btn_repo = "查看 GitHub 源码 ↗"
        btn_post = "查看原作者发布帖 ↗"
        btn_guide = "查看完整源码深度拆解 →"
        h_prompt = "原作者提示词摘录"
        h_related = "同类 AI 代码游戏推荐"
        prompt_text = str(game.get("prompt_excerpt") or "").strip()

    action_btns: list[str] = []
    if play_url:
        action_btns.append(f'<a class="btn btn-primary" href="{html.escape(play_url)}" target="_blank" rel="noopener noreferrer">{btn_play}</a>')
    if has_guide:
        action_btns.append(f'<a class="btn btn-os" href="../guides/{html.escape(gid)}.html">{btn_guide}</a>')
    if game_repo_url:
        action_btns.append(f'<a class="btn btn-os" href="{html.escape(game_repo_url)}" target="_blank" rel="noopener noreferrer">{btn_repo}</a>')
    if post_url and post_url != play_url:
        action_btns.append(f'<a class="btn" href="{html.escape(post_url)}" target="_blank" rel="noopener noreferrer">{btn_post}</a>')

    author_cell = (
        f'<a href="{html.escape(author_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">{html.escape(author_display)}</a>'
        if author_url
        else html.escape(author_display)
    )

    prompt_html = ""
    if prompt_text:
        prompt_html = (
            f'<h2>{h_prompt}</h2>'
            f'<pre style="white-space:pre-wrap;background:#0a0e16;border:1px solid var(--border);border-radius:10px;padding:14px 16px;color:#dbe7ff;font-size:13.5px;line-height:1.65;">'
            f'{html.escape(prompt_text)}</pre>'
        )

    related_cards: list[str] = []
    for r in related:
        rid = _safe_game_id(r)
        rt = _en_safe_text(str(r.get("title") or rid), rid) if is_en else str(r.get("title_zh") or r.get("title") or rid)
        rsum = str(r.get("summary_en") or "").strip() if is_en else str(r.get("summary_zh") or "").strip()
        if is_en and (not rsum or has_cjk(rsum)):
            rsum, _ = derive_english_fields(r)
        rposter = str(r.get("preview_poster") or r.get("gif") or "").lstrip("./")
        rimg = (
            f'<div class="guide-thumb"><img src="{html.escape(asset_prefix + rposter)}" alt="{html.escape(rt)}" loading="lazy"></div>'
            if rposter
            else ""
        )
        related_cards.append(
            f'<a class="guide-card" href="./{html.escape(rid)}.html" style="text-decoration:none;">'
            f'{rimg}'
            f'<div class="guide-card-body"><h3>{html.escape(rt)}</h3><p>{html.escape(rsum[:120])}</p></div>'
            f'</a>'
        )

    related_html = (
        f'<h2>{h_related}</h2><div class="guide-grid">{"".join(related_cards)}</div>'
        if related_cards
        else ""
    )

    zh_path = f"/games/{gid}.html"
    en_path = f"/en/games/{gid}.html"
    canonical_url = f"{BASE_URL}{en_path if is_en else zh_path}"

    ld_data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "VideoGame",
        "name": display_title,
        "description": lead_text,
        "genre": genre_str,
        "gamePlatform": "Web Browser",
        "applicationCategory": "Game",
        "url": canonical_url,
        "inLanguage": "en" if is_en else "zh-CN",
    }
    if og_image_url:
        ld_data["image"] = og_image_url
    if posted_at:
        ld_data["datePublished"] = posted_at
    if author_display:
        ld_data["author"] = {"@type": "Person", "name": author_display}
    json_ld = json.dumps(ld_data, ensure_ascii=False).replace("</", "<\\/")
    extra_head = f'  <script type="application/ld+json">{json_ld}</script>\n'

    body_html = f"""
    <article class="doc-article">
      <div class="bread">{bread_html}</div>
      <h1>{html.escape(display_title)}</h1>
      <div class="doc-lead">{html.escape(lead_text)}</div>
      <div class="doc-actions">{"".join(action_btns)}</div>
      {media_html}
      <div class="guide-quickstart">
        <div class="qs-grid">
          <div class="qs-item"><div class="qs-label">{lbl_model}</div><div class="qs-val">{html.escape(models_str)}</div></div>
          <div class="qs-item"><div class="qs-label">{lbl_tech}</div><div class="qs-val">{html.escape(tech_str)}</div></div>
          <div class="qs-item"><div class="qs-label">{lbl_genre}</div><div class="qs-val">{html.escape(genre_str)}</div></div>
          <div class="qs-item"><div class="qs-label">{lbl_author}</div><div class="qs-val">{author_cell}</div></div>
          <div class="qs-item"><div class="qs-label">{lbl_date}</div><div class="qs-val">{html.escape(added_at or "-")}</div></div>
        </div>
      </div>
      <h2>{h_how}</h2>
      <p>{html.escape(how_text)}</p>
      {prompt_html}
      {related_html}
    </article>"""

    return page_shell(
        page_title,
        page_desc,
        body_html,
        css_href="../../styles.css" if is_en else "../styles.css",
        home_href="../index.html",
        guides_href="../guides/index.html",
        collections_href="../collections/index.html",
        about_href="../about.html",
        privacy_href="../privacy.html",
        disclaimer_href="../disclaimer.html",
        canonical_path=en_path if is_en else zh_path,
        alt_zh_path=zh_path,
        alt_en_path=en_path,
        switch_href=f"../../games/{gid}.html" if is_en else f"../en/games/{gid}.html",
        lang="en" if is_en else "zh-CN",
        repo_url=repo_url,
        css_ver=css_ver,
        og_image=og_image_url,
        extra_head=extra_head,
    )


def _render_games_directory(
    active_games: list[dict[str, Any]],
    is_en: bool,
    page_shell: Callable[..., str],
    repo_url: str,
    css_ver: str,
    updated_date: str,
) -> str:
    by_genre: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for g in active_games:
        gkey = translate_genre_en(str(g.get("genre") or "其他")) if is_en else str(g.get("genre") or "其他")
        by_genre[gkey].append(g)

    sections: list[str] = []
    for genre_label, items in sorted(by_genre.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lis: list[str] = []
        for g in items:
            gid = _safe_game_id(g)
            gt = _en_safe_text(str(g.get("title") or gid), gid) if is_en else str(g.get("title_zh") or g.get("title") or gid)
            models = _en_models([str(m) for m in (g.get("models") or [])]) if is_en else [str(m) for m in (g.get("models") or [])]
            m_badge = f' <span style="color:var(--muted);font-size:12.5px;">({html.escape(models[0])})</span>' if models else ""
            lis.append(f'<li><a href="./{html.escape(gid)}.html" style="color:#eef3fb;">{html.escape(gt)}</a>{m_badge}</li>')
        sections.append(
            f'<h2>{html.escape(genre_label)} ({len(items)})</h2>'
            f'<ul style="columns:2;column-gap:28px;padding-left:18px;">{"".join(lis)}</ul>'
        )

    if is_en:
        title = f"All {len(active_games)} Playable AI-Coded Games Directory - AI Game Atlas"
        desc = f"Browse all {len(active_games)} curated playable AI-coded browser games by genre with build notes and play links. Updated {updated_date}."
        bread = '<a href="../index.html">Home</a> / All Games Directory'
        h1 = f"All Playable AI-Coded Games ({len(active_games)})"
        lead = f"Complete genre index of all {len(active_games)} browser-playable AI games on AI Game Atlas. Click any title for preview media, tech stack, and build notes."
    else:
        title = f"全部 {len(active_games)} 款 AI 代码游戏完整索引目录 - AI Game Atlas"
        desc = f"按玩法分类浏览全部 {len(active_games)} 款浏览器可直接试玩的 AI 代码游戏详情页与制作拆解。最近更新 {updated_date}。"
        bread = '<a href="../index.html">首页</a> / 全部游戏目录'
        h1 = f"全部可玩 AI 代码游戏目录（{len(active_games)} 款）"
        lead = f"按玩法分类完整收录本站全部 {len(active_games)} 款可玩 AI 代码游戏。点击任意作品进入独立详情页查看实机预览、使用模型与制作方法拆解。"

    body_html = f"""
    <article class="doc-article" style="max-width:1040px;">
      <div class="bread">{bread}</div>
      <h1>{html.escape(h1)}</h1>
      <div class="doc-lead">{html.escape(lead)}</div>
      {"".join(sections)}
    </article>"""

    return page_shell(
        title,
        desc,
        body_html,
        css_href="../../styles.css" if is_en else "../styles.css",
        home_href="../index.html",
        guides_href="../guides/index.html",
        collections_href="../collections/index.html",
        about_href="../about.html",
        privacy_href="../privacy.html",
        disclaimer_href="../disclaimer.html",
        canonical_path="/en/games/index.html" if is_en else "/games/index.html",
        alt_zh_path="/games/index.html",
        alt_en_path="/en/games/index.html",
        switch_href="../../games/index.html" if is_en else "../en/games/index.html",
        lang="en" if is_en else "zh-CN",
        repo_url=repo_url,
        css_ver=css_ver,
    )


def build_game_detail_pages(
    active_games: list[dict[str, Any]],
    docs_dir: Path,
    guide_ids: set[str],
    page_shell: Callable[..., str],
    updated_date: str,
    repo_url: str,
    css_ver: str = "",
) -> list[tuple[str, str]]:
    """Build /games/<id>.html, /en/games/<id>.html and directory pages; return sitemap (zh, en) pairs."""
    zh_dir = docs_dir / "games"
    en_dir = docs_dir / "en" / "games"
    zh_dir.mkdir(parents=True, exist_ok=True)
    en_dir.mkdir(parents=True, exist_ok=True)

    by_genre: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for g in active_games:
        by_genre[str(g.get("genre") or "")].append(g)

    expected_files: set[str] = {"index.html"}
    pairs: list[tuple[str, str]] = [("/games/index.html", "/en/games/index.html")]

    (zh_dir / "index.html").write_text(
        _render_games_directory(active_games, False, page_shell, repo_url, css_ver, updated_date),
        encoding="utf-8",
    )
    (en_dir / "index.html").write_text(
        _render_games_directory(active_games, True, page_shell, repo_url, css_ver, updated_date),
        encoding="utf-8",
    )

    seen_ids: set[str] = set()
    for g in active_games:
        gid = _safe_game_id(g)
        if gid in seen_ids:
            continue
        seen_ids.add(gid)
        fname = f"{gid}.html"
        expected_files.add(fname)
        related = _pick_related(g, by_genre, active_games, limit=6)
        has_guide = gid in guide_ids

        (zh_dir / fname).write_text(
            _render_game_detail(g, related, has_guide, False, page_shell, repo_url, css_ver),
            encoding="utf-8",
        )
        (en_dir / fname).write_text(
            _render_game_detail(g, related, has_guide, True, page_shell, repo_url, css_ver),
            encoding="utf-8",
        )
        pairs.append((f"/games/{gid}.html", f"/en/games/{gid}.html"))

    # Remove stale game detail pages no longer active
    for folder in (zh_dir, en_dir):
        for old in folder.glob("*.html"):
            if old.name not in expected_files:
                old.unlink()

    return pairs
