(function () {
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
