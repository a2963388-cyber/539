// 📅 每週分頁（三個網頁共用）— 2026-12-12
// 資料來自 data_weekly.js（weekly_scan.py 產生，每週一把上一週算進來）。描述性統計，不是預測，不構成任何選號建議。
(function () {
  const f2 = n => String(n).padStart(2, '0');
  const md = s => s.slice(5).replace('-', '/');
  // 跨年的日期（尾數紀錄可回溯到 2007）要帶年份，不然看不出是哪一年
  const ymd = s => +s.slice(0, 4) === new Date().getFullYear() ? md(s) : s.slice(0, 4) + '/' + md(s);
  const CSS = `
  .wk-wrap{display:flex;flex-direction:column;gap:14px}
  .wk-card{background:var(--card,#fff);border:1px solid var(--border,#e2e8f0);border-radius:12px;padding:14px 16px}
  .wk-card h3{margin:0 0 8px;font-size:1rem}
  .wk-note{font-size:.8rem;color:var(--muted,#475569);line-height:1.55}
  .wk-warn{background:rgba(59,130,246,.08);border-left:4px solid #3b82f6}
  .wk-ball{display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:26px;font-size:.8rem;font-weight:700;margin:2px;border-radius:50%;background:var(--bg,#f0f4f8)}
  .wk-ball small{font-size:.6rem;font-weight:600;margin-left:1px;opacity:.7}
  .wk-st{display:flex;align-items:center;gap:10px;padding:7px 0;border-top:1px dashed var(--border,#e2e8f0);flex-wrap:wrap}
  .wk-st:first-of-type{border-top:none}
  .wk-big{display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:50%;font-weight:800;font-size:1rem;background:#16a34a;color:#fff}
  .wk-bar{display:flex;gap:2px}
  .wk-bar i{display:block;width:10px;height:14px;border-radius:2px;background:var(--border,#e2e8f0)}
  .wk-bar i.on{background:#16a34a}
  .wk-odds{font-size:.75rem;color:var(--muted,#475569);margin-left:auto}
  .wk-grid table{border-collapse:collapse;font-size:.74rem;font-variant-numeric:tabular-nums;width:100%}
  .wk-grid th,.wk-grid td{padding:3px 1px;text-align:center;line-height:1.25}
  .wk-grid th{font-weight:600;color:var(--muted,#475569);font-size:.68rem}
  .wk-grid .heat{table-layout:fixed}
  .wk-grid .heat th:first-child,.wk-grid .heat td:first-child{width:28px}
  .wk-grid .heat th:last-child,.wk-grid .heat td:last-child{width:36px}
  .wk-grid .heat td.n{padding-right:4px}
  .wk-grid td.c{height:18px}
  .wk-grid td.c span{display:block;border-radius:3px;height:16px;line-height:16px;color:#fff;font-weight:700}
  .wk-grid td.n{white-space:nowrap;font-weight:700;text-align:right;padding-right:6px}
  .wk-grid tr.all td.n{color:#16a34a}
  .wk-grid td.k{font-weight:700}
  .wk-grid td.cur span{outline:1px dashed #94a3b8}
  .wk-sort{display:flex;gap:6px;margin-bottom:6px}
  .wk-sort button{border:1px solid var(--border,#e2e8f0);background:none;border-radius:999px;padding:3px 10px;font-size:.78rem;cursor:pointer;color:inherit}
  .wk-sort button.on{background:var(--primary,#16a34a);color:#fff;border-color:transparent}
  `;
  let sortBy = 'k';
  const mdh = s => +s.slice(5, 7) + '<br>' + s.slice(8, 10);   // 方格欄名：月在上、日在下，手機才放得下 12 週

  const shade = c => c >= 3 ? '#15803d' : c === 2 ? '#22c55e' : '#86efac';

  function odds(x) {
    if (x.exp >= 0.3) return `純隨機下本來就預期約 ${x.exp.toFixed(1)} 顆號碼能連這麼久`;
    return `純隨機下大約 ${Math.round(1 / x.exp)} 次統計才會有 1 顆連這麼久`;
  }

  // 🔢 尾數連續每週都有開（2026-12-16 鈞洋要求）
  function tailCard(G, cols, cur, upto) {
    const T = (G.tails || []).filter(x => x.weeks >= 2);      // 只列還在連續的，斷了不顯示（2027-01-01 鈞洋）
    if (!T.length) return '';
    const on = T.map(x => x.t).sort((a, b) => a - b);
    const pct = p => p >= 0.995 ? '幾乎必然' : p >= 0.1 ? `${Math.round(p * 100)}%` : p >= 0.01 ? `${(p * 100).toFixed(1)}%` : `約 1/${Math.round(1 / p)}`;
    const rows = T.map(x => {
      const all = x.total && x.weeks === x.total;
      return `<tr><td class="n">尾 ${x.t}</td>
        <td style="text-align:left"><b>${x.weeks ? `連 ${x.weeks} 週` : '上週沒開'}</b>${all ? ' <span class="wk-note">（資料內從沒斷過）</span>' : ''}
          ${x.weeks ? `<br><span class="wk-note">從 ${ymd(x.since)} 那週起</span>` : ''}</td>
        <td><b>${x.best}</b> 週<br><span class="wk-note">${x.best_end ? '到 ' + ymd(x.best_end) + ' 那週' : ''}</span></td>
        <td>${x.misses}/${x.total}${x.last_miss ? `<br><span class="wk-note">上次 ${ymd(x.last_miss)}</span>` : ''}</td>
        <td>${x.weeks ? pct(x.p) : '—'}</td></tr>`;
    }).join('');
    const tc = (w, t) => w.nums.filter(n => n % 10 === t).reduce((a, n) => a + (w.cnt[n] || 0), 0);
    const grid = `<table class="heat"><tr><th>尾</th>${cols.map(w => `<th>${mdh(w.start)}</th>`).join('')}${cur ? '<th>本<br>週</th>' : ''}<th>週數</th></tr>
      ${on.map(t => { const k = cols.filter(w => tc(w, t) > 0).length;
        return `<tr class="${k === cols.length ? 'all' : ''}"><td class="n">${t}</td>
        ${cols.map(w => { const c = tc(w, t); return `<td class="c">${c ? `<span style="background:${shade(c)}">${c}</span>` : ''}</td>`; }).join('')}
        ${cur ? (() => { const c = tc(cur, t); return `<td class="c cur">${c ? `<span style="background:${shade(c)};opacity:.55">${c}</span>` : '<span></span>'}</td>`; })() : ''}
        <td class="k">${k}/${cols.length}</td></tr>`; }).join('')}</table>`;
    return `<div class="wk-card"><h3>🔢 尾數：連續每週都有開（到 ${upto} 為止）</h3>
      <div class="wk-note">尾數＝個位數（例：尾 3＝03、13、23、33${G.M > 39 ? '、43' : ''}）。尾數比單一號碼容易開得多，一週有開的機率通常超過 ${G.M > 39 ? '80' : '95'}%，所以連很多週很正常；只列還在連續的尾數，斷了就不顯示；
        「隨機下連這麼久」＝純隨機時單一尾數能連這麼多週的機率。${G.first ? `「最長紀錄」從 ${G.first.replace(/-/g, '/')} 那週（資料最早一週）算起。` : ''}</div>
      <div class="wk-grid"><table><tr><th>尾數</th><th style="text-align:left">目前連續</th><th>最長紀錄</th><th>斷過幾週</th><th>隨機下<br>連這麼久</th></tr>${rows}</table></div>
      <h3 style="margin-top:12px">最近 ${cols.length} 週，每個尾數開出幾顆</h3>
      <div class="wk-note">格子數字＝那週開出幾顆該尾數的號碼；空白＝那週整個尾數都沒開。</div>
      <div class="wk-grid">${grid}</div></div>`;
  }

  // 給 🎲 巧合頁共用（2026-12-16 鈞洋要求把尾數連續週數也放上巧合頁）
  window.__wkTailHTML = function (game) {
    const W = window.WEEKLY; if (!W || !W.games[game]) return '';
    const G = W.games[game], L = G.latest;
    return `<style>${CSS}</style>` + tailCard(G, G.weeks.slice().reverse(), G.current, `${md(L.start)}～${md(L.end)}`)
      .replace('<h3>', '<h3>📅 ').replace('</h3>', ` <a href="#weekly" onclick="window.go&&window.go('weekly');return false" style="font-size:.75rem;font-weight:400">看每週分頁 →</a></h3>`);
  };

  window.renderWeekly = function (el, game) {
    const W = window.WEEKLY;
    if (!W) { el.innerHTML = '<div class="wk-card">每週資料還沒載入（data_weekly.js）。</div>'; return; }
    const G = W.games[game], L = G.latest, weeks = G.weeks;
    const span = w => `${md(w.start)}～${md(w.end)}`;
    const ballsOf = w => w.nums.map(n => `<span class="wk-ball">${f2(n)}${w.cnt[n] > 1 ? `<small>×${w.cnt[n]}</small>` : ''}</span>`).join('');

    // 號碼 × 週 方格：最舊在左、最新在右，本週進行中放最右邊（虛線，不計分）
    const cols = weeks.slice().reverse();
    const cur = G.current;
    const rows = G.hit.slice().sort((a, b) => sortBy === 'k' ? (b.k - a.k || a.n - b.n) : a.n - b.n);
    const grid = `<table class="heat"><tr><th>號</th>${cols.map(w => `<th title="${w.start}～${w.end}，${w.draws} 期">${mdh(w.start)}</th>`).join('')}
      ${cur ? '<th title="本週進行中，不計入">本<br>週</th>' : ''}<th>週數</th></tr>
      ${rows.map(r => `<tr class="${r.k === cols.length ? 'all' : ''}"><td class="n">${f2(r.n)}</td>
        ${cols.map(w => { const c = w.cnt[r.n] || 0; return `<td class="c">${c ? `<span style="background:${shade(c)}">${c > 1 ? c : ''}</span>` : ''}</td>`; }).join('')}
        ${cur ? (() => { const c = cur.cnt[r.n] || 0; return `<td class="c cur">${c ? `<span style="background:${shade(c)};opacity:.55">${c > 1 ? c : ''}</span>` : '<span></span>'}</td>`; })() : ''}
        <td class="k">${r.k}/${cols.length}</td></tr>`).join('')}</table>`;

    el.innerHTML = `<style>${CSS}</style><div class="wk-wrap">
      <div class="wk-card wk-warn"><div class="wk-note">📅 <b>每週開出統計</b>：一週＝台灣時間星期一～星期日，<b>每週日中午過後把這一週算進來</b>（一個禮拜統計一次）。
        ${game === 'f5' ? 'F5 以台灣公布日期（美國日期＋1 天）分週。' : ''}${G.special ? '六合<b>含特別號</b>（「有沒有出現」口徑）。' : ''}
        一個號碼一週至少開一次的機率約 <b>${Math.round(G.week_p * 100)}%</b>，所以「連好幾週都有開」本來就常見，每列都附純隨機的參考值。
        <b>這是描述，不是預測</b>：連開過不代表下週更容易或更不容易開，不構成任何選號建議。<br>資料更新：${W.generated}</div></div>

      <div class="wk-card"><h3>🔥 連續每週都有開（到 ${span(L)} 為止，連 ${G.min_streak} 週以上）</h3>
        ${G.streaks.length ? G.streaks.map(x => `<div class="wk-st"><span class="wk-big">${f2(x.n)}</span>
          <span><b>連續 ${x.weeks} 週</b><br><span class="wk-note">從 ${ymd(x.since)} 那週起</span></span>
          <span class="wk-bar">${Array.from({ length: Math.min(x.weeks, 20) }, () => '<i class="on"></i>').join('')}</span>
          <span class="wk-odds">${odds(x)}</span></div>`).join('')
          : `<div class="wk-note">目前沒有號碼連續 ${G.min_streak} 週以上都開出。</div>`}
      </div>

      ${tailCard(G, cols, cur, span(L))}

      <div class="wk-card"><h3>🗓️ 最近一週開出的號碼（${span(L)}，${L.draws} 期，共 ${L.nums.length} 個不同號碼）</h3>
        <div>${ballsOf(L)}</div><div class="wk-note">×2、×3＝那週開了幾次。</div>
        ${cur ? `<h3 style="margin-top:12px">⏳ 本週進行中（${span(cur)}，已開 ${cur.draws} 期）</h3><div>${ballsOf(cur)}</div>
        <div class="wk-note">本週還沒結束，星期日中午過後才正式算進統計${game === 'm6' ? '；六合順延到禮拜日開的那週，等開完才算' : ''}。</div>` : ''}
      </div>

      <div class="wk-card"><h3>📊 最近 ${cols.length} 週，每個號碼有幾週開出</h3>
        <div class="wk-sort"><button class="${sortBy === 'k' ? 'on' : ''}" onclick="window.__wkSort('k','${game}')">週數多→少</button>
          <button class="${sortBy === 'n' ? 'on' : ''}" onclick="window.__wkSort('n','${game}')">號碼順序</button></div>
        <div class="wk-note">綠格＝那週有開（深綠＝開 2 次以上，數字是次數）。欄位是每週的星期一日期，最右邊是最新。純隨機下平均每個號碼約 ${(G.week_p * cols.length).toFixed(1)} 週。</div>
        <div class="wk-grid">${grid}</div></div>
    </div>`;
  };
  window.__wkSort = function (k, game) { sortBy = k; window.renderWeekly(document.getElementById('content'), game); };
})();

// 網址帶 #weekly 直接開每週分頁
window.addEventListener('load', function () {
  if (location.hash === '#weekly' && typeof window.go === 'function') window.go('weekly');
});
