(function () {
  const state = {
    games: [],
    query: '',
    sort: 'newest',
    onlyOpenSource: false,
    onlyMethod: false,
    onlyRecent7d: false,
    genre: 'ALL',
    tech: 'ALL',
  };

  const els = {
    search: document.getElementById('searchInput'),
    sort: document.getElementById('sortSelect'),
    toggles: document.getElementById('togglePills'),
    genres: document.getElementById('genrePills'),
    techs: document.getElementById('techPills'),
    grid: document.getElementById('gamesGrid'),
    resultCount: document.getElementById('resultCount'),
    clearBtn: document.getElementById('clearFiltersBtn'),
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

  function buildFilterPills() {
    const genreCounts = new Map();
    const techCounts = new Map();
    state.games.forEach(g => {
      const gr = g.genre || '其他';
      genreCounts.set(gr, (genreCounts.get(gr) || 0) + 1);
      [...(g.models || []), ...(g.tech_stack || [])].forEach(t => {
        if (!t) return;
        const norm = t.startsWith('Claude') ? 'Claude' : (t.startsWith('GPT') ? 'GPT' : t);
        techCounts.set(norm, (techCounts.get(norm) || 0) + 1);
      });
    });

    els.genres.innerHTML = '';
    els.genres.appendChild(el('span', 'pill-label', '玩法'));
    const allG = el('button', 'pill' + (state.genre === 'ALL' ? ' active' : ''), `全部 (${state.games.length})`);
    allG.onclick = () => { state.genre = 'ALL'; render(); };
    els.genres.appendChild(allG);
    Array.from(genreCounts.entries()).sort((a, b) => b[1] - a[1]).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.genre === name ? ' active' : ''), `${name} (${cnt})`);
      b.onclick = () => { state.genre = (state.genre === name ? 'ALL' : name); render(); };
      els.genres.appendChild(b);
    });

    els.techs.innerHTML = '';
    els.techs.appendChild(el('span', 'pill-label', '技术'));
    const allT = el('button', 'pill' + (state.tech === 'ALL' ? ' active' : ''), '全部');
    allT.onclick = () => { state.tech = 'ALL'; render(); };
    els.techs.appendChild(allT);
    Array.from(techCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 10).forEach(([name, cnt]) => {
      const b = el('button', 'pill' + (state.tech === name ? ' active' : ''), `${name} (${cnt})`);
      b.onclick = () => { state.tech = (state.tech === name ? 'ALL' : name); render(); };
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
      b.onclick = () => { state[s.key] = !state[s.key]; render(); };
      els.toggles.appendChild(b);
    });
  }

  function filterAndSort() {
    const q = state.query.trim().toLowerCase();
    const list = state.games.filter(g => {
      if (state.onlyOpenSource && !g.is_open_source) return false;
      if (state.onlyMethod && !g.has_prompt_or_method) return false;
      if (state.onlyRecent7d && !isWithinDays(g.added_at, 7)) return false;
      if (state.genre !== 'ALL' && (g.genre || '其他') !== state.genre) return false;
      if (state.tech !== 'ALL') {
        const allTags = [...(g.models || []), ...(g.tech_stack || [])].map(t =>
          t.startsWith('Claude') ? 'Claude' : (t.startsWith('GPT') ? 'GPT' : t)
        );
        if (!allTags.includes(state.tech)) return false;
      }
      if (q) {
        const hay = [
          g.title, g.title_zh, g.author, g.genre, g.summary_zh, g.how_it_was_made,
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
      return Number(b.likes || 0) - Number(a.likes || 0);
    });
    return list;
  }

  function openModal(g) {
    els.modalTitle.textContent = g.title_zh || g.title;
    els.modalSub.textContent = `${g.title !== g.title_zh ? g.title + ' · ' : ''}${g.author || '匿名创作者'} · 收录于 ${g.added_at || '-'}`;
    els.modalBody.innerHTML = '';

    const img = el('img', 'modal-preview');
    img.src = g.gif ? './' + g.gif.replace(/^\.?\//, '') : './assets/no-preview.svg';
    img.alt = g.title_zh || g.title;
    img.onerror = () => { img.src = './assets/no-preview.svg'; };
    els.modalBody.appendChild(img);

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
    if (g.post_url) actions.appendChild(makeLink('btn', 'X 查看原帖讨论', g.post_url));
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

    const img = el('img');
    img.loading = 'lazy';
    img.src = g.gif ? './' + g.gif.replace(/^\.?\//, '') : './assets/no-preview.svg';
    img.alt = g.title_zh || g.title;
    img.onerror = () => { img.src = './assets/no-preview.svg'; };
    thumb.appendChild(img);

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
    const left = el('span', '', g.author || '独立开发者');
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
    if (g.post_url) actions.appendChild(makeLink('btn', 'X 原帖', g.post_url));
    body.appendChild(actions);

    card.appendChild(body);
    return card;
  }

  function render() {
    renderTogglePills();
    buildFilterPills();
    const list = filterAndSort();
    els.resultCount.textContent = `当前显示 ${list.length} / ${state.games.length} 款游戏`;
    const hasFilter = Boolean(state.query || state.onlyOpenSource || state.onlyMethod || state.onlyRecent7d || state.genre !== 'ALL' || state.tech !== 'ALL');
    els.clearBtn.style.display = hasFilter ? '' : 'none';

    els.grid.innerHTML = '';
    if (!list.length) {
      els.grid.appendChild(el('div', 'empty-state', '没有匹配的游戏，试试清空筛选条件或换个关键词。'));
      return;
    }
    const frag = document.createDocumentFragment();
    list.forEach(g => frag.appendChild(renderCard(g)));
    els.grid.appendChild(frag);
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

  els.search.addEventListener('input', e => { state.query = e.target.value; render(); });
  els.sort.addEventListener('change', e => { state.sort = e.target.value; render(); });
  els.clearBtn.addEventListener('click', () => {
    state.query = '';
    state.onlyOpenSource = false;
    state.onlyMethod = false;
    state.onlyRecent7d = false;
    state.genre = 'ALL';
    state.tech = 'ALL';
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
        els.grid.innerHTML = '';
        els.grid.appendChild(el('div', 'empty-state', '未能加载 ./data/games.json，请通过本地服务器或 GitHub Pages 打开。'));
      }
    });
})();
