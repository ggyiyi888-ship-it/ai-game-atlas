(function () {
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
