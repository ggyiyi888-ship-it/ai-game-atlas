"""Playwright-based transparent HUD overlay & 16:9 thumbnail renderer for YouTube showcases and 9:16 TikTok shorts."""
from __future__ import annotations

import base64
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

STUDIO_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = STUDIO_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from video_studio.showcase_core import should_show_cta


def _img_to_data_uri(path: Path) -> str:
    if not path or not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/webp" if ext == "webp" else ("image/png" if ext == "png" else "image/jpeg")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_hud_html(
    num: int,
    total: int,
    title: str,
    model_badge: str,
    is_open_source: bool,
    author: str,
    cta_text: str,
) -> str:
    pct = max(2.0, min(100.0, (num / max(1, total)) * 100.0))
    os_pill = '<span class="pill oss">OPEN SOURCE</span>' if is_open_source else ""
    model_pill = f'<span class="pill model">{html.escape(model_badge)}</span>' if model_badge else ""
    author_pill = f'<div class="credit">Creator: {html.escape(author)}</div>' if author else ""
    cta_pill = f'<div class="cta">{html.escape(cta_text)}</div>' if cta_text else ""

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px; height: 1080px; overflow: hidden; background: transparent;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
  }}
  .top-card {{
    position: absolute; top: 34px; left: 38px;
    display: flex; align-items: center; gap: 16px;
    background: rgba(10, 14, 24, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 16px; padding: 12px 22px 12px 14px;
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.48);
  }}
  .num-box {{
    background: linear-gradient(135deg, #38bdf8, #2ee6a6);
    color: #06131c; font-weight: 900; font-size: 26px;
    padding: 8px 15px; border-radius: 11px; letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }}
  .meta {{ display: flex; flex-direction: column; gap: 6px; }}
  .title {{
    color: #f8fbff; font-size: 29px; font-weight: 800; letter-spacing: -0.02em;
    max-width: 760px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .pills {{ display: flex; gap: 8px; align-items: center; }}
  .pill {{
    font-size: 14px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
    letter-spacing: 0.03em; text-transform: uppercase;
  }}
  .pill.model {{ background: rgba(56, 189, 248, 0.2); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.45); }}
  .pill.oss {{ background: rgba(46, 230, 166, 0.2); color: #5ef2be; border: 1px solid rgba(46, 230, 166, 0.5); }}
  .credit {{
    position: absolute; bottom: 26px; right: 34px;
    background: rgba(10, 14, 24, 0.72); border: 1px solid rgba(255, 255, 255, 0.14);
    color: #cbd5e1; font-size: 18px; font-weight: 600;
    padding: 7px 14px; border-radius: 10px;
  }}
  .cta {{
    position: absolute; bottom: 26px; left: 38px;
    background: rgba(10, 14, 24, 0.86); border: 1px solid rgba(46, 230, 166, 0.65);
    color: #f8fbff; font-size: 21px; font-weight: 700;
    padding: 10px 20px; border-radius: 12px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
  }}
  .progress-bg {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 6px;
    background: rgba(255, 255, 255, 0.14);
  }}
  .progress-fill {{
    height: 100%; width: {pct:.2f}%;
    background: linear-gradient(90deg, #38bdf8, #2ee6a6);
  }}
</style>
</head>
<body>
  <div class="top-card">
    <div class="num-box">#{num:02d} / {total:02d}</div>
    <div class="meta">
      <div class="title">{html.escape(title)}</div>
      <div class="pills">{model_pill}{os_pill}</div>
    </div>
  </div>
  {cta_pill}
  {author_pill}
  <div class="progress-bg"><div class="progress-fill"></div></div>
</body>
</html>"""


def _build_vertical_overlay_html(
    num: int,
    title: str,
    hook_short: str,
    model_badge: str,
    author: str,
    short_cta: str,
) -> str:
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1920px; overflow: hidden; background: transparent;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
  }}
  .top-wrap {{
    position: absolute; top: 155px; left: 56px; right: 56px;
    display: flex; flex-direction: column; align-items: center; gap: 14px; text-align: center;
  }}
  .tag-row {{ display: flex; gap: 12px; align-items: center; }}
  .badge {{
    background: linear-gradient(135deg, #38bdf8, #2ee6a6); color: #06131c;
    font-weight: 900; font-size: 28px; padding: 6px 18px; border-radius: 999px;
  }}
  .model {{
    background: rgba(10, 14, 24, 0.85); color: #7dd3fc;
    border: 2px solid rgba(56, 189, 248, 0.55);
    font-weight: 800; font-size: 26px; padding: 6px 18px; border-radius: 999px;
  }}
  .hook {{
    color: #ffffff; font-size: 54px; font-weight: 900; line-height: 1.15;
    text-shadow: 0 6px 24px rgba(0, 0, 0, 0.85);
    background: rgba(10, 14, 24, 0.72); border: 1px solid rgba(255, 255, 255, 0.16);
    padding: 16px 26px; border-radius: 22px;
  }}
  .sub {{
    color: #cbd5e1; font-size: 26px; font-weight: 700;
    text-shadow: 0 3px 12px rgba(0, 0, 0, 0.9);
  }}
  .bottom-cta {{
    position: absolute; bottom: 250px; left: 72px; right: 140px;
    background: rgba(10, 14, 24, 0.86); border: 2px solid #2ee6a6;
    border-radius: 20px; padding: 18px 24px; text-align: center;
    color: #ffffff; font-size: 30px; font-weight: 800;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
  }}
</style>
</head>
<body>
  <div class="top-wrap">
    <div class="tag-row">
      <span class="badge">#{num:02d} AI GAME</span>
      <span class="model">{html.escape(model_badge)}</span>
    </div>
    <div class="hook">{html.escape(hook_short or title)}</div>
    <div class="sub">{html.escape(title)} · Creator: {html.escape(author or 'Indie Dev')}</div>
  </div>
  <div class="bottom-cta">{html.escape(short_cta)}</div>
</body>
</html>"""


def _build_cover_html(headline: str, sub_badge: str, poster_uris: list[str]) -> str:
    """High-CTR bright diagonal split-screen thumbnail with zero promotional URL clutter."""
    left_uri = poster_uris[0] if len(poster_uris) > 0 else ""
    right_uri = poster_uris[1] if len(poster_uris) > 1 else left_uri
    left_bg = f"background:url('{left_uri}') center/cover no-repeat;" if left_uri else "background:#0e2a47;"
    right_bg = f"background:url('{right_uri}') center/cover no-repeat;" if right_uri else "background:#3b1408;"

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px; height: 1080px; overflow: hidden; background: #000; position: relative;
    font-family: "Arial Black", "Impact", "Segoe UI", sans-serif;
  }}
  .left {{
    position: absolute; inset: 0; {left_bg}
    clip-path: polygon(0 0, 55% 0, 45% 100%, 0 100%);
    filter: contrast(1.12) saturate(1.26) brightness(1.05);
  }}
  .right {{
    position: absolute; inset: 0; {right_bg}
    clip-path: polygon(55% 0, 100% 0, 100% 100%, 45% 100%);
    filter: contrast(1.14) saturate(1.26) brightness(1.06);
  }}
  .slash {{ position: absolute; inset: 0; pointer-events: none; }}
  .grad-top {{
    position: absolute; left: 0; right: 0; top: 0; height: 340px;
    background: linear-gradient(180deg, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0) 100%);
  }}
  .grad-bot {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 250px;
    background: linear-gradient(0deg, rgba(0,0,0,0.74) 0%, rgba(0,0,0,0) 100%);
  }}
  .title {{
    position: absolute; top: 44px; left: 40px; right: 40px; text-align: center;
    color: #ffffff; font-size: 164px; font-weight: 900; line-height: 0.96; letter-spacing: -0.02em;
    -webkit-text-stroke: 9px #000000; paint-order: stroke fill;
    text-shadow: 0 16px 36px rgba(0, 0, 0, 0.95); text-transform: uppercase;
  }}
  .sub {{
    position: absolute; bottom: 42px; left: 40px; right: 40px; text-align: center;
    color: #ffe600; font-size: 76px; font-weight: 900; letter-spacing: 0.03em;
    -webkit-text-stroke: 6px #000000; paint-order: stroke fill;
    text-shadow: 0 10px 24px rgba(0, 0, 0, 0.95); text-transform: uppercase;
  }}
</style>
</head>
<body>
  <div class="left"></div>
  <div class="right"></div>
  <svg class="slash" viewBox="0 0 1920 1080" width="1920" height="1080">
    <line x1="1056" y1="-20" x2="864" y2="1100" stroke="#000000" stroke-width="26"/>
    <line x1="1056" y1="-20" x2="864" y2="1100" stroke="#ffffff" stroke-width="12"/>
  </svg>
  <div class="grad-top"></div>
  <div class="grad-bot"></div>
  <div class="title">{html.escape(headline)}</div>
  <div class="sub">{html.escape(sub_badge)}</div>
</body>
</html>"""


def render_all_overlays(
    ep: dict[str, Any],
    games_by_id: dict[str, dict[str, Any]],
    docs_dir: Path,
    out_dir: Path,
    cover_path: Path,
    export_shorts_count: int = 0,
) -> dict[str, Any]:
    """Render 1920x1080 transparent HUD overlays, 16:9 YouTube cover, and optional 9:16 TikTok overlays."""
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError:
        # Delegate to system Python (where Playwright + Chromium are installed) when running inside TTS .venv
        sys_py = shutil.which("python") or shutil.which("python3")
        if not sys_py or Path(sys_py).resolve() == Path(sys.executable).resolve():
            raise
        out_dir.mkdir(parents=True, exist_ok=True)
        req_file = out_dir / "_render_req.json"
        req_file.write_text(
            json.dumps(
                {
                    "ep": ep,
                    "games_by_id": games_by_id,
                    "docs_dir": str(docs_dir),
                    "out_dir": str(out_dir),
                    "cover_path": str(cover_path),
                    "export_shorts_count": export_shorts_count,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        subprocess.run([sys_py, str(Path(__file__).resolve()), str(req_file)], check=True)
        items_len = len(ep.get("items") or [])
        return {
            "hud_paths": {i: out_dir / f"hud_{i + 1:02d}.png" for i in range(items_len)},
            "short_paths": {i: out_dir / f"short_hud_{i + 1:02d}.png" for i in range(min(export_shorts_count, items_len))},
            "cover_path": cover_path,
        }

    out_dir.mkdir(parents=True, exist_ok=True)
    items = list(ep.get("items") or [])
    total = len(items)
    cta_short = str(ep.get("outro_cta_text") or "")
    allow_cta = bool(ep.get("show_video_cta", False)) and bool(cta_short)

    hud_paths: dict[int, Path] = {}
    short_paths: dict[int, Path] = {}
    poster_uris: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)

        for idx, it in enumerate(items):
            gid = str(it.get("game_id") or "")
            g = games_by_id.get(gid, {}) if gid else {}
            title = str(it.get("title") or g.get("title") or gid or f"Pick #{idx + 1}")
            models = list(it.get("models") or g.get("models") or ["AI Coded"])
            model_badge = str(models[0]) if models else "AI Coded"
            is_oss = bool(it.get("is_open_source") if it.get("is_open_source") is not None else g.get("is_open_source"))
            author = str(it.get("author") or g.get("author") or "Indie Creator")

            cta_txt = cta_short if should_show_cta(idx, total, allow_cta=allow_cta) else ""
            html_str = _build_hud_html(idx + 1, total, title, model_badge, is_oss, author, cta_txt)
            page.set_content(html_str, wait_until="load")
            png_path = out_dir / f"hud_{idx + 1:02d}.png"
            page.screenshot(path=str(png_path), omit_background=True)
            hud_paths[idx] = png_path

            if len(poster_uris) < 4:
                rel_pos = str(g.get("preview_poster") or "").lstrip("/")
                if rel_pos and (docs_dir / rel_pos).exists():
                    poster_uris.append(_img_to_data_uri(docs_dir / rel_pos))

        # Cover 16:9
        cover_headline = str(ep.get("cover_headline") or f"{total} CRAZY AI BROWSER GAMES")
        cover_badge = str(ep.get("cover_badge") or "PLAYABLE IN BROWSER · 2026")
        page.set_content(_build_cover_html(cover_headline, cover_badge, poster_uris), wait_until="load")
        cover_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(cover_path))
        page.close()

        # Optional 9:16 TikTok / Shorts overlays
        if export_shorts_count > 0:
            vpage = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for idx, it in enumerate(items[:export_shorts_count]):
                gid = str(it.get("game_id") or "")
                g = games_by_id.get(gid, {}) if gid else {}
                title = str(it.get("title") or g.get("title") or gid)
                models = list(it.get("models") or g.get("models") or ["AI Coded"])
                model_badge = str(models[0]) if models else "AI Coded"
                author = str(it.get("author") or g.get("author") or "Indie Creator")
                hook_short = str(it.get("short_hook") or it.get("chapter_title") or title)
                short_cta = str(ep.get("short_cta_text") or "Playable demo & repo · link in bio")
                vhtml = _build_vertical_overlay_html(
                    idx + 1,
                    title,
                    hook_short,
                    model_badge,
                    author,
                    short_cta,
                )
                vpage.set_content(vhtml, wait_until="load")
                vpng = out_dir / f"short_hud_{idx + 1:02d}.png"
                vpage.screenshot(path=str(vpng), omit_background=True)
                short_paths[idx] = vpng
            vpage.close()

        browser.close()

    return {"hud_paths": hud_paths, "short_paths": short_paths, "cover_path": cover_path}


if __name__ == "__main__":
    req = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    render_all_overlays(
        req["ep"],
        games_by_id=req["games_by_id"],
        docs_dir=Path(req["docs_dir"]),
        out_dir=Path(req["out_dir"]),
        cover_path=Path(req["cover_path"]),
        export_shorts_count=int(req.get("export_shorts_count", 0)),
    )
