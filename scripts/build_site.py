from __future__ import annotations

import hashlib
import html
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts import build_grok5_field, build_maxblade
from scripts.build_seo_pages import (
    ADSENSE_CLIENT,
    CUSTOM_DOMAIN,
    GA4_MEASUREMENT_ID,
    GSC_META_CONTENT,
    build_seo_and_compliance_pages,
    load_collections,
    render_ga4_head_snippet,
)
from scripts.common import PROJECT_ROOT, save_json
from scripts.i18n_en import derive_english_fields

STYLES_CSS = r""":root {
  --bg: #0a0d14;
  --surface: #121722;
  --surface-2: #182030;
  --border: #242e42;
  --border-hi: #364766;
  --text: #eef3fb;
  --muted: #93a2bd;
  --accent: #4cc2ff;
  --accent-soft: rgba(76, 194, 255, 0.14);
  --mint: #2ee6a6;
  --mint-soft: rgba(46, 230, 166, 0.14);
  --amber: #ffb84d;
  --amber-soft: rgba(255, 184, 77, 0.15);
  --radius: 14px;
  --shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: radial-gradient(circle at 18% -10%, rgba(76, 194, 255, 0.12), transparent 42%),
              radial-gradient(circle at 86% 0%, rgba(46, 230, 166, 0.09), transparent 38%),
              var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  line-height: 1.55;
  min-height: 100vh;
}
a { color: inherit; text-decoration: none; }
button, input, select { font: inherit; color: inherit; }

.wrap { max-width: 1240px; margin: 0 auto; padding: 0 20px; }

.topbar {
  border-bottom: 1px solid var(--border);
  background: rgba(10, 13, 20, 0.82);
  backdrop-filter: blur(12px);
  position: sticky;
  top: 0;
  z-index: 30;
}
.topbar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 0;
}
.brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 18px; letter-spacing: -0.02em; }
.brand-dot {
  width: 12px; height: 12px; border-radius: 4px;
  background: linear-gradient(135deg, var(--mint), var(--accent));
  box-shadow: 0 0 14px rgba(46, 230, 166, 0.6);
}
.brand-sub { color: var(--muted); font-weight: 500; font-size: 13px; margin-left: 4px; }
.nav-links { display: flex; gap: 10px; align-items: center; }
.nav-btn {
  padding: 7px 12px; border-radius: 9px; border: 1px solid var(--border);
  background: var(--surface); font-size: 13px; color: var(--muted); transition: 0.15s;
}
.nav-btn:hover { color: var(--text); border-color: var(--border-hi); background: var(--surface-2); }
.lang-group { display: inline-flex; align-items: center; background: var(--surface); border: 1px solid var(--border); border-radius: 9px; padding: 3px; gap: 3px; }
.lang-opt { padding: 4px 10px; border-radius: 6px; font-size: 12.5px; color: var(--muted); font-weight: 600; transition: 0.15s; line-height: 1.3; text-decoration: none; }
.lang-opt:hover { color: var(--text); background: var(--surface-2); }
.lang-opt.active { background: var(--accent); color: #06131c; font-weight: 800; cursor: default; }

.hero { padding: 34px 0 22px; }
.hero h1 { margin: 0 0 8px; font-size: clamp(24px, 3.6vw, 36px); letter-spacing: -0.03em; }
.hero p { margin: 0 0 20px; color: var(--muted); max-width: 720px; font-size: 15px; }
.stats-grid { display: flex; flex-wrap: wrap; gap: 12px; }
.stat-pill {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 10px 16px; display: flex; align-items: baseline; gap: 8px;
}
.stat-val { font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; }
.stat-val.mint { color: var(--mint); }
.stat-val.amber { color: var(--amber); }
.stat-val.accent { color: var(--accent); }
.stat-lbl { font-size: 12px; color: var(--muted); }

.cat-tabs {
  display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 14px;
}
.cat-tab {
  display: inline-flex; align-items: center; gap: 7px; padding: 9px 14px;
  border-radius: 11px; border: 1px solid var(--border); background: var(--surface);
  color: var(--muted); font-size: 13.5px; font-weight: 600; cursor: pointer; transition: 0.15s;
}
.cat-tab:hover { color: var(--text); border-color: var(--border-hi); background: var(--surface-2); }
.cat-tab.active {
  background: linear-gradient(135deg, rgba(76, 194, 255, 0.18), rgba(46, 230, 166, 0.12));
  border-color: var(--accent); color: var(--text);
}
.cat-tab-cnt {
  font-size: 11.5px; padding: 1px 7px; border-radius: 999px;
  background: rgba(255,255,255,0.06); color: var(--muted); font-variant-numeric: tabular-nums;
}
.cat-tab.active .cat-tab-cnt { background: rgba(76, 194, 255, 0.25); color: var(--text); }

.controls {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 16px; margin: 10px 0 24px; display: flex; flex-direction: column; gap: 12px;
}
.controls-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.search-input {
  flex: 1 1 280px; background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
  padding: 10px 14px; font-size: 14px; outline: none; transition: 0.15s;
}
.search-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.sort-select {
  background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
  padding: 10px 12px; font-size: 13px; cursor: pointer;
}
.pill-group { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
.pill-label { font-size: 12px; color: var(--muted); margin-right: 4px; min-width: 44px; }
.pill {
  padding: 5px 11px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--bg); color: var(--muted); font-size: 12.5px; cursor: pointer; transition: 0.15s;
}
.pill:hover { border-color: var(--border-hi); color: var(--text); }
.pill.active { background: var(--accent-soft); border-color: var(--accent); color: var(--text); font-weight: 600; }
.pill.active.mint { background: var(--mint-soft); border-color: var(--mint); color: var(--mint); }
.pill.active.amber { background: var(--amber-soft); border-color: var(--amber); color: var(--amber); }
.pill.active.violet { background: rgba(168, 127, 255, 0.16); border-color: #a87fff; color: #c7abff; }

.result-meta { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 16px; font-size: 13px; color: var(--muted); }
.result-right { display: flex; align-items: center; gap: 10px; }
.view-toggle {
  display: inline-flex; background: var(--surface); border: 1px solid var(--border); border-radius: 9px; padding: 2px;
}
.view-btn {
  padding: 5px 10px; border-radius: 7px; border: none; background: transparent;
  color: var(--muted); font-size: 12.5px; cursor: pointer; transition: 0.15s;
}
.view-btn.active { background: var(--surface-2); color: var(--text); font-weight: 600; }
.clear-btn { background: none; border: none; color: var(--accent); cursor: pointer; padding: 0; font-size: 13px; }
.clear-btn:hover { text-decoration: underline; }

.grouped-wrap { display: flex; flex-direction: column; gap: 34px; padding-bottom: 48px; }
.cat-section-head {
  display: flex; justify-content: space-between; align-items: center; gap: 12px;
  margin-bottom: 14px; padding-bottom: 10px; border-bottom: 1px solid var(--border);
}
.cat-section-title { display: flex; align-items: center; gap: 9px; margin: 0; font-size: 19px; font-weight: 800; }
.cat-section-cnt { font-size: 12.5px; color: var(--muted); font-weight: 500; }
.cat-more-btn {
  padding: 6px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface);
  color: var(--accent); font-size: 12.5px; font-weight: 600; cursor: pointer; transition: 0.15s;
}
.cat-more-btn:hover { border-color: var(--accent); background: var(--accent-soft); }

.load-more-wrap { text-align: center; padding: 12px 0 44px; }
.load-more-btn {
  padding: 10px 24px; border-radius: 10px; border: 1px solid var(--border-hi);
  background: var(--surface-2); color: var(--text); font-size: 14px; font-weight: 600; cursor: pointer;
}
.load-more-btn:hover { border-color: var(--accent); background: var(--accent-soft); }

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 18px;
}
.grid.flat { padding-bottom: 24px; }
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  overflow: hidden; display: flex; flex-direction: column; transition: transform 0.16s, border-color 0.16s, box-shadow 0.16s;
}
.card:hover { transform: translateY(-3px); border-color: var(--border-hi); box-shadow: var(--shadow); }
.thumb-wrap {
  position: relative; aspect-ratio: 16 / 9; background: #0d111a; overflow: hidden; cursor: pointer;
}
.thumb-wrap img,
.thumb-wrap video { width: 100%; height: 100%; object-fit: cover; display: block; background: #0d111a; }
.badges-overlay {
  position: absolute; top: 10px; left: 10px; display: flex; gap: 6px; flex-wrap: wrap;
}
.badge {
  font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px;
  backdrop-filter: blur(8px); letter-spacing: 0.01em;
}
.badge-os { background: rgba(12, 34, 28, 0.86); color: var(--mint); border: 1px solid rgba(46, 230, 166, 0.45); }
.badge-prompt { background: rgba(34, 20, 56, 0.88); color: #d3b8ff; border: 1px solid rgba(168, 127, 255, 0.55); }
.badge-method { background: rgba(38, 28, 12, 0.86); color: var(--amber); border: 1px solid rgba(255, 184, 77, 0.45); }
.badge-genre { position: absolute; bottom: 10px; right: 10px; background: rgba(10, 13, 20, 0.82); color: var(--text); border: 1px solid var(--border); }

.card-body { padding: 14px 16px 16px; display: flex; flex-direction: column; gap: 9px; flex: 1; }
.card-title-row { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.card-title { margin: 0; font-size: 16px; font-weight: 700; line-height: 1.3; cursor: pointer; }
.card-title:hover { color: var(--accent); }
.card-subtitle { font-size: 12px; color: var(--muted); margin-top: 2px; }
.tags { display: flex; flex-wrap: wrap; gap: 5px; }
.tag {
  font-size: 11.5px; padding: 2px 7px; border-radius: 6px;
  background: var(--surface-2); border: 1px solid var(--border); color: #c7d4eb;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.tag.model { color: var(--accent); border-color: rgba(76, 194, 255, 0.28); }
.summary {
  margin: 0; font-size: 13.5px; color: #cfd9ea;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.method-box {
  background: rgba(255, 184, 77, 0.06); border-left: 2px solid var(--amber);
  padding: 6px 9px; border-radius: 0 7px 7px 0; font-size: 12.5px; color: #e9d7b8;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.prompt-box {
  background: rgba(168, 127, 255, 0.09); border-left: 2px solid #a87fff;
  padding: 6px 9px; border-radius: 0 7px 7px 0; font-size: 12.5px; color: #e4d4ff;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; cursor: pointer;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  transition: background 0.14s;
}
.prompt-box:hover { background: rgba(168, 127, 255, 0.17); }
.nav-btn.nav-prompt {
  border-color: rgba(168, 127, 255, 0.48); color: #d7c0ff; background: rgba(168, 127, 255, 0.11);
}
.nav-btn.nav-prompt:hover, .nav-btn.nav-prompt.active {
  border-color: #b794ff; background: rgba(168, 127, 255, 0.24); color: #fff;
}
.card-meta {
  margin-top: auto; padding-top: 6px; display: flex; justify-content: space-between;
  align-items: center; font-size: 12px; color: var(--muted);
}
.card-actions { display: flex; flex-wrap: wrap; gap: 7px; padding-top: 4px; }
.btn {
  display: inline-flex; align-items: center; gap: 4px; padding: 6px 11px; border-radius: 8px;
  font-size: 12.5px; font-weight: 600; border: 1px solid var(--border); background: var(--surface-2);
  cursor: pointer; transition: 0.14s;
}
.btn:hover { border-color: var(--border-hi); background: #202a3d; }
.btn-primary { background: var(--accent); color: #06131c; border-color: transparent; }
.btn-primary:hover { background: #74d1ff; }
.btn-os { background: var(--mint-soft); color: var(--mint); border-color: rgba(46, 230, 166, 0.35); }
.btn-os:hover { background: rgba(46, 230, 166, 0.24); }
.btn-prompt { background: rgba(168, 127, 255, 0.16); color: #d8c2ff; border-color: rgba(168, 127, 255, 0.45); }
.btn-prompt:hover { background: rgba(168, 127, 255, 0.28); color: #fff; }

.empty-state {
  text-align: center; padding: 64px 20px; color: var(--muted);
  background: var(--surface); border: 1px dashed var(--border); border-radius: var(--radius);
}

.modal-backdrop {
  position: fixed; inset: 0; background: rgba(4, 6, 12, 0.78); backdrop-filter: blur(6px);
  display: none; align-items: center; justify-content: center; padding: 20px; z-index: 60;
}
.modal-backdrop.open { display: flex; }
.modal {
  background: var(--surface); border: 1px solid var(--border-hi); border-radius: 16px;
  max-width: 720px; width: 100%; max-height: 88vh; overflow-y: auto; box-shadow: 0 24px 64px rgba(0,0,0,0.6);
}
.modal-header {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  padding: 18px 20px 12px; border-bottom: 1px solid var(--border);
}
.modal-close {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px;
  width: 32px; height: 32px; cursor: pointer; font-size: 18px; line-height: 1;
}
.modal-body { padding: 16px 20px 22px; display: flex; flex-direction: column; gap: 14px; }
.modal-preview { width: 100%; max-height: 320px; object-fit: cover; border-radius: 10px; background: #0d111a; }
.modal-section h4 { margin: 0 0 6px; font-size: 13px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
.modal-section p { margin: 0; font-size: 14px; color: var(--text); white-space: pre-wrap; }
.prompt-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 6px; }
.prompt-head h4 { margin: 0; }
.prompt-meta-right { display: flex; align-items: center; gap: 8px; }
.prompt-src-tag {
  font-size: 11px; padding: 2px 7px; border-radius: 6px;
  background: rgba(168, 127, 255, 0.14); border: 1px solid rgba(168, 127, 255, 0.35); color: #d3b8ff;
}
.copy-btn {
  padding: 3px 9px; border-radius: 7px; border: 1px solid var(--border-hi);
  background: var(--surface-2); color: var(--text); font-size: 11.5px; cursor: pointer; transition: 0.15s;
}
.copy-btn:hover { border-color: var(--accent); color: var(--accent); }
.prompt-pre {
  background: var(--bg); border: 1px solid rgba(168, 127, 255, 0.32); border-radius: 10px;
  padding: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px; white-space: pre-wrap; word-break: break-word; max-height: 220px; overflow-y: auto; margin: 0;
}
.creator-quote {
  background: rgba(255, 255, 255, 0.025); border-left: 3px solid var(--accent); border-radius: 0 9px 9px 0;
  padding: 10px 12px; font-size: 13px; color: #d7e2f4; white-space: pre-wrap; word-break: break-word; line-height: 1.55; margin: 0;
}

footer {
  border-top: 1px solid var(--border); padding: 24px 0 36px; color: var(--muted); font-size: 13px;
}
.footer-inner { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; }
.footer-inner a { color: var(--accent); }

@media (max-width: 640px) {
  .grid { grid-template-columns: 1fr; }
  .brand-sub { display: none; }
}

@media (max-width: 1200px) {
  .topbar-inner { position:relative; display:block; padding:8px 14px; }
  .topbar .brand { min-height:32px; width:max-content; }
  .brand-sub { display:none; }
  .nav-links { margin-top:6px; gap:7px; overflow-x:auto; scrollbar-width:thin; }
  .topbar .nav-btn { flex:none; white-space:nowrap; padding:6px 10px; }
  .topbar .lang-group { position:absolute; top:8px; right:14px; }
}
.doc-article { overflow-wrap:anywhere; }
.doc-article .tag { max-width:100%; white-space:normal; }
@media (max-width:680px) {
  .grid, .wrap .guide-grid { grid-template-columns: minmax(0, 1fr); }
  main.wrap:has(.doc-article) { padding:0 8px; }
  main .doc-article { margin:16px auto 32px; padding:18px 12px; }
  .doc-article .step-card { padding:14px 10px; }
  .step-card .step-figure { margin:12px -10px; padding:2px; }
  .step-card .step-img { height:auto; object-fit:contain; }
  .step-card .step-figcaption { padding:0 6px 6px; }
  .doc-article .code-copy-wrap pre { padding:42px 10px 12px; line-height:1.75; }
}
"""

APP_JS = r"""(function () {
  const LANG = (String(window.__ATLAS_LANG__ || document.documentElement.lang || 'zh')).toLowerCase().startsWith('en') ? 'en' : 'zh';
  const IS_EN = LANG === 'en';
  const ASSET_BASE = String(window.__ATLAS_BASE__ || '.').replace(/\/$/, '');

  const GENRE_META = {
    '射击 FPS': { icon: '🔫', order: 1, en: 'FPS & Shooter' },
    'RPG/冒险': { icon: '⚔️', order: 2, en: 'RPG & Adventure' },
    '动作/平台': { icon: '🏃', order: 3, en: 'Action & Platformer' },
    '竞速/物理': { icon: '🏎️', order: 4, en: 'Racing & Physics' },
    '策略/模拟': { icon: '♟️', order: 5, en: 'Strategy & Sim' },
    '益智/解谜': { icon: '🧩', order: 6, en: 'Puzzle & Logic' },
    '沙盒/3D 探索': { icon: '🌍', order: 7, en: 'Sandbox & 3D World' },
    'AI 创意实验': { icon: '🧪', order: 8, en: 'AI Demos & Experiments' },
    '其他': { icon: '✨', order: 9, en: 'Experimental' },
  };

  const TAG_EN_MAP = {
    'AI 辅助编程': 'AI-Assisted',
    '独立代码游戏': 'Indie Code',
    '纯代码无素材': 'Procedural / Zero-Asset',
    '单文件': 'Single-File',
    '开源代码': 'Open Source',
    'OSM 地理数据': 'OSM Geo Data',
    '开放世界': 'Open World',
    '体素引擎': 'Voxel Engine',
    '物理破坏': 'Physics Destruction',
    '3D 叙事': '3D Narrative',
    '体积雾 Shader': 'Volumetric Fog Shader',
    '多智能体编排': 'Multi-Agent',
    '动作战斗': 'Action Combat',
    'Persistent 模式': 'Persistent Mode',
    'Blender 脚本': 'Blender Script',
    '像素美术': 'Pixel Art',
    '互动叙事': 'Interactive Fiction',
    'fal AI 素材': 'fal AI Assets',
    '塔防策略': 'Tower Defense',
    '高速夜景': 'Night Racing',
    'js13k 极限代码': 'js13k Compact',
  };

  const SOURCE_EN_MAP = {
    'Max Blade': 'Max Blade',
    'Astra Games': 'Astra Games',
    'Frontier Games': 'Frontier Games',
    'Vibe Jam': 'Vibe Jam',
    'OpenGame': 'OpenGame',
    'Roam Here': 'Roam Here',
    'X / AI 榜单': 'X / AI Showcase',
    'GitHub 开源': 'GitHub OSS',
    'Show HN': 'Show HN',
    'itch.io': 'itch.io',
    'Spawn.co': 'Spawn.co',
    'Patch.gg': 'Patch.gg',
    'Websim': 'Websim',
    'Devin Arcade': 'Devin Arcade',
    'HF Spaces': 'HF Spaces',
    'Reddit': 'Reddit',
    '其他来源': 'Community',
  };

  const UI = IS_EN ? {
    allGames: '🎮 All Games',
    sourceLabel: 'Source',
    allSources: 'All Sources',
    techLabel: 'Stack',
    allTech: 'All',
    picksLabel: 'Picks',
    onlyOS: '★ Open Source Only',
    onlyPrompt: '📝 With Original Prompt',
    onlyMethod: '💡 With Build Notes',
    onlyRecent7d: '🆕 Added Last 7d',
    viewGrouped: '📦 By Genre',
    viewFlat: '▦ Flat Grid',
    badgeOS: 'Open Source',
    badgePrompt: '📝 Prompt',
    badgeMethod: 'Build Notes',
    btnPlay: '▶ Play',
    btnPlayFull: '▶ Play in Browser',
    btnWatch: '↗ Watch Demo',
    btnWatchFull: '↗ Watch Demo / Workflow',
    btnSource: '</> Code',
    btnSourceFull: '</> View GitHub Source',
    btnDetails: 'Details',
    btnPrompt: '📝 Prompt',
    secOverview: 'Overview',
    secHow: 'How It Was Made & Key Takeaways',
    secPrompt: 'Original Author Prompt',
    secCreatorNote: "Creator's Original Post",
    copyPrompt: '📋 Copy Prompt',
    copiedPrompt: '✅ Copied',
    noSummary: 'No summary available yet.',
    noHow: 'Open the source repo or original post to explore implementation details.',
    anonCreator: 'Indie Creator',
    addedPrefix: 'Added',
    emptyState: 'No matching games found. Try clearing filters or searching another keyword.',
    loadMore: (n) => `Load more (${n} remaining)`,
    countGrouped: (n) => `${n} games grouped by genre (showing top 6 per genre)`,
    countFlat: (shown, match, total) => `Showing ${shown} of ${match} games (${total} total in atlas)`,
    catCount: (n) => `${n} games`,
    catMore: (n) => `View all ${n} →`,
    justAddedTitle: '🆕 Just Added',
    justAddedSub: 'Latest daily picks',
    justAddedMore: 'Browse all newest →',
    loadErr: 'Could not load data/games.json. Please open via a local server or GitHub Pages.',
  } : {
    allGames: '🎮 全部游戏',
    sourceLabel: '来源',
    allSources: '全部来源',
    techLabel: '技术',
    allTech: '全部',
    picksLabel: '精选',
    onlyOS: '★ 仅看开源代码',
    onlyPrompt: '📝 含原始提示词',
    onlyMethod: '💡 仅看含制作方法',
    onlyRecent7d: '🆕 近 7 天新增',
    viewGrouped: '📦 按分类分组',
    viewFlat: '▦ 平铺网格',
    badgeOS: '开源源码',
    badgePrompt: '📝 含提示词',
    badgeMethod: '含制作方法',
    btnPlay: '▶ 试玩',
    btnPlayFull: '▶ 在线试玩',
    btnWatch: '↗ 查看作品',
    btnWatchFull: '↗ 查看演示与制作思路',
    btnSource: '</> 源码',
    btnSourceFull: '</> 查看 GitHub 源码',
    btnDetails: '拆解',
    btnPrompt: '📝 提示词',
    secOverview: '作品简介',
    secHow: '制作方法与学习要点',
    secPrompt: '原作者原始提示词',
    secCreatorNote: '原作者发帖自述',
    copyPrompt: '📋 复制提示词',
    copiedPrompt: '✅ 已复制',
    noSummary: '暂无简介',
    noHow: '暂无详细拆解，可点击原帖或源码查看。',
    anonCreator: '独立开发者',
    addedPrefix: '收录于',
    emptyState: '没有匹配的游戏，试试清空筛选条件或换个关键词。',
    loadMore: (n) => `加载更多（剩余 ${n} 款）`,
    countGrouped: (n) => `共 ${n} 款游戏，已按玩法分类展示（每类先展前 6 款）`,
    countFlat: (shown, match, total) => `当前显示 ${shown} / ${match} 款游戏（库内总计 ${total} 款）`,
    catCount: (n) => `共 ${n} 款`,
    catMore: (n) => `查看该分类全部 ${n} 款 →`,
    justAddedTitle: '🆕 最新收录',
    justAddedSub: '每日自动更新上新',
    justAddedMore: '按时间查看全部最新 →',
    loadErr: '未能加载 data/games.json，请通过本地服务器或 GitHub Pages 打开。',
  };

  function displayGenre(gr) {
    const k = gr || '其他';
    if (!IS_EN) return k;
    return (GENRE_META[k] && GENRE_META[k].en) || k;
  }

  function displayTag(t) {
    if (!IS_EN) return t;
    return TAG_EN_MAP[t] || t;
  }

  function displaySource(sb) {
    if (!IS_EN) return sb;
    return SOURCE_EN_MAP[sb] || sb;
  }

  function gameTitle(g) {
    return IS_EN ? (g.title || g.title_zh || g.id) : (g.title_zh || g.title || g.id);
  }

  function gameSummary(g) {
    return IS_EN ? (g.summary_en || g.summary_zh || '') : (g.summary_zh || g.summary_en || '');
  }

  function gameHow(g) {
    return IS_EN ? (g.how_it_was_made_en || g.how_it_was_made || '') : (g.how_it_was_made || g.how_it_was_made_en || '');
  }

  const state = {
    games: [],
    query: '',
    sort: 'newest',
    viewMode: 'grouped', // 'grouped' | 'flat'
    onlyOpenSource: false,
    onlyPrompt: false,
    onlyMethod: false,
    onlyRecent7d: false,
    genre: 'ALL',
    source: 'ALL',
    tech: 'ALL',
    pageLimit: 36,
  };

  const els = {
    categoryTabs: document.getElementById('categoryTabs'),
    search: document.getElementById('searchInput'),
    sort: document.getElementById('sortSelect'),
    toggles: document.getElementById('togglePills'),
    sources: document.getElementById('sourcePills'),
    techs: document.getElementById('techPills'),
    gridWrap: document.getElementById('gamesGrid'),
    loadMoreWrap: document.getElementById('loadMoreWrap'),
    resultCount: document.getElementById('resultCount'),
    clearBtn: document.getElementById('clearFiltersBtn'),
    viewModeToggle: document.getElementById('viewModeToggle'),
    statTotal: document.getElementById('statTotal'),
    statOS: document.getElementById('statOS'),
    statMethod: document.getElementById('statMethod'),
    statUpdated: document.getElementById('statUpdated'),
    modalBackdrop: document.getElementById('modalBackdrop'),
    modalTitle: document.getElementById('modalTitle'),
    modalSub: document.getElementById('modalSub'),
    modalBody: document.getElementById('modalBody'),
    modalClose: document.getElementById('modalClose'),
  };

  function safeUrl(u) {
    if (!u || typeof u !== 'string') return '';
    try {
      const parsed = new URL(u, window.location.href);
      return (parsed.protocol === 'http:' || parsed.protocol === 'https:') ? parsed.href : '';
    } catch (_) {
      return '';
    }
  }

  function formatNum(n) {
    const v = Number(n || 0);
    if (v >= 1000) return (v / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return String(v);
  }

  function isWithinDays(dateStr, days) {
    if (!dateStr) return false;
    const t = Date.parse(dateStr);
    if (Number.isNaN(t)) return false;
    return (Date.now() - t) <= days * 86400 * 1000;
  }

  function sourceBucket(g) {
    const sc = String(g.source_channel || '').toLowerCase();
    if (sc === 'maxblade' || g.id === 'the-dukes-lawn') return 'Max Blade';
    if (sc === 'astra_games') return 'Astra Games';
    if (sc === 'frontier_games') return 'Frontier Games';
    if (sc === 'vibejam') return 'Vibe Jam';
    if (sc === 'opengame') return 'OpenGame';
    if (sc === 'roamhere') return 'Roam Here';
    if (sc.startsWith('x_') || sc.startsWith('cc0:')) return 'X / AI 榜单';
    if (sc.startsWith('github')) return 'GitHub 开源';
    if (sc === 'show_hn') return 'Show HN';
    if (sc.startsWith('itch')) return 'itch.io';
    if (sc === 'spawn') return 'Spawn.co';
    if (sc === 'patch_gg') return 'Patch.gg';
    if (sc === 'websim') return 'Websim';
    if (sc === 'devin_arcade') return 'Devin Arcade';
    if (sc === 'hf_spaces') return 'HF Spaces';
    if (sc.startsWith('reddit')) return 'Reddit';
    return '其他来源';
  }

  function postButtonLabel(url) {
    const u = String(url || '').toLowerCase();
    if (u.includes('x.com/') || u.includes('twitter.com/')) return IS_EN ? 'X Post' : 'X 原帖';
    if (u.includes('news.ycombinator.com/')) return IS_EN ? 'HN Thread' : 'HN 讨论';
    if (u.includes('reddit.com/')) return IS_EN ? 'Reddit' : 'Reddit 贴';
    if (u.includes('itch.io/')) return IS_EN ? 'itch.io' : 'itch 主页';
    if (u.includes('spawn.co/')) return IS_EN ? 'Spawn' : 'Spawn 页';
    if (u.includes('patch.gg/')) return IS_EN ? 'Patch.gg' : 'Patch 页';
    if (u.includes('websim.com/')) return IS_EN ? 'Websim' : 'Websim 页';
    if (u.includes('devinarcade.com/')) return IS_EN ? 'Devin Arcade' : 'Devin 页';
    if (u.includes('astra-games.ycombinator.com/')) return IS_EN ? 'Astra Games' : 'Astra 页';
    if (u.includes('opengame.io/')) return IS_EN ? 'OpenGame' : 'OpenGame 页';
    if (u.includes('roamhere.org/')) return IS_EN ? 'Roam Here' : 'Roam 页';
    if (u.includes('huggingface.co/spaces/')) return IS_EN ? 'HF Space' : 'HF 源码';
    return IS_EN ? 'Post' : '原帖';
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeLink(className, text, href) {
    const a = el('a', className, text);
    a.href = safeUrl(href) || '#';
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    return a;
  }

  function renderCategoryTabs() {
    const counts = new Map();
    state.games.forEach(g => {
      const gr = g.genre || '其他';
      counts.set(gr, (counts.get(gr) || 0) + 1);
    });
    els.categoryTabs.innerHTML = '';

    const allTab = el('button', 'cat-tab' + (state.genre === 'ALL' ? ' active' : ''));
    allTab.appendChild(el('span', '', UI.allGames));
    allTab.appendChild(el('span', 'cat-tab-cnt', String(state.games.length)));
    allTab.onclick = () => { state.genre = 'ALL'; state.pageLimit = 36; render(); };
    els.categoryTabs.appendChild(allTab);

    Array.from(counts.entries())
      .sort((a, b) => ((GENRE_META[a[0]] || {}).order || 99) - ((GENRE_META[b[0]] || {}).order || 99))
      .forEach(([name, cnt]) => {
        const icon = (GENRE_META[name] || {}).icon || '🎮';
        const tab = el('button', 'cat-tab' + (state.genre === name ? ' active' : ''));
        tab.appendChild(el('span', '', `${icon} ${displayGenre(name)}`));
        tab.appendChild(el('span', 'cat-tab-cnt', String(cnt)));
        tab.onclick = () => {
          state.genre = (state.genre === name ? 'ALL' : name);
          state.pageLimit = 36;
          render();
        };
        els.categoryTabs.appendChild(tab);
      });
  }

  function buildFilterPills() {
    const srcCounts = new Map();
    const techCounts = new Map();
    state.games.forEach(g => {
      const sb = sourceBucket(g);
      srcCounts.set(sb, (srcCounts.get(sb) || 0) + 1);
      [...(g.models || []), ...(g.tech_stack || [])].forEach(t => {
        if (!t) return;
        const norm = t.startsWith('Claude') ? 'Claude' : (t.startsWith('GPT') ? 'GPT' : t);
        techCounts.set(norm, (techCounts.get(norm) || 0) + 1);
      });
    });

    els.sources.innerHTML = '';
    els.sources.appendChild(el('span', 'pill-label', UI.sourceLabel));
    const allS = el('button', 'pill' + (state.source === 'ALL' ? ' active' : ''), UI.allSources);
    allS.onclick = () => { state.source = 'ALL'; state.pageLimit = 36; render(); };
    els.sources.appendChild(allS);
    Array.from(srcCounts.entries()).sort((a, b) => b[1] - a[1]).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.source === name ? ' active' : ''), `${displaySource(name)} (${cnt})`);
      b.onclick = () => { state.source = (state.source === name ? 'ALL' : name); state.pageLimit = 36; render(); };
      els.sources.appendChild(b);
    });

    els.techs.innerHTML = '';
    els.techs.appendChild(el('span', 'pill-label', UI.techLabel));
    const allT = el('button', 'pill' + (state.tech === 'ALL' ? ' active' : ''), UI.allTech);
    allT.onclick = () => { state.tech = 'ALL'; state.pageLimit = 36; render(); };
    els.techs.appendChild(allT);
    Array.from(techCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 10).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.tech === name ? ' active' : ''), `${displayTag(name)} (${cnt})`);
      b.onclick = () => { state.tech = (state.tech === name ? 'ALL' : name); state.pageLimit = 36; render(); };
      els.techs.appendChild(b);
    });
  }

  function renderTogglePills() {
    els.toggles.innerHTML = '';
    els.toggles.appendChild(el('span', 'pill-label', UI.picksLabel));
    const specs = [
      { key: 'onlyOpenSource', label: UI.onlyOS, cls: 'mint' },
      { key: 'onlyPrompt', label: UI.onlyPrompt, cls: 'violet' },
      { key: 'onlyMethod', label: UI.onlyMethod, cls: 'amber' },
      { key: 'onlyRecent7d', label: UI.onlyRecent7d, cls: '' },
    ];
    specs.forEach(s => {
      const active = Boolean(state[s.key]);
      const b = el('button', `pill${active ? ' active ' + s.cls : ''}`, s.label);
      b.onclick = () => { state[s.key] = !state[s.key]; state.pageLimit = 36; render(); };
      els.toggles.appendChild(b);
    });
  }

  function renderViewToggle() {
    els.viewModeToggle.innerHTML = '';
    const gBtn = el('button', 'view-btn' + (state.viewMode === 'grouped' ? ' active' : ''), UI.viewGrouped);
    gBtn.onclick = () => { state.viewMode = 'grouped'; render(); };
    const fBtn = el('button', 'view-btn' + (state.viewMode === 'flat' ? ' active' : ''), UI.viewFlat);
    fBtn.onclick = () => { state.viewMode = 'flat'; render(); };
    els.viewModeToggle.appendChild(gBtn);
    els.viewModeToggle.appendChild(fBtn);
  }

  function filterAndSort() {
    const normalizeSearch = value => value.toLowerCase().replace(/[’‘']/g, '');
    const q = normalizeSearch(state.query.trim());
    const list = state.games.filter(g => {
      if (state.onlyOpenSource && !g.is_open_source) return false;
      if (state.onlyPrompt && !String(g.prompt_excerpt || '').trim()) return false;
      if (state.onlyMethod && !g.has_prompt_or_method) return false;
      if (state.onlyRecent7d && !isWithinDays(g.added_at, 7)) return false;
      if (state.genre !== 'ALL' && (g.genre || '其他') !== state.genre) return false;
      if (state.source !== 'ALL' && sourceBucket(g) !== state.source) return false;
      if (state.tech !== 'ALL') {
        const allTags = [...(g.models || []), ...(g.tech_stack || [])].map(t =>
          t.startsWith('Claude') ? 'Claude' : (t.startsWith('GPT') ? 'GPT' : t)
        );
        if (!allTags.includes(state.tech)) return false;
      }
      if (q) {
        const hay = [
          g.title, g.title_zh, g.author, g.genre, displayGenre(g.genre),
          g.summary_zh, g.summary_en, g.how_it_was_made, g.how_it_was_made_en,
          g.prompt_excerpt, g.creator_note,
          sourceBucket(g), displaySource(sourceBucket(g)),
          ...(g.models || []), ...(g.tech_stack || []),
          ...(g.models || []).map(displayTag), ...(g.tech_stack || []).map(displayTag),
        ].join(' ');
        if (!normalizeSearch(hay).includes(q)) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (state.sort === 'likes') {
        return (Number(b.likes || 0) + Number(b.stars || 0) * 5) - (Number(a.likes || 0) + Number(a.stars || 0) * 5);
      }
      if (state.sort === 'opensource') {
        const osDiff = Number(Boolean(b.is_open_source)) - Number(Boolean(a.is_open_source));
        if (osDiff !== 0) return osDiff;
        return (Number(b.stars || 0) * 5 + Number(b.likes || 0)) - (Number(a.stars || 0) * 5 + Number(a.likes || 0));
      }
      const dDiff = String(b.added_at || '').localeCompare(String(a.added_at || ''));
      if (dDiff !== 0) return dDiff;
      const seqDiff = Number(b.added_seq || 0) - Number(a.added_seq || 0);
      if (seqDiff !== 0) return seqDiff;
      return (Number(b.likes || 0) + Number(b.stars || 0) * 5) - (Number(a.likes || 0) + Number(a.stars || 0) * 5);
    });
    return list;
  }

  const videoObserver = ('IntersectionObserver' in window)
    ? new IntersectionObserver((entries) => {
        entries.forEach(entry => {
          const v = entry.target;
          if (entry.isIntersecting) {
            if (!v.src && v.dataset.src) v.src = v.dataset.src;
            const p = v.play();
            if (p && typeof p.catch === 'function') p.catch(() => {});
          } else {
            if (!v.paused) v.pause();
          }
        });
      }, { rootMargin: '160px 0px', threshold: 0.05 })
    : null;

  function relAsset(p) {
    if (!p) return ASSET_BASE + '/assets/no-preview.svg';
    return ASSET_BASE + '/' + String(p).replace(/^\.?\//, '');
  }

  function openModal(g) {
    const mainTitle = gameTitle(g);
    els.modalTitle.textContent = mainTitle;
    const altTitle = (!IS_EN && g.title && g.title !== g.title_zh) ? (g.title + ' · ') : '';
    els.modalSub.textContent = `${altTitle}${g.author || UI.anonCreator} · ${displaySource(sourceBucket(g))} · ${UI.addedPrefix} ${g.added_at || '-'}`;
    els.modalBody.innerHTML = '';

    const posterSrc = relAsset(g.preview_poster || g.gif);
    if (g.preview_video) {
      const vid = el('video', 'modal-preview');
      vid.src = relAsset(g.preview_video);
      vid.poster = posterSrc;
      vid.autoplay = true;
      vid.loop = true;
      vid.muted = true;
      vid.playsInline = true;
      vid.controls = true;
      els.modalBody.appendChild(vid);
    } else {
      const img = el('img', 'modal-preview');
      img.src = posterSrc;
      img.alt = mainTitle;
      img.onerror = () => { img.src = ASSET_BASE + '/assets/no-preview.svg'; };
      els.modalBody.appendChild(img);
    }

    const tags = el('div', 'tags');
    (g.models || []).forEach(m => tags.appendChild(el('span', 'tag model', displayTag(m))));
    (g.tech_stack || []).forEach(t => tags.appendChild(el('span', 'tag', displayTag(t))));
    if (g.genre) tags.appendChild(el('span', 'tag', displayGenre(g.genre)));
    els.modalBody.appendChild(tags);

    const sec1 = el('div', 'modal-section');
    sec1.appendChild(el('h4', '', UI.secOverview));
    sec1.appendChild(el('p', '', gameSummary(g) || UI.noSummary));
    els.modalBody.appendChild(sec1);

    const sec2 = el('div', 'modal-section');
    sec2.appendChild(el('h4', '', UI.secHow));
    sec2.appendChild(el('p', '', gameHow(g) || UI.noHow));
    els.modalBody.appendChild(sec2);

    if (g.prompt_excerpt) {
      const secP = el('div', 'modal-section');
      const head = el('div', 'prompt-head');
      head.appendChild(el('h4', '', UI.secPrompt));
      const right = el('div', 'prompt-meta-right');
      const srcLabels = IS_EN
        ? { x_prompt: 'X Post', github_prompt: 'GitHub Prompt', github_claude_md: 'GitHub CLAUDE.md', websim_v1: 'Websim v1' }
        : { x_prompt: 'X 原帖', github_prompt: 'GitHub 提示词', github_claude_md: 'GitHub CLAUDE.md', websim_v1: 'Websim 初始版' };
      if (g.prompt_source && srcLabels[g.prompt_source]) {
        right.appendChild(el('span', 'prompt-src-tag', srcLabels[g.prompt_source]));
      }
      const copyBtn = el('button', 'copy-btn', UI.copyPrompt);
      copyBtn.type = 'button';
      copyBtn.onclick = () => {
        const txt = String(g.prompt_excerpt || '');
        const done = () => {
          copyBtn.textContent = UI.copiedPrompt;
          setTimeout(() => { copyBtn.textContent = UI.copyPrompt; }, 1600);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(done).catch(() => {});
        } else {
          const ta = document.createElement('textarea');
          ta.value = txt;
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand('copy'); done(); } catch (_) {}
          document.body.removeChild(ta);
        }
      };
      right.appendChild(copyBtn);
      head.appendChild(right);
      secP.appendChild(head);
      secP.appendChild(el('pre', 'prompt-pre', g.prompt_excerpt));
      els.modalBody.appendChild(secP);
    }

    if (g.creator_note && g.creator_note.trim() !== String(g.prompt_excerpt || '').trim()) {
      const secN = el('div', 'modal-section');
      secN.appendChild(el('h4', '', UI.secCreatorNote));
      secN.appendChild(el('blockquote', 'creator-quote', g.creator_note));
      els.modalBody.appendChild(secN);
    }

    const actions = el('div', 'card-actions');
    const isDemo = String(g.kind || 'game') === 'demo';
    if (g.play_url) actions.appendChild(makeLink('btn btn-primary', isDemo ? UI.btnWatchFull : UI.btnPlayFull, g.play_url));
    if (g.id) {
      const detailLink = el('a', 'btn', IS_EN ? 'Game Detail Page →' : '独立详情页 →');
      detailLink.href = './games/' + encodeURIComponent(String(g.id)) + '.html';
      actions.appendChild(detailLink);
    }
    if (g.repo_url) actions.appendChild(makeLink('btn btn-os', UI.btnSourceFull, g.repo_url));
    if (g.post_url && g.post_url !== g.play_url) actions.appendChild(makeLink('btn', postButtonLabel(g.post_url), g.post_url));
    els.modalBody.appendChild(actions);

    els.modalBackdrop.classList.add('open');
    document.body.style.overflow = 'hidden';
  }

  function closeModal() {
    els.modalBackdrop.classList.remove('open');
    document.body.style.overflow = '';
  }

  function renderCard(g) {
    const mainTitle = gameTitle(g);
    const card = el('article', 'card');
    const thumb = el('div', 'thumb-wrap');
    thumb.onclick = () => openModal(g);

    const posterSrc = relAsset(g.preview_poster || g.gif);
    if (g.preview_video) {
      const vid = el('video');
      vid.dataset.src = relAsset(g.preview_video);
      vid.poster = posterSrc;
      vid.muted = true;
      vid.loop = true;
      vid.playsInline = true;
      vid.preload = 'none';
      vid.setAttribute('muted', '');
      vid.setAttribute('playsinline', '');
      vid.onerror = () => {
        const fallbackImg = el('img');
        fallbackImg.src = posterSrc;
        fallbackImg.alt = mainTitle;
        vid.replaceWith(fallbackImg);
      };
      thumb.appendChild(vid);
      if (videoObserver) {
        videoObserver.observe(vid);
      } else {
        vid.src = vid.dataset.src;
        vid.autoplay = true;
      }
    } else {
      const img = el('img');
      img.loading = 'lazy';
      img.src = posterSrc;
      img.alt = mainTitle;
      img.onerror = () => { img.src = ASSET_BASE + '/assets/no-preview.svg'; };
      thumb.appendChild(img);
    }

    const overlay = el('div', 'badges-overlay');
    if (g.is_open_source) overlay.appendChild(el('span', 'badge badge-os', UI.badgeOS));
    if (g.prompt_excerpt) overlay.appendChild(el('span', 'badge badge-prompt', UI.badgePrompt));
    if (g.has_prompt_or_method) overlay.appendChild(el('span', 'badge badge-method', UI.badgeMethod));
    thumb.appendChild(overlay);
    if (g.genre) thumb.appendChild(el('span', 'badge badge-genre', displayGenre(g.genre)));
    card.appendChild(thumb);

    const body = el('div', 'card-body');
    const titleWrap = el('div');
    const h3 = el('h3', 'card-title', mainTitle);
    h3.onclick = () => openModal(g);
    titleWrap.appendChild(h3);
    if (!IS_EN && g.title && g.title_zh && g.title !== g.title_zh) {
      titleWrap.appendChild(el('div', 'card-subtitle', g.title));
    }
    body.appendChild(titleWrap);

    const tags = el('div', 'tags');
    (g.models || []).slice(0, 2).forEach(m => tags.appendChild(el('span', 'tag model', displayTag(m))));
    (g.tech_stack || []).slice(0, 3).forEach(t => tags.appendChild(el('span', 'tag', displayTag(t))));
    body.appendChild(tags);

    const sumText = gameSummary(g);
    const howText = gameHow(g);
    const promptText = String(g.prompt_excerpt || '').trim();
    if (sumText) body.appendChild(el('p', 'summary', sumText));
    if (promptText) {
      const pBox = el('div', 'prompt-box', '📝 ' + promptText.replace(/\s+/g, ' '));
      pBox.title = UI.secPrompt;
      pBox.onclick = () => openModal(g);
      body.appendChild(pBox);
    } else if (howText) {
      body.appendChild(el('div', 'method-box', '💡 ' + howText));
    }

    const meta = el('div', 'card-meta');
    const left = el('span', '', `${g.author || UI.anonCreator} · ${displaySource(sourceBucket(g))}`);
    const rightParts = [];
    if (Number(g.likes || 0) > 0) rightParts.push(`♥ ${formatNum(g.likes)}`);
    if (Number(g.stars || 0) > 0) rightParts.push(`★ ${formatNum(g.stars)}`);
    if (g.added_at) rightParts.push(g.added_at);
    meta.appendChild(left);
    meta.appendChild(el('span', '', rightParts.join(' · ')));
    body.appendChild(meta);

    const actions = el('div', 'card-actions');
    const isDemo = String(g.kind || 'game') === 'demo';
    if (g.play_url) actions.appendChild(makeLink('btn btn-primary', isDemo ? UI.btnWatch : UI.btnPlay, g.play_url));
    if (g.repo_url) actions.appendChild(makeLink('btn btn-os', UI.btnSource, g.repo_url));
    const detailBtn = el('button', promptText ? 'btn btn-prompt' : 'btn', promptText ? UI.btnPrompt : UI.btnDetails);
    detailBtn.onclick = () => openModal(g);
    actions.appendChild(detailBtn);
    if (g.post_url && g.post_url !== g.play_url) {
      actions.appendChild(makeLink('btn', postButtonLabel(g.post_url), g.post_url));
    }
    body.appendChild(actions);

    card.appendChild(body);
    return card;
  }

  function renderGroupedSections(list) {
    const groups = new Map();
    list.forEach(g => {
      const gr = g.genre || '其他';
      if (!groups.has(gr)) groups.set(gr, []);
      groups.get(gr).push(g);
    });

    const wrap = el('div', 'grouped-wrap');

    // Pin the 6 most recently added games right at the top so daily updates are immediately visible
    if (state.sort === 'newest' && list.length > 0) {
      const freshSec = el('section', 'cat-section');
      const freshHead = el('div', 'cat-section-head');
      const freshTitle = el('h2', 'cat-section-title');
      freshTitle.appendChild(el('span', '', UI.justAddedTitle));
      freshTitle.appendChild(el('span', 'cat-section-cnt', UI.justAddedSub));
      freshHead.appendChild(freshTitle);

      const freshMore = el('button', 'cat-more-btn', UI.justAddedMore);
      freshMore.onclick = () => {
        state.viewMode = 'flat';
        state.sort = 'newest';
        state.pageLimit = 36;
        render();
        window.scrollTo({ top: 0, behavior: 'smooth' });
      };
      freshHead.appendChild(freshMore);
      freshSec.appendChild(freshHead);

      const freshGrid = el('div', 'grid');
      list.slice(0, 6).forEach(g => freshGrid.appendChild(renderCard(g)));
      freshSec.appendChild(freshGrid);
      wrap.appendChild(freshSec);
    }

    Array.from(groups.entries())
      .sort((a, b) => ((GENRE_META[a[0]] || {}).order || 99) - ((GENRE_META[b[0]] || {}).order || 99))
      .forEach(([genreName, items]) => {
        const sortedGenre = [...items].sort((a, b) =>
          (Number(b.likes || 0) + Number(b.stars || 0) * 5) - (Number(a.likes || 0) + Number(a.stars || 0) * 5)
        );
        const sec = el('section', 'cat-section');
        const head = el('div', 'cat-section-head');
        const icon = (GENRE_META[genreName] || {}).icon || '🎮';
        const title = el('h2', 'cat-section-title');
        title.appendChild(el('span', '', `${icon} ${displayGenre(genreName)}`));
        title.appendChild(el('span', 'cat-section-cnt', UI.catCount(sortedGenre.length)));
        head.appendChild(title);

        if (sortedGenre.length > 6) {
          const moreBtn = el('button', 'cat-more-btn', UI.catMore(sortedGenre.length));
          moreBtn.onclick = () => {
            state.genre = genreName;
            state.pageLimit = 60;
            render();
            window.scrollTo({ top: 0, behavior: 'smooth' });
          };
          head.appendChild(moreBtn);
        }
        sec.appendChild(head);

        const grid = el('div', 'grid');
        sortedGenre.slice(0, 6).forEach(g => grid.appendChild(renderCard(g)));
        sec.appendChild(grid);
        wrap.appendChild(sec);
      });
    return wrap;
  }

  function render() {
    renderCategoryTabs();
    renderTogglePills();
    buildFilterPills();
    renderViewToggle();

    const list = filterAndSort();
    const useGrouped = (state.viewMode === 'grouped' && state.genre === 'ALL' && !state.query.trim() && !state.onlyPrompt);
    const navPromptEl = document.getElementById('navPromptsLink');
    if (navPromptEl) navPromptEl.classList.toggle('active', Boolean(state.onlyPrompt));
    els.resultCount.textContent = useGrouped
      ? UI.countGrouped(list.length)
      : UI.countFlat(Math.min(list.length, state.pageLimit), list.length, state.games.length);

    const hasFilter = Boolean(state.query || state.onlyOpenSource || state.onlyPrompt || state.onlyMethod || state.onlyRecent7d || state.genre !== 'ALL' || state.source !== 'ALL' || state.tech !== 'ALL');
    els.clearBtn.style.display = hasFilter ? '' : 'none';

    els.gridWrap.innerHTML = '';
    els.loadMoreWrap.innerHTML = '';
    if (!list.length) {
      els.gridWrap.appendChild(el('div', 'empty-state', UI.emptyState));
      return;
    }

    if (useGrouped) {
      els.gridWrap.appendChild(renderGroupedSections(list));
      return;
    }

    const flatGrid = el('div', 'grid flat');
    list.slice(0, state.pageLimit).forEach(g => flatGrid.appendChild(renderCard(g)));
    els.gridWrap.appendChild(flatGrid);

    if (list.length > state.pageLimit) {
      const btn = el('button', 'load-more-btn', UI.loadMore(list.length - state.pageLimit));
      btn.onclick = () => { state.pageLimit += 36; render(); };
      els.loadMoreWrap.appendChild(btn);
    }
  }

  function hydrate(games) {
    state.games = Array.isArray(games) ? games : [];
    els.statTotal.textContent = String(state.games.length);
    els.statOS.textContent = String(state.games.filter(g => g.is_open_source).length);
    els.statMethod.textContent = String(state.games.filter(g => g.has_prompt_or_method).length);
    const latest = state.games.map(g => g.added_at || '').sort().pop() || '-';
    els.statUpdated.textContent = latest;
    render();
  }

  els.search.addEventListener('input', e => { state.query = e.target.value; state.pageLimit = 36; render(); });
  els.sort.addEventListener('change', e => { state.sort = e.target.value; render(); });
  els.clearBtn.addEventListener('click', () => {
    state.query = '';
    state.onlyOpenSource = false;
    state.onlyPrompt = false;
    state.onlyMethod = false;
    state.onlyRecent7d = false;
    state.genre = 'ALL';
    state.source = 'ALL';
    state.tech = 'ALL';
    state.pageLimit = 36;
    els.search.value = '';
    render();
  });
  els.modalClose.addEventListener('click', closeModal);
  els.modalBackdrop.addEventListener('click', e => { if (e.target === els.modalBackdrop) closeModal(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });

  function openPromptsView(scrollToGrid) {
    state.onlyPrompt = true;
    state.onlyOpenSource = false;
    state.onlyMethod = false;
    state.onlyRecent7d = false;
    state.genre = 'ALL';
    state.source = 'ALL';
    state.tech = 'ALL';
    state.query = '';
    state.pageLimit = 72;
    if (els.search) els.search.value = '';
    render();
    if (scrollToGrid && els.gridWrap) {
      els.gridWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  const navPromptLink = document.getElementById('navPromptsLink');
  if (navPromptLink) {
    navPromptLink.addEventListener('click', e => {
      e.preventDefault();
      if (history.replaceState) history.replaceState(null, '', '#prompts');
      openPromptsView(true);
    });
  }
  if (window.location.hash === '#prompts') {
    state.onlyPrompt = true;
    state.pageLimit = 72;
  }
  window.addEventListener('hashchange', () => {
    if (window.location.hash === '#prompts') openPromptsView(true);
  });

  if (Array.isArray(window.__ATLAS_DATA__)) {
    hydrate(window.__ATLAS_DATA__);
  }
  const DATA_VER = String(window.__ATLAS_DATA_VER__ || '');
  fetch(ASSET_BASE + '/data/games.json' + (DATA_VER ? '?v=' + DATA_VER : ''))
    .then(r => r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status)))
    .then(data => hydrate(data))
    .catch(() => {
      if (!state.games.length) {
        els.gridWrap.innerHTML = '';
        els.gridWrap.appendChild(el('div', 'empty-state', UI.loadErr));
      }
    });
})();
"""


def _sanitize_md(text: str) -> str:
    clean = html.escape(str(text or "").replace("\n", " ").strip())
    return clean.replace("|", "\\|")


def _render_index_html(
    games: list[dict[str, Any]],
    repo_slug: str,
    updated_date: str,
    lang: str = "zh-CN",
    css_ver: str = "",
    js_ver: str = "",
    data_ver: str = "",
    featured_episode: dict[str, Any] | None = None,
    has_grok5_field: bool = False,
) -> str:
    is_en = lang.lower().startswith("en")
    repo_url = f"https://github.com/{repo_slug}" if repo_slug else "https://github.com"
    submit_url = f"{repo_url}/issues/new" if repo_slug else "https://github.com"
    episode_link = ""
    if featured_episode:
        slug = html.escape(featured_episode["slug"])
        label = "Source Guides" if is_en else "源码拆解"
        count = len(featured_episode["items"])
        title = slug.upper() + (f" · {count} games" if is_en else f" · 本期 {count} 款游戏")
        episode_link = (
            f'<a class="nav-btn" style="display:inline-block;margin:0 0 14px;color:var(--mint);white-space:normal;line-height:1.5" '
            f'href="./guides/index.html#{slug}">{label} · {title} →</a>'
        )

    inline_games = games[:24]
    og_image_rel = next(
        (str(g.get("preview_poster") or g.get("gif") or "") for g in inline_games if g.get("preview_poster") or g.get("gif")),
        "",
    ).lstrip("./")
    og_image_url = f"https://{CUSTOM_DOMAIN}/{og_image_rel}" if og_image_rel else ""

    if is_en:
        slim = [
            {k: v for k, v in g.items() if k not in ("title_zh", "summary_zh", "how_it_was_made")}
            for g in inline_games
        ]
        inline_json = json.dumps(slim, ensure_ascii=False).replace("</", "<\\/")
        title = "AI Game Atlas · Playable AI-Coded Browser Games & Open-Source Code"
        desc = f"Daily curated playable browser games built with AI coding models, featuring GitHub source code and technical breakdowns. Updated {updated_date}."
        canonical = f"https://{CUSTOM_DOMAIN}/en/"
        og_locale = "en_US"
        css_href = "../styles.css" + (f"?v={css_ver}" if css_ver else "")
        js_href = "../app.js" + (f"?v={js_ver}" if js_ver else "")
        asset_base = ".."
        lang_code = "en"
        brand_sub = "Playable AI-Coded Games & Open-Source Lab"
        nav_prompts = "📝 Prompts"
        nav_collections = "📺 Video Picks"
        nav_guides = "Source Guides"
        nav_about = "About"
        nav_repo = "GitHub ↗"
        nav_submit = "Submit / Removal"
        switch_href = "../index.html"
        switch_label = "🌐 中文"
        switch_hreflang = "zh-CN"
        hero_h1 = "Discover Playable Browser Games Built with AI Code Every Day"
        hero_p = "Playable AI-coded web games collected across models, spotlighting <strong>open-source GitHub repos</strong>, <strong>shader &amp; engine breakdowns</strong>, and <strong>practical build notes</strong>."
        lbl_total = "Playable Games"
        lbl_os = "Open-Source Repos"
        lbl_method = "Build Breakdowns"
        lbl_updated = "Last Updated"
        aria_cats = "Game genres"
        aria_ctrl = "Search and filters"
        search_ph = "Search games, creators, Three.js / WebGPU, source platform, or build notes..."
        aria_sort = "Sort by"
        opt_newest = "Newest Added"
        opt_likes = "Most Popular"
        opt_os = "Open Source First"
        loading_txt = "Loading..."
        clear_txt = "Clear All Filters"
        aria_view = "Switch view mode"
        close_lbl = "Close"
        footer_copy = "All game rights belong to their original creators. AI Game Atlas is an educational index with short previews and does not host third-party games."
        f_guides, f_about, f_privacy, f_disclaimer = "Source Guides", "About", "Privacy Policy", "Disclaimer"
    else:
        inline_json = json.dumps(inline_games, ensure_ascii=False).replace("</", "<\\/")
        title = "AI Game Atlas · AI 代码游戏灵感与学习库"
        desc = f"每日自动收集可玩 AI 代码游戏，聚焦 GitHub 开源源码与制作方法拆解。最近更新 {updated_date}。"
        canonical = f"https://{CUSTOM_DOMAIN}/"
        og_locale = "zh_CN"
        css_href = "./styles.css" + (f"?v={css_ver}" if css_ver else "")
        js_href = "./app.js" + (f"?v={js_ver}" if js_ver else "")
        asset_base = "."
        lang_code = "zh"
        brand_sub = "AI 代码游戏灵感与学习库"
        nav_prompts = "📝 提示词库"
        nav_collections = "📺 视频合集"
        nav_guides = "源码拆解专栏"
        nav_about = "关于我们"
        nav_repo = "GitHub 仓库 ↗"
        nav_submit = "投稿 / 移除申请"
        switch_href = "./en/index.html"
        switch_label = "🌐 EN"
        switch_hreflang = "en"
        hero_h1 = "每天发现用 AI 写代码做出的可玩游戏"
        hero_p = "跨模型收集浏览器直接可玩的 AI 代码游戏，重点沉淀 <strong>GitHub 开源源码</strong>、<strong>技术栈拆解</strong>与<strong>制作方法/提示词要点</strong>，边玩边学怎么做游戏。"
        lbl_total = "款可玩游戏"
        lbl_os = "个开源源码"
        lbl_method = "篇做法拆解"
        lbl_updated = "最近更新"
        aria_cats = "游戏玩法分类"
        aria_ctrl = "筛选与检索"
        search_ph = "搜索游戏名、作者、Three.js / WebGL、来源平台、制作方法关键词..."
        aria_sort = "排序方式"
        opt_newest = "按最新收录排序"
        opt_likes = "按热度点赞排序"
        opt_os = "优先显示开源代码"
        loading_txt = "加载中..."
        clear_txt = "清空全部筛选"
        aria_view = "切换展示方式"
        close_lbl = "关闭"
        footer_copy = "所有游戏与创意版权均归原作者所有；本站仅做学习索引与短时预览，不托管游戏本体。"
        f_guides, f_about, f_privacy, f_disclaimer = "源码拆解专栏", "关于我们", "隐私政策", "免责声明"

    og_image_tags = (
        f'  <meta property="og:image" content="{html.escape(og_image_url)}">\n'
        f'  <meta name="twitter:image" content="{html.escape(og_image_url)}">\n'
        if og_image_url
        else ""
    )
    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "AI Game Atlas",
            "url": canonical,
            "description": desc,
            "inLanguage": lang,
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <meta name="google-site-verification" content="{html.escape(GSC_META_CONTENT)}">
  <meta name="google-adsense-account" content="{ADSENSE_CLIENT}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="AI Game Atlas">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{html.escape(canonical)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(desc)}">
{og_image_tags}  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="alternate" hreflang="zh-CN" href="https://{html.escape(CUSTOM_DOMAIN)}/">
  <link rel="alternate" hreflang="en" href="https://{html.escape(CUSTOM_DOMAIN)}/en/">
  <link rel="alternate" hreflang="x-default" href="https://{html.escape(CUSTOM_DOMAIN)}/">
  <script type="application/ld+json">{json_ld}</script>
{render_ga4_head_snippet(GA4_MEASUREMENT_ID)}  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
  <link rel="stylesheet" href="{css_href}">
</head>
<body>
  <header class="topbar">
    <div class="wrap topbar-inner">
      <div class="brand">
        <span class="brand-dot"></span>
        <span>AI Game Atlas</span>
        <span class="brand-sub">{html.escape(brand_sub)}</span>
      </div>
      <nav class="nav-links">
        <a class="nav-btn nav-prompt" id="navPromptsLink" href="#prompts">{html.escape(nav_prompts)}</a>
        <a class="nav-btn" href="./collections/index.html">{html.escape(nav_collections)}</a>
        <a class="nav-btn" href="./guides/index.html">{html.escape(nav_guides)}</a>
        <a class="nav-btn" href="./about.html">{html.escape(nav_about)}</a>
        <a class="nav-btn" href="{html.escape(repo_url)}" target="_blank" rel="noopener noreferrer">{html.escape(nav_repo)}</a>
        <a class="nav-btn" href="{html.escape(submit_url)}" target="_blank" rel="noopener noreferrer">{html.escape(nav_submit)}</a>
        {f'<div class="lang-group" aria-label="Language"><a class="lang-opt lang-switch" href="{switch_href}" hreflang="zh-CN">中文</a><span class="lang-opt active" aria-current="page">EN</span></div>' if is_en else f'<div class="lang-group" aria-label="语言"><span class="lang-opt active" aria-current="page">中文</span><a class="lang-opt lang-switch" href="{switch_href}" hreflang="en">EN</a></div>'}
      </nav>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <h1>{html.escape(hero_h1)}</h1>
      <p>{hero_p}</p>
      {episode_link}{' ' + build_grok5_field.entry(is_en) if has_grok5_field else ''}
      {build_maxblade.entry(is_en) if build_maxblade.members(games) else ''}
      <div class="stats-grid">
        <div class="stat-pill"><span class="stat-val accent" id="statTotal">{len(games)}</span><span class="stat-lbl">{html.escape(lbl_total)}</span></div>
        <div class="stat-pill"><span class="stat-val mint" id="statOS">{sum(1 for g in games if g.get('is_open_source'))}</span><span class="stat-lbl">{html.escape(lbl_os)}</span></div>
        <div class="stat-pill"><span class="stat-val amber" id="statMethod">{sum(1 for g in games if g.get('has_prompt_or_method'))}</span><span class="stat-lbl">{html.escape(lbl_method)}</span></div>
        <div class="stat-pill"><span class="stat-val" id="statUpdated">{html.escape(updated_date)}</span><span class="stat-lbl">{html.escape(lbl_updated)}</span></div>
      </div>
    </section>

    <nav id="categoryTabs" class="cat-tabs" aria-label="{html.escape(aria_cats)}"></nav>

    <section class="controls" aria-label="{html.escape(aria_ctrl)}">
      <div class="controls-row">
        <input id="searchInput" class="search-input" type="search" placeholder="{html.escape(search_ph)}">
        <select id="sortSelect" class="sort-select" aria-label="{html.escape(aria_sort)}">
          <option value="newest">{html.escape(opt_newest)}</option>
          <option value="likes">{html.escape(opt_likes)}</option>
          <option value="opensource">{html.escape(opt_os)}</option>
        </select>
      </div>
      <div id="togglePills" class="pill-group"></div>
      <div id="sourcePills" class="pill-group"></div>
      <div id="techPills" class="pill-group"></div>
    </section>

    <div class="result-meta">
      <span id="resultCount">{html.escape(loading_txt)}</span>
      <div class="result-right">
        <button id="clearFiltersBtn" class="clear-btn" style="display:none">{html.escape(clear_txt)}</button>
        <div id="viewModeToggle" class="view-toggle" aria-label="{html.escape(aria_view)}"></div>
      </div>
    </div>

    <div id="gamesGrid" aria-live="polite"></div>
    <div id="loadMoreWrap" class="load-more-wrap"></div>
  </main>

  <div id="modalBackdrop" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <div class="modal">
      <div class="modal-header">
        <div>
          <h2 id="modalTitle" style="margin:0;font-size:20px;"></h2>
          <div id="modalSub" style="font-size:12.5px;color:var(--muted);margin-top:3px;"></div>
        </div>
        <button id="modalClose" class="modal-close" aria-label="{html.escape(close_lbl)}">×</button>
      </div>
      <div id="modalBody" class="modal-body"></div>
    </div>
  </div>

  <footer>
    <div class="wrap footer-inner">
      <div>{html.escape(footer_copy)}</div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;">
        <a href="./collections/index.html">{html.escape(nav_collections)}</a>
        <a href="./games/index.html">{html.escape("All Games Directory" if is_en else "全部游戏目录")}</a>
        <a href="./guides/index.html">{html.escape(f_guides)}</a>
        <a href="./about.html">{html.escape(f_about)}</a>
        <a href="./privacy.html">{html.escape(f_privacy)}</a>
        <a href="./disclaimer.html">{html.escape(f_disclaimer)}</a>
        <a href="{html.escape(submit_url)}" target="_blank" rel="noopener noreferrer">GitHub Issues</a>
      </div>
    </div>
  </footer>

  <script>window.__ATLAS_LANG__ = '{lang_code}'; window.__ATLAS_BASE__ = '{asset_base}'; window.__ATLAS_DATA_VER__ = '{data_ver}'; window.__ATLAS_DATA__ = {inline_json};</script>
  <script src="{js_href}"></script>
</body>
</html>
"""


def _render_readme(games: list[dict[str, Any]], repo_slug: str, updated_date: str) -> str:
    os_count = sum(1 for g in games if g.get("is_open_source"))
    method_count = sum(1 for g in games if g.get("has_prompt_or_method"))
    pages_url = ""
    if repo_slug and "/" in repo_slug:
        owner, repo = repo_slug.split("/", 1)
        pages_url = f"https://{owner}.github.io/{repo}/"

    lines = [
        "# AI Game Atlas · AI 代码游戏灵感与学习库",
        "",
        "每天自动发现并整理的**浏览器可玩 AI 代码游戏**索引站，面向游戏开发爱好者：既能直接点开试玩，也重点整理 **GitHub 开源源码** 与 **制作思路/提示词拆解**。",
        "",
        f"- **已收录可玩游戏**：{len(games)} 款",
        f"- **含 GitHub 开源源码**：{os_count} 款",
        f"- **含制作方法/提示词拆解**：{method_count} 款",
        f"- **最近更新**：{updated_date}",
    ]
    if pages_url:
        lines.append(f"- **在线浏览（带检索与多维筛选）**：{pages_url}")

    lines.extend(["", "## 精选开源与近期收录（Top 30）", "", "| 游戏 | 玩法 & 技术栈 | 制作思路摘要 | 链接 |", "| --- | --- | --- | --- |"])
    ordered = sorted(
        games,
        key=lambda g: (1 if g.get("is_open_source") else 0, int(g.get("likes") or 0) + int(g.get("stars") or 0) * 5),
        reverse=True,
    )
    for g in ordered[:30]:
        name = _sanitize_md(g.get("title_zh") or g.get("title") or "")
        if g.get("is_open_source"):
            name = f"**{name}** `开源`"
        tags = _sanitize_md(" · ".join([str(g.get("genre") or "其他")] + list(g.get("tech_stack") or [])[:2]))
        how = _sanitize_md(str(g.get("how_it_was_made") or g.get("summary_zh") or "")[:90])
        links = []
        if g.get("play_url"):
            links.append(f"[试玩]({g['play_url']})")
        if g.get("repo_url"):
            links.append(f"[源码]({g['repo_url']})")
        if g.get("post_url"):
            links.append(f"[原帖]({g['post_url']})")
        lines.append(f"| {name} | {tags} | {how} | {' · '.join(links)} |")

    lines.extend(
        [
            "",
            "## 免责声明与移除申请",
            "",
            "所有作品、代码与原始演示视频的版权均归各自创作者所有。本仓库仅作为学习交流索引，保留 1.5 秒低清预览动图（≤ 80 KB）并完整署名与链接原作者出处，不托管任何第三方游戏本体或完整视频。原作者如希望修改署名或撤下预览/条目，请提交 GitHub Issue，会尽快处理。",
            "",
        ]
    )
    return "\n".join(lines)


def build_site(
    games: list[dict[str, Any]],
    docs_dir: Path,
    readme_path: Path,
    run_log: list[dict[str, Any]] | dict[str, Any] | None = None,
    repo_slug: str = "",
    deep_guides_path: Path | None = None,
    collections_path: Path | None = None,
) -> dict[str, Any]:
    active_pairs = [(seq, g) for seq, g in enumerate(games, start=1) if g.get("status", "active") == "active"]
    active_pairs.sort(key=lambda pair: (str(pair[1].get("added_at") or ""), pair[0]), reverse=True)
    active = [g for _, g in active_pairs]

    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "data").mkdir(parents=True, exist_ok=True)
    (docs_dir / "assets" / "gifs").mkdir(parents=True, exist_ok=True)

    # Ensure fallback no-preview.svg exists inside target docs_dir
    src_svg = PROJECT_ROOT / "docs" / "assets" / "no-preview.svg"
    dst_svg = docs_dir / "assets" / "no-preview.svg"
    if src_svg.exists() and src_svg.resolve() != dst_svg.resolve():
        shutil.copyfile(src_svg, dst_svg)

    updated_date = max((str(g.get("added_at") or "") for g in active), default=datetime.now().strftime("%Y-%m-%d"))
    if not updated_date:
        updated_date = datetime.now().strftime("%Y-%m-%d")

    public_fields = (
        "id",
        "title",
        "title_zh",
        "play_url",
        "repo_url",
        "is_open_source",
        "post_url",
        "source_channel",
        "author",
        "author_url",
        "models",
        "tech_stack",
        "genre",
        "kind",
        "summary_zh",
        "how_it_was_made",
        "has_prompt_or_method",
        "prompt_excerpt",
        "prompt_source",
        "creator_note",
        "extra_links",
        "gif",
        "preview_video",
        "preview_poster",
        "likes",
        "stars",
        "posted_at",
        "added_at",
        "last_checked_at",
    )
    pub_games: list[dict[str, Any]] = []
    for seq, g in active_pairs:
        row = {k: g.get(k) for k in public_fields}
        for key in ("series", "verified_grok5_mower"):
            if g.get(key) and g.get("source_channel") == "maxblade":
                row[key] = g[key]
        row["kind"] = str(row.get("kind") or "game")
        row["added_seq"] = seq
        summary_en, how_en = derive_english_fields(g)
        row["summary_en"] = summary_en
        row["how_it_was_made_en"] = how_en
        pub_games.append(row)

    (docs_dir / "en").mkdir(parents=True, exist_ok=True)
    save_json(docs_dir / "data" / "games.json", pub_games)
    (docs_dir / "styles.css").write_text(STYLES_CSS, encoding="utf-8")
    (docs_dir / "app.js").write_text(APP_JS, encoding="utf-8")
    css_ver = hashlib.sha1(STYLES_CSS.encode("utf-8")).hexdigest()[:8]
    js_ver = hashlib.sha1(APP_JS.encode("utf-8")).hexdigest()[:8]
    data_ver = hashlib.sha1((docs_dir / "data" / "games.json").read_bytes()).hexdigest()[:8]
    from scripts.episode_guides import load_episodes

    resolved_cols = collections_path if collections_path is not None else (docs_dir.parent / "data" / "collections.json")
    latest = next(load_episodes(load_collections(resolved_cols), resolved_cols), None)
    has_field = build_grok5_field.data_path(resolved_cols).is_file()
    (docs_dir / "index.html").write_text(
        _render_index_html(pub_games, repo_slug, updated_date, lang="zh-CN", css_ver=css_ver, js_ver=js_ver, data_ver=data_ver, featured_episode=latest, has_grok5_field=has_field),
        encoding="utf-8",
    )
    (docs_dir / "en" / "index.html").write_text(
        _render_index_html(pub_games, repo_slug, updated_date, lang="en", css_ver=css_ver, js_ver=js_ver, data_ver=data_ver, featured_episode=latest, has_grok5_field=has_field),
        encoding="utf-8",
    )
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")
    resolved_deep = deep_guides_path if deep_guides_path is not None else (docs_dir.parent / "data" / "deep_guides.json")
    seo_stats = build_seo_and_compliance_pages(
        pub_games,
        docs_dir,
        updated_date,
        repo_slug=repo_slug,
        deep_guides_path=resolved_deep,
        collections_path=resolved_cols,
        css_ver=css_ver,
    )
    readme_path.write_text(_render_readme(pub_games, repo_slug, updated_date), encoding="utf-8")

    return {
        "active_count": len(pub_games),
        "open_source_count": sum(1 for g in pub_games if g.get("is_open_source")),
        "method_count": sum(1 for g in pub_games if g.get("has_prompt_or_method")),
        "guide_count": seo_stats["guide_count"],
        "en_guide_count": seo_stats["en_guide_count"],
        "deep_guide_count": seo_stats["deep_guide_count"],
        "collection_count": seo_stats["collection_count"],
        "sitemap_urls": seo_stats["sitemap_urls"],
        "updated_date": updated_date,
    }
