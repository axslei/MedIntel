/* ============================================================
   MedIntel — Main App Logic (js/app.js)
   ============================================================ */

// ── STATE ───────────────────────────────────────────────────
let state = {
  currentServiceId: null,
  currentServiceName: null,
  currentCategory: null,
  searchResults: [],
  allClinics: [],
  matrixMode: 'single',
  matrixVisible: false,
  freshness: 'all',
};

let suggestTimer = null;

// ── INIT ────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadStatsBar();
  setupSearch();
  setupDropzone();
});

// ── TOAST ───────────────────────────────────────────────────
function showToast(msg, ms = 3000) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => { el.hidden = true; }, ms);
}

// ── VIEW SWITCHING ───────────────────────────────────────────
function showView(name) {
  ['results', 'dashboard', 'clinics', 'admin'].forEach(v => {
    const el = document.getElementById(`view-${v}`);
    if (el) el.hidden = (v !== name);
  });

  if (name === 'dashboard') loadDashboard();
  if (name === 'clinics')   loadClinics();
  if (name === 'admin')     loadUnmatched();
}

// ── STATS BAR ────────────────────────────────────────────────
async function loadStatsBar() {
  try {
    const d = await MedAPI.coverage();
    animateNum('stat-prices-num', d.total_prices);
    animateNum('stat-clinics-num', d.clinics);
    setText('stat-match-num', d.match_rate_pct + '%');
    animateNum('stat-cities-num', d.cities);
  } catch {}
}

function animateNum(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const start = 0;
  const dur = 1200;
  const t0 = performance.now();
  const tick = (now) => {
    const frac = Math.min((now - t0) / dur, 1);
    const eased = 1 - Math.pow(1 - frac, 3);
    el.textContent = Math.round(start + (target - start) * eased).toLocaleString('ru');
    if (frac < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}

// ── SEARCH ──────────────────────────────────────────────────
function setupSearch() {
  const input = document.getElementById('search-input');
  const btn   = document.getElementById('search-btn');
  const sugg  = document.getElementById('suggestions');

  input.addEventListener('input', () => {
    clearTimeout(suggestTimer);
    const q = input.value.trim();
    if (q.length < 2) { sugg.hidden = true; return; }
    suggestTimer = setTimeout(() => loadSuggestions(q), 220);
  });

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { sugg.hidden = true; runSearch(); }
    if (e.key === 'Escape') sugg.hidden = true;
  });

  btn.addEventListener('click', () => { sugg.hidden = true; runSearch(); });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('#search-box') && !e.target.closest('#suggestions')) {
      sugg.hidden = true;
    }
  });
}

async function loadSuggestions(q) {
  try {
    const items = await MedAPI.suggest(q);
    const sugg  = document.getElementById('suggestions');
    if (!items.length) { sugg.hidden = true; return; }

    sugg.innerHTML = items.map(it => `
      <div class="suggestion-item" onclick="selectSuggestion('${it.id}', '${escHtml(it.name_ru)}', '${escHtml(it.category || '')}')">
        <span class="suggestion-item__name">${highlight(it.name_ru, q)}</span>
        ${it.category ? `<span class="suggestion-item__cat">${it.category}</span>` : ''}
        <span class="suggestion-item__score">↔ ${Math.round(it.score)}%</span>
      </div>
    `).join('');
    sugg.hidden = false;
  } catch {}
}

function selectSuggestion(id, name, category) {
  document.getElementById('search-input').value = name;
  document.getElementById('suggestions').hidden = true;
  state.currentServiceId = id;
  state.currentServiceName = name;
  state.currentCategory = category;
  runSearch(id);
}

function quickSearch(q) {
  document.getElementById('search-input').value = q;
  document.getElementById('suggestions').hidden = true;
  runSearch();
}

async function runSearch(forceId = null) {
  const q = document.getElementById('search-input').value.trim();
  if (!q && !forceId) return;

  const sort   = document.getElementById('sort-select').value;
  const city   = document.getElementById('city-select').value;
  const minP   = document.getElementById('min-price').value;
  const maxP   = document.getElementById('max-price').value;
  const params = { sort_by: sort, freshness: state.freshness, limit: 50 };
  if (city)   params.city      = city;
  if (minP)   params.min_price = minP;
  if (maxP)   params.max_price = maxP;

  if (forceId) {
    params.service_id = forceId;
  } else {
    params.q = q;
  }

  showView('results');
  document.getElementById('results-grid').innerHTML = skeletonCards(4);

  try {
    const data = await MedAPI.search(params);
    state.searchResults = data.results || [];
    state.currentServiceId = data.service?.id || state.currentServiceId;
    state.currentServiceName = data.service?.name_ru || q;
    state.currentCategory = data.service?.category || state.currentCategory;
    renderResults(data);
    loadHistoryPanel(state.currentServiceId);
  } catch (e) {
    document.getElementById('results-grid').innerHTML = `<div class="loading">Ошибка: ${e.message}</div>`;
  }
}

function applySortFilter() {
  if (state.currentServiceId) runSearch(state.currentServiceId);
}

// ── FRESHNESS TOGGLE ─────────────────────────────────────────
function setFreshness(val) {
  state.freshness = val;
  ['all', 'recent', 'fresh'].forEach(f => {
    const btn = document.getElementById(`fresh-${f}`);
    if (btn) btn.classList.toggle('active', f === val);
  });
  if (state.currentServiceId) runSearch(state.currentServiceId);
}

// ── RENDER RESULTS ──────────────────────────────────────────
function renderResults(data) {
  const { service, results, stats } = data;
  const svcName = service?.name_ru || state.currentServiceName || '—';

  setText('results-title', svcName);
  setText('results-sub', `Найдено ${results.length} клиник${stats?.city ? ` в ${stats.city}` : ''}`);

  // Savings banner
  if (stats && stats.savings_vs_median > 0) {
    const banner = document.getElementById('savings-banner');
    setText('savings-amount', `Экономия ${Math.round(stats.savings_vs_median).toLocaleString('ru')} ₸`);
    setText('savings-desc', `vs медианной цены рынка (${Math.round(stats.median || 0).toLocaleString('ru')} ₸). Самая выгодная клиника уже отмечена ниже.`);
    banner.hidden = false;
  } else {
    document.getElementById('savings-banner').hidden = true;
  }

  // City filter options
  const cities = [...new Set(results.map(r => r.city).filter(Boolean))];
  const citySelect = document.getElementById('city-select');
  const currentCity = citySelect.value;
  citySelect.innerHTML = '<option value="">Все города</option>' +
    cities.map(c => `<option value="${c}" ${c === currentCity ? 'selected' : ''}>${c}</option>`).join('');

  // Matrix button
  const btnMatrix = document.getElementById('btn-compare-matrix');
  if (results.length > 1) { btnMatrix.hidden = false; } else { btnMatrix.hidden = true; }

  // Cards
  const grid = document.getElementById('results-grid');
  if (!results.length) {
    grid.innerHTML = '<div class="loading">По этому запросу ничего не найдено. Попробуйте другой запрос.</div>';
    return;
  }

  const prices = results.map(r => r.price_kzt).filter(Boolean);
  const minP   = prices.length ? Math.min(...prices) : 0;
  const maxP   = prices.length ? Math.max(...prices) : 0;

  grid.innerHTML = results.map(r => renderCard(r, minP, maxP)).join('');
}

function renderCard(r, minP, maxP) {
  const isCheapest = r.price_kzt === minP;
  const delta = minP > 0 ? r.price_kzt - minP : 0;
  const deltaPct = minP > 0 ? ((delta / minP) * 100).toFixed(1) : 0;
  const freshCls = r.freshness === 'fresh' ? 'badge--fresh' : r.freshness === 'recent' ? 'badge--recent' : 'badge--stale';
  const freshLabel = r.freshness === 'fresh' ? '🟢 Актуально' : r.freshness === 'recent' ? '🟡 Недавно' : '🔴 Устарело';

  return `
    <div class="result-card ${isCheapest ? 'result-card--cheapest' : ''}"
         onclick="openClinicDetail('${r.clinic_id}')">
      <div class="result-card__top">
        <div>
          <div class="result-card__clinic">${escHtml(r.clinic_name)}</div>
          <div class="result-card__city">${escHtml(r.city || '')}${r.address ? ' · ' + escHtml(r.address) : ''}</div>
        </div>
        <div class="result-card__price">${r.price_kzt ? r.price_kzt.toLocaleString('ru') + ' ₸' : '—'}</div>
      </div>
      <div class="result-card__badges">
        ${isCheapest ? '<span class="badge badge--cheapest">🏆 Лучшая цена</span>' : ''}
        <span class="badge ${freshCls}">${freshLabel}</span>
        ${r.match_score ? `<span class="badge badge--match">↔ ${Math.round(r.match_score)}% match</span>` : ''}
        ${r.source_type ? `<span class="badge badge--source">${r.source_type === 'web' ? '🌐 web' : '📄 doc'}</span>` : ''}
      </div>
      <div class="result-card__footer">
        <span class="result-card__delta ${delta === 0 ? 'result-card__delta--zero' : 'result-card__delta--positive'}">
          ${delta === 0 ? 'Минимум на рынке' : `+${Math.round(delta).toLocaleString('ru')} ₸ (+${deltaPct}%) vs мин`}
        </span>
        <span>${r.parsed_at ? new Date(r.parsed_at).toLocaleDateString('ru') : ''}</span>
      </div>
    </div>
  `;
}

// ── PRICE DIFF MATRIX ────────────────────────────────────────
function openMatrix() {
  const panel = document.getElementById('matrix-panel');
  panel.hidden = false;
  state.matrixVisible = true;
  panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  if (state.currentServiceId) loadSingleMatrix(state.currentServiceId);
}

function closeMatrix() {
  document.getElementById('matrix-panel').hidden = true;
  state.matrixVisible = false;
}

function switchMatrixTab(tab) {
  state.matrixMode = tab;
  document.getElementById('tab-single').classList.toggle('active', tab === 'single');
  document.getElementById('tab-category').classList.toggle('active', tab === 'category');
  document.getElementById('matrix-single').hidden   = (tab !== 'single');
  document.getElementById('matrix-category').hidden = (tab !== 'category');

  if (tab === 'single' && state.currentServiceId) loadSingleMatrix(state.currentServiceId);
  if (tab === 'category' && state.currentCategory) {
    document.getElementById('matrix-category-input').value = state.currentCategory;
    loadCategoryMatrix();
  }
}

async function loadSingleMatrix(serviceId) {
  const thead = document.getElementById('single-thead');
  const tbody = document.getElementById('single-tbody');
  thead.innerHTML = '<tr><th>Клиника</th><th>Город</th><th>Цена ₸</th><th>Δ vs мин</th><th>Δ%</th><th>vs медиана</th><th>Обновлено</th></tr>';
  tbody.innerHTML = '<tr><td colspan="7" class="loading">Загрузка...</td></tr>';

  try {
    const data = await MedAPI.compareService(serviceId);
    const clinics = data.clinics || [];
    const stats   = data.stats   || {};

    setText('matrix-title', `Price Diff Matrix — ${data.service?.name_ru || ''}`);

    if (!clinics.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="loading">Нет данных</td></tr>';
      return;
    }

    tbody.innerHTML = clinics.map(c => `
      <tr>
        <td>${escHtml(c.clinic_name)}</td>
        <td style="color:var(--text-muted);font-size:.82rem">${escHtml(c.city || '')}</td>
        <td class="cell-price ${c.is_cheapest ? 'cell-price--min' : c.is_most_expensive ? 'cell-price--max' : ''}">
          ${c.price_kzt ? c.price_kzt.toLocaleString('ru') + ' ₸' : '—'}
          ${c.is_cheapest ? ' 🏆' : ''}
        </td>
        <td class="cell-delta ${c.delta_vs_min === 0 ? 'cell-delta--zero' : 'cell-delta--pos'}">
          ${c.delta_vs_min === 0 ? '— мин' : '+' + Math.round(c.delta_vs_min).toLocaleString('ru') + ' ₸'}
        </td>
        <td class="cell-delta ${c.delta_pct_vs_min === 0 ? 'cell-delta--zero' : 'cell-delta--pos'}">
          ${c.delta_pct_vs_min === 0 ? '0%' : '+' + c.delta_pct_vs_min + '%'}
        </td>
        <td style="font-size:.82rem;color:${c.delta_vs_median < 0 ? 'var(--green)' : 'var(--red)'}">
          ${c.delta_vs_median >= 0 ? '+' : ''}${Math.round(c.delta_vs_median).toLocaleString('ru')} ₸
        </td>
        <td style="color:var(--text-muted);font-size:.78rem">
          ${c.parsed_at ? new Date(c.parsed_at).toLocaleDateString('ru') : '—'}
        </td>
      </tr>
    `).join('');

    // Spread summary row
    if (stats.spread_kzt) {
      tbody.innerHTML += `
        <tr style="background:rgba(245,158,11,0.05)">
          <td colspan="2" style="color:var(--text-muted);font-size:.82rem;font-weight:600">РАЗБРОС (SPREAD)</td>
          <td colspan="2"><span class="spread-badge">${Math.round(stats.spread_kzt).toLocaleString('ru')} ₸</span></td>
          <td><span class="spread-badge">${stats.spread_pct}%</span></td>
          <td colspan="2" style="color:var(--text-muted);font-size:.78rem">
            Экономия ${Math.round(stats.savings_vs_median || 0).toLocaleString('ru')} ₸ vs медиана
          </td>
        </tr>
      `;
    }
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" class="loading">Ошибка: ${e.message}</td></tr>`;
  }
}

async function loadCategoryMatrix() {
  const category = document.getElementById('matrix-category-input').value.trim();
  if (!category) return;

  const thead = document.getElementById('category-thead');
  const tbody = document.getElementById('category-tbody');
  thead.innerHTML = '';
  tbody.innerHTML = '<tr><td class="loading">Загрузка матрицы...</td></tr>';

  try {
    const data = await MedAPI.compareMatrix(category, 20);
    const clinics = data.clinics || [];
    const rows    = data.rows    || [];

    if (!rows.length) {
      tbody.innerHTML = '<tr><td class="loading">Нет данных для этой категории</td></tr>';
      return;
    }

    // Build header: Услуга | each clinic
    thead.innerHTML = `<tr>
      <th>Услуга</th>
      ${clinics.map(c => `<th class="clinic-col">${escHtml(c.name.replace(/клиника/i, '').trim())}</th>`).join('')}
      <th>Min</th>
      <th>Spread</th>
    </tr>`;

    // Find global min/max per column for coloring
    tbody.innerHTML = rows.map(row => {
      const cellPrices = Object.values(row.cells).filter(Boolean);
      const rowMin = cellPrices.length ? Math.min(...cellPrices) : null;
      const rowMax = cellPrices.length ? Math.max(...cellPrices) : null;

      const cells = clinics.map(c => {
        const price = row.cells[c.clinic_id];
        if (!price) return `<td class="cell-price cell-price--null" style="text-align:center">—</td>`;
        const isMin = price === rowMin;
        const isMax = price === rowMax;
        return `<td class="cell-price ${isMin ? 'cell-price--min' : isMax ? 'cell-price--max' : ''}"
                    style="text-align:center">${Math.round(price).toLocaleString('ru')}</td>`;
      }).join('');

      return `<tr>
        <td>
          <div class="svc-name" title="${escHtml(row.service_name)}">${escHtml(row.service_name)}</div>
          <div class="svc-cat">${escHtml(row.category || '')}</div>
        </td>
        ${cells}
        <td class="cell-price cell-price--min">${row.row_stats.min ? Math.round(row.row_stats.min).toLocaleString('ru') : '—'}</td>
        <td><span class="spread-badge">${row.row_stats.spread_kzt ? Math.round(row.row_stats.spread_kzt).toLocaleString('ru') + ' ₸' : '—'}</span></td>
      </tr>`;
    }).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td class="loading">Ошибка: ${e.message}</td></tr>`;
  }
}

// ── HISTORY PANEL ───────────────────────────────────────────
async function loadHistoryPanel(serviceId) {
  if (!serviceId) return;
  const panel = document.getElementById('history-panel');
  const chart = document.getElementById('history-chart');
  chart.innerHTML = '<div class="loading">Загрузка истории...</div>';
  panel.hidden = false;

  try {
    const data = await MedAPI.priceHistory(serviceId);
    setText('history-title', `История цен — ${data.service?.name_ru || ''}`);
    const clinics = (data.clinics || []).filter(c => c.points && c.points.length >= 2);

    if (!clinics.length) { panel.hidden = true; return; }

    // ── Text timeline rows ──
    chart.innerHTML = clinics.map(c => {
      const trend    = c.trend || 'flat';
      const trendCls = trend === 'up' ? 'trend-up' : trend === 'down' ? 'trend-down' : 'trend-flat';
      const trendIcon = trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→';
      const trendLabel = c.change_pct ? `${trendIcon} ${Math.abs(c.change_pct)}%` : trendIcon;

      const pts = c.points.map((p, i) => `
        <div class="hist-point">
          <span class="hist-point__year">${p.year}</span>
          <span class="hist-point__price">${Math.round(p.price_kzt).toLocaleString('ru')} ₸</span>
        </div>
        ${i < c.points.length - 1 ? '<span class="hist-arrow">→</span>' : ''}
      `).join('');

      return `
        <div class="history-clinic">
          <div class="history-clinic__name">${escHtml(c.clinic_name)}</div>
          <div class="history-timeline">${pts}</div>
          <div class="history-clinic__trend ${trendCls}">${trendLabel}</div>
        </div>
      `;
    }).join('');

    // ── SVG line chart ──
    drawHistorySVG(clinics, data.years_available || []);

  } catch { panel.hidden = true; }
}

function drawHistorySVG(clinics, years) {
  const svg = document.getElementById('history-svg');
  if (!svg || !years.length || !clinics.length) return;

  const W = 800, H = 200, PL = 60, PR = 20, PT = 20, PB = 40;
  const chartW = W - PL - PR;
  const chartH = H - PT - PB;

  const allPrices = clinics.flatMap(c => c.points.map(p => p.price_kzt));
  const minVal = Math.min(...allPrices);
  const maxVal = Math.max(...allPrices);
  const yRange = maxVal - minVal || 1;

  const xScale = (year) => PL + (years.indexOf(year) / Math.max(years.length - 1, 1)) * chartW;
  const yScale = (price) => PT + chartH - ((price - minVal) / yRange) * chartH;

  const COLORS = ['#2563eb', '#059669', '#d97706', '#7c3aed', '#dc2626', '#0891b2', '#ea580c', '#db2777'];

  let svgContent = '';

  // Grid lines
  [0, 0.25, 0.5, 0.75, 1].forEach(t => {
    const y = PT + chartH * (1 - t);
    const val = Math.round(minVal + yRange * t);
    svgContent += `<line x1="${PL}" y1="${y}" x2="${W - PR}" y2="${y}" stroke="#e2e8f0" stroke-width="1"/>`;
    svgContent += `<text x="${PL - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="#64748b">${val.toLocaleString('ru')}</text>`;
  });

  // Year labels
  years.forEach(yr => {
    const x = xScale(yr);
    svgContent += `<text x="${x}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#64748b">${yr}</text>`;
    svgContent += `<line x1="${x}" y1="${PT}" x2="${x}" y2="${PT + chartH}" stroke="#e2e8f0" stroke-dasharray="2 2" stroke-width="1"/>`;
  });

  // Clinic lines
  clinics.forEach((c, ci) => {
    const color = COLORS[ci % COLORS.length];
    const pts = c.points.filter(p => years.includes(p.year));
    if (pts.length < 2) return;

    const pathD = pts.map((p, i) => {
      const x = xScale(p.year);
      const y = yScale(p.price_kzt);
      return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
    }).join(' ');

    svgContent += `<path d="${pathD}" fill="none" stroke="${color}" stroke-width="2.5" stroke-linejoin="round" opacity="0.9"/>`;

    // Dots
    pts.forEach(p => {
      const x = xScale(p.year);
      const y = yScale(p.price_kzt);
      svgContent += `<circle cx="${x}" cy="${y}" r="4" fill="${color}" stroke="#ffffff" stroke-width="2"/>`;
      svgContent += `<text x="${x}" y="${y - 10}" text-anchor="middle" font-size="10" fill="${color}">${Math.round(p.price_kzt).toLocaleString('ru')}</text>`;
    });

    // Legend
    const ly = PT + ci * 18;
    svgContent += `<circle cx="${PL + 10}" cy="${ly + 6}" r="4" fill="${color}"/>`;
    svgContent += `<text x="${PL + 20}" y="${ly + 10}" font-size="10" fill="#475569">${escHtml(c.clinic_name.substring(0, 14))}</text>`;
  });

  svg.innerHTML = svgContent;
  svg.hidden = false;
}

// ── DASHBOARD ────────────────────────────────────────────────
async function loadDashboard() {
  try {
    const d = await MedAPI.coverage();

    animateNum('dash-prices-num', d.total_prices);
    setText('dash-match-num', d.match_rate_pct + '%');
    animateNum('dash-unmatched-num', d.unmatched_pending || 0);
    setText('dash-sources-num', `${d.sources?.document || 0} + ${d.sources?.web || 0}`);

    // Categories bar chart
    const cats = d.categories || {};
    const catMax = Math.max(...Object.values(cats));
    document.getElementById('bar-chart-categories').innerHTML = Object.entries(cats)
      .sort(([,a],[,b]) => b - a)
      .slice(0, 8)
      .map(([k,v]) => `
        <div class="bar-row">
          <span class="bar-row__label">${escHtml(k)}</span>
          <div class="bar-row__track"><div class="bar-row__fill" style="width:${(v/catMax*100).toFixed(1)}%"></div></div>
          <span class="bar-row__count">${v}</span>
        </div>`).join('');

    // Cities bar chart
    const cities = d.city_breakdown || {};
    const cityMax = Math.max(...Object.values(cities));
    document.getElementById('bar-chart-cities').innerHTML = Object.entries(cities)
      .sort(([,a],[,b]) => b - a)
      .map(([k,v]) => `
        <div class="bar-row">
          <span class="bar-row__label">${escHtml(k)}</span>
          <div class="bar-row__track"><div class="bar-row__fill" style="width:${(v/cityMax*100).toFixed(1)}%"></div></div>
          <span class="bar-row__count">${v}</span>
        </div>`).join('');

    // Ingest log
    document.getElementById('ingest-log-table').innerHTML = (d.recent_ingest || []).map(log => `
      <div class="ingest-row">
        <div class="ingest-row__status ingest-row__status--${log.status === 'ok' ? 'ok' : 'error'}"></div>
        <div class="ingest-row__source">${escHtml(log.source || '—')}</div>
        ${log.records_added ? `<div class="ingest-row__added">+${log.records_added} записей</div>` : ''}
        <div class="ingest-row__time">${log.started_at ? new Date(log.started_at).toLocaleString('ru') : ''}</div>
      </div>`).join('') || '<div class="loading">Нет данных об импорте</div>';

  } catch (e) {
    showToast('Ошибка загрузки дашборда: ' + e.message);
  }
}

// ── CLINICS LIST ─────────────────────────────────────────────
async function loadClinics() {
  document.getElementById('clinics-grid').innerHTML = skeletonCards(6, 'clinics-grid');
  document.getElementById('clinic-detail').hidden = true;
  document.getElementById('clinics-grid').hidden = false;

  try {
    const clinics = await MedAPI.clinics();
    state.allClinics = clinics;

    const cities = [...new Set(clinics.map(c => c.city).filter(Boolean))];
    const sel = document.getElementById('clinic-city-filter');
    sel.innerHTML = '<option value="">Все города</option>' +
      cities.map(c => `<option value="${c}">${c}</option>`).join('');

    renderClinicCards(clinics);
    if (typeof updateMapWithClinics === 'function') updateMapWithClinics(clinics);
  } catch (e) {
    document.getElementById('clinics-grid').innerHTML = `<div class="loading">Ошибка: ${e.message}</div>`;
  }
}

function filterClinics() {
  const city = document.getElementById('clinic-city-filter').value;
  const filtered = city ? state.allClinics.filter(c => c.city === city) : state.allClinics;
  renderClinicCards(filtered);
}

function renderClinicCards(clinics) {
  document.getElementById('clinics-grid').innerHTML = clinics.map(c => `
    <div class="clinic-card" onclick="openClinicDetail('${c.clinic_id}')">
      <div class="clinic-card__name">${escHtml(c.name)}</div>
      <div class="clinic-card__city">📍 ${escHtml(c.city || '—')}</div>
      ${c.address ? `<div class="clinic-card__addr">${escHtml(c.address)}</div>` : ''}
      <div class="clinic-card__meta">
        <span class="clinic-card__count">${c.price_count || 0} услуг</span>
        ${c.phone ? `<span style="color:var(--text-muted);font-size:.82rem">📞 ${escHtml(c.phone)}</span>` : ''}
      </div>
    </div>
  `).join('');
}

async function openClinicDetail(clinicId) {
  const grid   = document.getElementById('clinics-grid');
  const detail = document.getElementById('clinic-detail');

  if (document.getElementById('view-clinics').hidden) {
    showView('clinics');
    await new Promise(r => setTimeout(r, 100));
  }

  grid.hidden   = true;
  detail.hidden = false;

  document.getElementById('clinic-detail-header').innerHTML = '<div class="loading">Загрузка...</div>';
  document.getElementById('clinic-detail-services').innerHTML = '';

  try {
    const c = await MedAPI.clinic(clinicId);

    document.getElementById('clinic-detail-header').innerHTML = `
      <div class="clinic-detail__name">${escHtml(c.name)}</div>
      <div class="clinic-detail__info">
        ${c.city ? `<span>📍 ${escHtml(c.city)}${c.address ? ', ' + escHtml(c.address) : ''}</span>` : ''}
        ${c.phone ? `<span>📞 ${escHtml(c.phone)}</span>` : ''}
        ${c.working_hours ? `<span>🕐 ${escHtml(c.working_hours)}</span>` : ''}
        ${c.website ? `<span><a href="${c.website}" target="_blank" style="color:var(--accent)">${c.website}</a></span>` : ''}
        <span style="color:var(--accent);font-weight:600">${c.total_services} услуг</span>
      </div>
    `;

    const svcsEl = document.getElementById('clinic-detail-services');
    svcsEl.innerHTML = Object.entries(c.services_by_category || {}).map(([cat, svcs]) => `
      <div class="clinic-cat-block">
        <div class="clinic-cat-block__title">${escHtml(cat)} <span style="color:var(--text-muted)">(${svcs.length})</span></div>
        ${svcs.map(s => `
          <div class="clinic-service-row">
            <span class="clinic-service-row__name">${escHtml(s.name_ru)}</span>
            <span class="clinic-service-row__price">${s.price_kzt ? Math.round(s.price_kzt).toLocaleString('ru') + ' ₸' : '—'}</span>
          </div>`).join('')}
      </div>`).join('');

  } catch (e) {
    document.getElementById('clinic-detail-header').innerHTML = `<div class="loading">Ошибка: ${e.message}</div>`;
  }
}

function backToClinics() {
  document.getElementById('clinic-detail').hidden = true;
  document.getElementById('clinics-grid').hidden  = false;
}

// ── ADMIN ────────────────────────────────────────────────────
function setupDropzone() {
  const dz  = document.getElementById('dropzone');
  const inp = document.getElementById('file-input');
  if (!dz) return;

  dz.addEventListener('dragover',  (e) => { e.preventDefault(); dz.classList.add('over'); });
  dz.addEventListener('dragleave', ()  => { dz.classList.remove('over'); });
  dz.addEventListener('drop', (e) => {
    e.preventDefault();
    dz.classList.remove('over');
    const file = e.dataTransfer.files[0];
    if (file) showFileSelected(file.name);
  });

  inp.addEventListener('change', () => {
    if (inp.files[0]) showFileSelected(inp.files[0].name);
  });
}

function showFileSelected(name) {
  document.querySelector('.dropzone__text').innerHTML =
    `✅ Выбран файл:<br><strong>${escHtml(name)}</strong>`;
}

async function triggerIngest() {
  const inp    = document.getElementById('file-input');
  const clinic = document.getElementById('clinic-select-admin').value;
  const year   = document.getElementById('year-select-admin').value;
  const res    = document.getElementById('ingest-result');

  if (!clinic) { showToast('⚠️ Выберите клинику'); return; }

  const file = inp.files[0];
  if (!file) { showToast('⚠️ Выберите файл'); return; }

  const formData = new FormData();
  formData.append('file', file);
  formData.append('clinic_id', clinic);
  formData.append('source_year', year);

  res.hidden = false;
  res.className = 'ingest-result';
  res.textContent = '⏳ Загрузка...';

  try {
    const data = await MedAPI.ingestFile(formData);
    res.className = 'ingest-result ingest-result--ok';
    res.innerHTML = `✅ <strong>Успех!</strong><br>
      Добавлено: ${data.records_added || 0} записей<br>
      Пропущено: ${data.records_skipped || 0}<br>
      Не найдено: ${data.unmatched_count || 0}`;
    loadStatsBar();
  } catch (e) {
    res.className = 'ingest-result ingest-result--error';
    res.textContent = '❌ Ошибка: ' + e.message;
  }
}

async function loadUnmatched() {
  const list = document.getElementById('unmatched-list');
  const sel  = document.getElementById('clinic-select-admin');
  list.innerHTML = '<div class="loading">Загрузка...</div>';

  // Load clinics for selector
  try {
    const clinics = await MedAPI.clinics();
    sel.innerHTML = '<option value="">Выберите клинику...</option>' +
      clinics.map(c => `<option value="${c.clinic_id}">${escHtml(c.name)}</option>`).join('');
  } catch {}

  // Load unmatched
  try {
    const data = await MedAPI.unmatchedQueue();
    const items = data.items || data || [];

    if (!items.length) {
      list.innerHTML = '<div class="loading">🎉 Очередь пуста — все записи распознаны!</div>';
      return;
    }

    list.innerHTML = items.slice(0, 30).map(it => `
      <div class="unmatched-item">
        <div class="unmatched-item__raw">「${escHtml(it.raw_name || it.service_name_raw || '')}」</div>
        <div class="unmatched-item__meta">
          Клиника: ${escHtml(it.clinic_id || '')} · Цена: ${it.price_kzt ? it.price_kzt.toLocaleString('ru') + ' ₸' : '—'}
          ${it.suggested_matches ? ` · Возможно: ${escHtml(String(it.suggested_matches))}` : ''}
        </div>
      </div>`).join('');
  } catch (e) {
    list.innerHTML = `<div class="loading">Ошибка загрузки очереди: ${e.message}</div>`;
  }
}

// ── HELPERS ──────────────────────────────────────────────────
function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function highlight(text, q) {
  if (!q) return escHtml(text);
  const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return escHtml(text).replace(new RegExp(`(${escaped})`, 'gi'),
    '<strong style="color:#93c5fd">$1</strong>');
}

function skeletonCards(n) {
  return Array(n).fill(0).map(() => `
    <div class="result-card">
      <div class="skeleton" style="height:24px;width:60%;margin-bottom:12px"></div>
      <div class="skeleton" style="height:16px;width:40%;margin-bottom:8px"></div>
      <div class="skeleton" style="height:32px;width:30%"></div>
    </div>`).join('');
}
