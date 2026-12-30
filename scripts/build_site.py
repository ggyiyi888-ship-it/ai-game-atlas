from __future__ import annotations

import html
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.build_seo_pages import ADSENSE_CLIENT, CUSTOM_DOMAIN, GSC_META_CONTENT, build_seo_and_compliance_pages
from scripts.common import PROJECT_ROOT, save_json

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
.prompt-pre {
  background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
  padding: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px; white-space: pre-wrap; word-break: break-word; max-height: 200px; overflow-y: auto;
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
"""

APP_JS = r"""(function () {
  const GENRE_META = {
    '射击 FPS': { icon: '🔫', order: 1 },
    'RPG/冒险': { icon: '⚔️', order: 2 },
    '动作/平台': { icon: '🏃', order: 3 },
    '竞速/物理': { icon: '🏎️', order: 4 },
    '策略/模拟': { icon: '♟️', order: 5 },
    '益智/解谜': { icon: '🧩', order: 6 },
    '沙盒/3D 探索': { icon: '🌍', order: 7 },
    '其他': { icon: '✨', order: 8 },
  };

  const state = {
    games: [],
    query: '',
    sort: 'newest',
    viewMode: 'grouped', // 'grouped' | 'flat'
    onlyOpenSource: false,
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
    if (sc.startsWith('x_') || sc.startsWith('cc0:')) return 'X / AI 榜单';
    if (sc.startsWith('github')) return 'GitHub 开源';
    if (sc === 'show_hn') return 'Show HN';
    if (sc.startsWith('itch')) return 'itch.io';
    if (sc === 'spawn') return 'Spawn.co';
    return '其他来源';
  }

  function postButtonLabel(url) {
    const u = String(url || '').toLowerCase();
    if (u.includes('x.com/') || u.includes('twitter.com/')) return 'X 原帖';
    if (u.includes('news.ycombinator.com/')) return 'HN 讨论';
    if (u.includes('itch.io/')) return 'itch 主页';
    if (u.includes('spawn.co/')) return 'Spawn 页';
    return '原帖';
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
    allTab.appendChild(el('span', '', '🎮 全部游戏'));
    allTab.appendChild(el('span', 'cat-tab-cnt', String(state.games.length)));
    allTab.onclick = () => { state.genre = 'ALL'; state.pageLimit = 36; render(); };
    els.categoryTabs.appendChild(allTab);

    Array.from(counts.entries())
      .sort((a, b) => ((GENRE_META[a[0]] || {}).order || 99) - ((GENRE_META[b[0]] || {}).order || 99))
      .forEach(([name, cnt]) => {
        const icon = (GENRE_META[name] || {}).icon || '🎮';
        const tab = el('button', 'cat-tab' + (state.genre === name ? ' active' : ''));
        tab.appendChild(el('span', '', `${icon} ${name}`));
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
    els.sources.appendChild(el('span', 'pill-label', '来源'));
    const allS = el('button', 'pill' + (state.source === 'ALL' ? ' active' : ''), '全部来源');
    allS.onclick = () => { state.source = 'ALL'; state.pageLimit = 36; render(); };
    els.sources.appendChild(allS);
    Array.from(srcCounts.entries()).sort((a, b) => b[1] - a[1]).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.source === name ? ' active' : ''), `${name} (${cnt})`);
      b.onclick = () => { state.source = (state.source === name ? 'ALL' : name); state.pageLimit = 36; render(); };
      els.sources.appendChild(b);
    });

    els.techs.innerHTML = '';
    els.techs.appendChild(el('span', 'pill-label', '技术'));
    const allT = el('button', 'pill' + (state.tech === 'ALL' ? ' active' : ''), '全部');
    allT.onclick = () => { state.tech = 'ALL'; state.pageLimit = 36; render(); };
    els.techs.appendChild(allT);
    Array.from(techCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 10).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.tech === name ? ' active' : ''), `${name} (${cnt})`);
      b.onclick = () => { state.tech = (state.tech === name ? 'ALL' : name); state.pageLimit = 36; render(); };
      els.techs.appendChild(b);
    });
  }

  function renderTogglePills() {
    els.toggles.innerHTML = '';
    els.toggles.appendChild(el('span', 'pill-label', '精选'));
    const specs = [
      { key: 'onlyOpenSource', label: '★ 仅看开源代码', cls: 'mint' },
      { key: 'onlyMethod', label: '💡 仅看含制作方法', cls: 'amber' },
      { key: 'onlyRecent7d', label: '🆕 近 7 天新增', cls: '' },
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
    const gBtn = el('button', 'view-btn' + (state.viewMode === 'grouped' ? ' active' : ''), '📦 按分类分组');
    gBtn.onclick = () => { state.viewMode = 'grouped'; render(); };
    const fBtn = el('button', 'view-btn' + (state.viewMode === 'flat' ? ' active' : ''), '▦ 平铺网格');
    fBtn.onclick = () => { state.viewMode = 'flat'; render(); };
    els.viewModeToggle.appendChild(gBtn);
    els.viewModeToggle.appendChild(fBtn);
  }

  function filterAndSort() {
    const q = state.query.trim().toLowerCase();
    const list = state.games.filter(g => {
      if (state.onlyOpenSource && !g.is_open_source) return false;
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
          g.title, g.title_zh, g.author, g.genre, g.summary_zh, g.how_it_was_made, sourceBucket(g),
          ...(g.models || []), ...(g.tech_stack || []),
        ].join(' ').toLowerCase();
        if (!hay.includes(q)) return false;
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
    if (!p) return './assets/no-preview.svg';
    return './' + String(p).replace(/^\.?\//, '');
  }

  function openModal(g) {
    els.modalTitle.textContent = g.title_zh || g.title;
    els.modalSub.textContent = `${g.title !== g.title_zh ? g.title + ' · ' : ''}${g.author || '匿名创作者'} · ${sourceBucket(g)} · 收录于 ${g.added_at || '-'}`;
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
      img.alt = g.title_zh || g.title;
      img.onerror = () => { img.src = './assets/no-preview.svg'; };
      els.modalBody.appendChild(img);
    }

    const tags = el('div', 'tags');
    (g.models || []).forEach(m => tags.appendChild(el('span', 'tag model', m)));
    (g.tech_stack || []).forEach(t => tags.appendChild(el('span', 'tag', t)));
    if (g.genre) tags.appendChild(el('span', 'tag', g.genre));
    els.modalBody.appendChild(tags);

    const sec1 = el('div', 'modal-section');
    sec1.appendChild(el('h4', '', '作品简介'));
    sec1.appendChild(el('p', '', g.summary_zh || '暂无简介'));
    els.modalBody.appendChild(sec1);

    const sec2 = el('div', 'modal-section');
    sec2.appendChild(el('h4', '', '制作方法与学习要点'));
    sec2.appendChild(el('p', '', g.how_it_was_made || '暂无详细拆解，可点击原帖或源码查看。'));
    els.modalBody.appendChild(sec2);

    if (g.prompt_excerpt) {
      const secP = el('div', 'modal-section');
      secP.appendChild(el('h4', '', '公开提示词摘录'));
      secP.appendChild(el('pre', 'prompt-pre', g.prompt_excerpt));
      els.modalBody.appendChild(secP);
    }

    const actions = el('div', 'card-actions');
    if (g.play_url) actions.appendChild(makeLink('btn btn-primary', '▶ 在线试玩', g.play_url));
    if (g.repo_url) actions.appendChild(makeLink('btn btn-os', '</> 查看 GitHub 源码', g.repo_url));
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
        fallbackImg.alt = g.title_zh || g.title;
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
      img.alt = g.title_zh || g.title;
      img.onerror = () => { img.src = './assets/no-preview.svg'; };
      thumb.appendChild(img);
    }

    const overlay = el('div', 'badges-overlay');
    if (g.is_open_source) overlay.appendChild(el('span', 'badge badge-os', '开源源码'));
    if (g.has_prompt_or_method) overlay.appendChild(el('span', 'badge badge-method', '含制作方法'));
    thumb.appendChild(overlay);
    if (g.genre) thumb.appendChild(el('span', 'badge badge-genre', g.genre));
    card.appendChild(thumb);

    const body = el('div', 'card-body');
    const titleWrap = el('div');
    const h3 = el('h3', 'card-title', g.title_zh || g.title);
    h3.onclick = () => openModal(g);
    titleWrap.appendChild(h3);
    if (g.title && g.title_zh && g.title !== g.title_zh) {
      titleWrap.appendChild(el('div', 'card-subtitle', g.title));
    }
    body.appendChild(titleWrap);

    const tags = el('div', 'tags');
    (g.models || []).slice(0, 2).forEach(m => tags.appendChild(el('span', 'tag model', m)));
    (g.tech_stack || []).slice(0, 3).forEach(t => tags.appendChild(el('span', 'tag', t)));
    body.appendChild(tags);

    if (g.summary_zh) body.appendChild(el('p', 'summary', g.summary_zh));
    if (g.how_it_was_made) body.appendChild(el('div', 'method-box', '💡 ' + g.how_it_was_made));

    const meta = el('div', 'card-meta');
    const left = el('span', '', `${g.author || '独立开发者'} · ${sourceBucket(g)}`);
    const rightParts = [];
    if (Number(g.likes || 0) > 0) rightParts.push(`♥ ${formatNum(g.likes)}`);
    if (Number(g.stars || 0) > 0) rightParts.push(`★ ${formatNum(g.stars)}`);
    if (g.added_at) rightParts.push(g.added_at);
    meta.appendChild(left);
    meta.appendChild(el('span', '', rightParts.join(' · ')));
    body.appendChild(meta);

    const actions = el('div', 'card-actions');
    if (g.play_url) actions.appendChild(makeLink('btn btn-primary', '▶ 试玩', g.play_url));
    if (g.repo_url) actions.appendChild(makeLink('btn btn-os', '</> 源码', g.repo_url));
    const detailBtn = el('button', 'btn', '拆解');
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
    Array.from(groups.entries())
      .sort((a, b) => ((GENRE_META[a[0]] || {}).order || 99) - ((GENRE_META[b[0]] || {}).order || 99))
      .forEach(([genreName, items]) => {
        const sec = el('section', 'cat-section');
        const head = el('div', 'cat-section-head');
        const icon = (GENRE_META[genreName] || {}).icon || '🎮';
        const title = el('h2', 'cat-section-title');
        title.appendChild(el('span', '', `${icon} ${genreName}`));
        title.appendChild(el('span', 'cat-section-cnt', `共 ${items.length} 款`));
        head.appendChild(title);

        if (items.length > 6) {
          const moreBtn = el('button', 'cat-more-btn', `查看该分类全部 ${items.length} 款 →`);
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
        items.slice(0, 6).forEach(g => grid.appendChild(renderCard(g)));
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
    const useGrouped = (state.viewMode === 'grouped' && state.genre === 'ALL' && !state.query.trim());
    els.resultCount.textContent = useGrouped
      ? `共 ${list.length} 款游戏，已按玩法分类展示（每类先展前 6 款）`
      : `当前显示 ${Math.min(list.length, state.pageLimit)} / ${list.length} 款游戏（库内总计 ${state.games.length} 款）`;

    const hasFilter = Boolean(state.query || state.onlyOpenSource || state.onlyMethod || state.onlyRecent7d || state.genre !== 'ALL' || state.source !== 'ALL' || state.tech !== 'ALL');
    els.clearBtn.style.display = hasFilter ? '' : 'none';

    els.gridWrap.innerHTML = '';
    els.loadMoreWrap.innerHTML = '';
    if (!list.length) {
      els.gridWrap.appendChild(el('div', 'empty-state', '没有匹配的游戏，试试清空筛选条件或换个关键词。'));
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
      const btn = el('button', 'load-more-btn', `加载更多（剩余 ${list.length - state.pageLimit} 款）`);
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

  if (Array.isArray(window.__ATLAS_DATA__)) {
    hydrate(window.__ATLAS_DATA__);
  }
  fetch('./data/games.json')
    .then(r => r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status)))
    .then(data => hydrate(data))
    .catch(() => {
      if (!state.games.length) {
        els.gridWrap.innerHTML = '';
        els.gridWrap.appendChild(el('div', 'empty-state', '未能加载 ./data/games.json，请通过本地服务器或 GitHub Pages 打开。'));
      }
    });
})();
"""


def _sanitize_md(text: str) -> str:
    clean = html.escape(str(text or "").replace("\n", " ").strip())
    return clean.replace("|", "\\|")


def _render_index_html(games: list[dict[str, Any]], repo_slug: str, updated_date: str) -> str:
    repo_url = f"https://github.com/{repo_slug}" if repo_slug else "https://github.com"
    submit_url = f"{repo_url}/issues/new" if repo_slug else "https://github.com"
    # Escape closing script tag for safe inline JSON hydration
    inline_json = json.dumps(games, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>AI Game Atlas · AI 代码游戏灵感与学习库</title>
  <meta name="description" content="每日自动收集可玩 AI 代码游戏，聚焦 GitHub 开源源码与制作方法拆解。最近更新 {html.escape(updated_date)}。">
  <meta name="google-site-verification" content="{html.escape(GSC_META_CONTENT)}">
  <meta name="google-adsense-account" content="{ADSENSE_CLIENT}">
  <link rel="canonical" href="https://{html.escape(CUSTOM_DOMAIN)}/">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
  <link rel="stylesheet" href="./styles.css">
</head>
<body>
  <header class="topbar">
    <div class="wrap topbar-inner">
      <div class="brand">
        <span class="brand-dot"></span>
        <span>AI Game Atlas</span>
        <span class="brand-sub">AI 代码游戏灵感与学习库</span>
      </div>
      <nav class="nav-links">
        <a class="nav-btn" href="./guides/index.html">源码拆解专栏</a>
        <a class="nav-btn" href="./about.html">关于我们</a>
        <a class="nav-btn" href="{html.escape(repo_url)}" target="_blank" rel="noopener noreferrer">GitHub 仓库 ↗</a>
        <a class="nav-btn" href="{html.escape(submit_url)}" target="_blank" rel="noopener noreferrer">投稿 / 移除申请</a>
      </nav>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <h1>每天发现用 AI 写代码做出的可玩游戏</h1>
      <p>跨模型收集浏览器直接可玩的 AI 代码游戏，重点沉淀 <strong>GitHub 开源源码</strong>、<strong>技术栈拆解</strong>与<strong>制作方法/提示词要点</strong>，边玩边学怎么做游戏。</p>
      <div class="stats-grid">
        <div class="stat-pill"><span class="stat-val accent" id="statTotal">{len(games)}</span><span class="stat-lbl">款可玩游戏</span></div>
        <div class="stat-pill"><span class="stat-val mint" id="statOS">{sum(1 for g in games if g.get('is_open_source'))}</span><span class="stat-lbl">个开源源码</span></div>
        <div class="stat-pill"><span class="stat-val amber" id="statMethod">{sum(1 for g in games if g.get('has_prompt_or_method'))}</span><span class="stat-lbl">篇做法拆解</span></div>
        <div class="stat-pill"><span class="stat-val" id="statUpdated">{html.escape(updated_date)}</span><span class="stat-lbl">最近更新</span></div>
      </div>
    </section>

    <nav id="categoryTabs" class="cat-tabs" aria-label="游戏玩法分类"></nav>

    <section class="controls" aria-label="筛选与检索">
      <div class="controls-row">
        <input id="searchInput" class="search-input" type="search" placeholder="搜索游戏名、作者、Three.js / WebGL、来源平台、制作方法关键词...">
        <select id="sortSelect" class="sort-select" aria-label="排序方式">
          <option value="newest">按最新收录排序</option>
          <option value="likes">按热度点赞排序</option>
          <option value="opensource">优先显示开源代码</option>
        </select>
      </div>
      <div id="togglePills" class="pill-group"></div>
      <div id="sourcePills" class="pill-group"></div>
      <div id="techPills" class="pill-group"></div>
    </section>

    <div class="result-meta">
      <span id="resultCount">加载中...</span>
      <div class="result-right">
        <button id="clearFiltersBtn" class="clear-btn" style="display:none">清空全部筛选</button>
        <div id="viewModeToggle" class="view-toggle" aria-label="切换展示方式"></div>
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
        <button id="modalClose" class="modal-close" aria-label="关闭">×</button>
      </div>
      <div id="modalBody" class="modal-body"></div>
    </div>
  </div>

  <footer>
    <div class="wrap footer-inner">
      <div>所有游戏与创意版权均归原作者所有；本站仅做学习索引与短时预览，不托管游戏本体。</div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;">
        <a href="./guides/index.html">源码拆解专栏</a>
        <a href="./about.html">关于我们</a>
        <a href="./privacy.html">隐私政策</a>
        <a href="./disclaimer.html">免责声明</a>
        <a href="{html.escape(submit_url)}" target="_blank" rel="noopener noreferrer">GitHub Issues</a>
      </div>
    </div>
  </footer>

  <script>window.__ATLAS_DATA__ = {inline_json};</script>
  <script src="./app.js"></script>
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
) -> dict[str, Any]:
    active = [g for g in games if g.get("status", "active") == "active"]
    active.sort(key=lambda g: (str(g.get("added_at") or ""), int(g.get("likes") or 0)), reverse=True)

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
        "summary_zh",
        "how_it_was_made",
        "has_prompt_or_method",
        "prompt_excerpt",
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
    pub_games = [{k: g.get(k) for k in public_fields} for g in active]

    save_json(docs_dir / "data" / "games.json", pub_games)
    (docs_dir / "styles.css").write_text(STYLES_CSS, encoding="utf-8")
    (docs_dir / "app.js").write_text(APP_JS, encoding="utf-8")
    (docs_dir / "index.html").write_text(_render_index_html(pub_games, repo_slug, updated_date), encoding="utf-8")
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")
    seo_stats = build_seo_and_compliance_pages(pub_games, docs_dir, updated_date, repo_slug=repo_slug)
    readme_path.write_text(_render_readme(pub_games, repo_slug, updated_date), encoding="utf-8")

    return {
        "active_count": len(pub_games),
        "open_source_count": sum(1 for g in pub_games if g.get("is_open_source")),
        "method_count": sum(1 for g in pub_games if g.get("has_prompt_or_method")),
        "guide_count": seo_stats["guide_count"],
        "updated_date": updated_date,
    }
