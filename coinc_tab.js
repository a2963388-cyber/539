// 🎲 巧合分頁（三個網頁共用）— 2026-12-12
// 資料來自 data_coinc.js（coincidence_scan.py 產生）。描述性統計，不是預測，不構成任何選號建議。
(function () {
  const f2 = n => String(n).padStart(2, '0');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const KIND = { date: '📅 日期', struct: '🧩 結構', seq: '🔁 序列' };
  const balls = (nums, e) => nums.map(n => `<span class="cz-ball">${f2(n)}</span>`).join('') +
    (e ? `<span class="cz-ball cz-sp" title="特別號">${f2(e)}</span>` : '');
  // 稀有度色階：越少見越亮
  function rare(p) {
    if (p == null) return '';
    if (p <= 1 / 100) return 'cz-r3';
    if (p <= 1 / 30) return 'cz-r2';
    if (p <= 1 / 15) return 'cz-r1';
    return 'cz-r0';
  }

  const CSS = `
  .cz-wrap{display:flex;flex-direction:column;gap:14px}
  .cz-card{background:var(--card,#fff);border:1px solid var(--border,#e2e8f0);border-radius:12px;padding:14px 16px}
  .cz-card h3{margin:0 0 8px;font-size:1rem}
  .cz-note{font-size:.8rem;color:var(--muted,#475569);line-height:1.55}
  .cz-warn{background:rgba(245,158,11,.10);border-left:4px solid #f59e0b}
  .cz-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;padding:9px 0;border-top:1px dashed var(--border,#e2e8f0)}
  .cz-row:first-of-type{border-top:none}
  .cz-date{font-variant-numeric:tabular-nums;font-size:.8rem;color:var(--muted,#475569);min-width:92px}
  .cz-tag{font-size:.75rem;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap}
  .cz-r0{background:#e2e8f0;color:#334155}.cz-r1{background:#dbeafe;color:#1d4ed8}
  .cz-r2{background:#fef3c7;color:#b45309}.cz-r3{background:#fee2e2;color:#b91c1c}
  .cz-text{font-size:.88rem;font-weight:600}
  .cz-odds{font-size:.75rem;color:var(--muted,#475569);margin-left:auto}
  .cz-ball{display:inline-block;min-width:22px;text-align:center;font-size:.72rem;font-weight:700;padding:2px 3px;margin-right:2px;border-radius:6px;background:var(--bg,#f0f4f8)}
  .cz-sp{outline:1.5px solid #9333ea}
  .cz-hit{background:#fde68a!important;color:#92400e}
  .cz-filter{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px}
  .cz-filter button{border:1px solid var(--border,#e2e8f0);background:none;border-radius:999px;padding:3px 10px;font-size:.78rem;cursor:pointer;color:inherit}
  .cz-filter button.on{background:var(--primary,#16a34a);color:#fff;border-color:transparent}
  .cz-kv{display:grid;grid-template-columns:auto auto auto;gap:4px 14px;font-size:.82rem;font-variant-numeric:tabular-nums;margin:8px 0}
  .cz-kv b{font-weight:700}
  .cz-legend{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
  .cz-today{border:2px solid var(--primary,#16a34a)}
  .cz-today h2{margin:0;font-size:1.15rem}
  .cz-thead{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px}
  .cz-thead button{border:1px solid var(--border,#e2e8f0);background:none;border-radius:8px;padding:3px 9px;cursor:pointer;color:inherit;font-size:.85rem}
  .cz-thead button:disabled{opacity:.3;cursor:default}
  .cz-share{margin-left:auto;background:var(--primary,#16a34a)!important;color:#fff!important;border:none!important;font-weight:700}
  .cz-sec{margin-top:10px;padding-top:8px;border-top:1px dashed var(--border,#e2e8f0)}
  .cz-sec b.t{display:block;font-size:.9rem;margin-bottom:4px}
  .cz-line{font-size:.85rem;line-height:1.7}
  .cz-hl{background:#fde68a;color:#92400e;border-radius:4px;padding:0 4px;font-weight:700}
  .cz-hist{display:grid;grid-template-columns:auto auto 1fr;gap:2px 10px;font-size:.8rem;align-items:center}
  .cz-hist span:first-child{font-weight:700}
  @media (prefers-color-scheme: dark){.cz-r0{background:#334155;color:#e2e8f0}.cz-r1{background:#1e3a8a;color:#dbeafe}.cz-r2{background:#78350f;color:#fef3c7}.cz-r3{background:#7f1d1d;color:#fee2e2}}
  `;

  let filt = 'all';

  function crossRows(game, C) {
    const key = game === 'm6' ? 's539_m6' : 'f5_539';
    const rows = C.cross.filter(r => game === 'm6' ? (r.s539 && r.m6) : (r.f5 && r.s539));
    if (!rows.length) return '<div class="cz-note">最近沒有可配對的日子。</div>';
    return rows.slice(0, 20).map(r => {
      const ov = new Set(r[key] || []);
      const A = game === 'm6' ? r.s539 : r.f5, B = game === 'm6' ? r.m6 : r.s539;
      const la = game === 'm6' ? '539' : '早上 F5', lb = game === 'm6' ? '六合' : '晚上 539';
      const mark = (nums, e) => nums.map(n => `<span class="cz-ball${ov.has(n) ? ' cz-hit' : ''}">${f2(n)}</span>`).join('') +
        (e ? `<span class="cz-ball cz-sp${ov.has(e) ? ' cz-hit' : ''}">${f2(e)}</span>` : '');
      const notes = r.notes.filter(n => /三彩種/.test(n.tag) || (game === 'm6' ? /六合/.test(n.tag) : /F5/.test(n.tag))).map(n => `<span class="cz-tag ${/三彩種/.test(n.tag) ? 'cz-r3' : 'cz-r1'}">${esc(n.tag)}</span><span class="cz-text">${esc(n.text)}</span><span class="cz-odds">${esc(n.odds)}</span>`).join('');
      return `<div class="cz-row"><span class="cz-date">${r.date}</span>
        <span class="cz-note">${la}</span>${mark(A.nums)}
        <span class="cz-note">${lb}</span>${mark(B.nums, B.e)}
        <span class="cz-note">撞 <b>${ov.size}</b> 碼</span>${notes}</div>`;
    }).join('');
  }

  // ── 📅 今天的巧合（2026-12-13）：以開獎日為主角，可分享 ──
  let tOff = null;   // 使用者用 ‹ › 翻到第幾個開獎日；null＝自動
  const twNow = () => new Date(Date.now() + 8 * 3600e3);   // 以 UTC 欄位讀＝台灣時間
  function autoIdx(cards) {
    const n = twNow(), today = n.toISOString().slice(0, 10), h = n.getUTCHours();
    let i = cards.findIndex(c => c.date >= today);
    if (i < 0) return cards.length - 1;
    // 當天已開出且過了晚上 10 點 ⇒ 換下一個開獎日
    if (cards[i].date === today && cards[i].result && h >= 22 && i + 1 < cards.length) i++;
    return i;
  }
  const NAME = { '539': '今彩539', f5: '加州天天樂 F5', m6: '六合彩' };
  const nl = a => a.map(x => f2(x.n) + '（' + x.c + ' 次）').join('、');
  function todayText(c, game) {
    const L = [`🎲 ${c.md}（${c.wd}）${NAME[game]} 巧合`];
    if (c.post) L.push(`・禮拜六（${c.post}）沒開，順延到禮拜日開獎`);
    if (c.samedig) L.push(`・今天是 ${c.md} 同號日`);
    L.push(`・歷年 ${c.md} 開過 ${c.same_n} 期（${c.first_year || '-'} 年起）`);
    c.datenums.forEach(d => L.push(`・${f2(d.n)} 號（${d.why}）在歷年 ${c.md} 開出 ${d.hit} 次（隨機平均 ${d.exp}）`));
    if (c.top_same.length) L.push(`・歷年 ${c.md} 最常開：${nl(c.top_same.slice(0, 3))}`);
    L.push(`・星期${c.wd}最常開：${nl(c.top_wk.slice(0, 3))}；最少開：${nl(c.cold_wk)}`);
    if (c.result) {
      L.push(`・${c.md} 開出：${c.result.n.map(f2).join(' ')}${c.result.e ? ' 特 ' + f2(c.result.e) : ''}`);
      if (c.result.datehit.length) L.push(`・開出日期號碼 ${c.result.datehit.map(f2).join('、')}！`);
      const ec = c.result.echo.filter(x => x.c >= 2);
      if (ec.length) L.push(`・${ec.map(x => f2(x.n) + '（歷年 ' + c.md + ' 已開 ' + x.c + ' 次）').join('、')}`);
      c.result.items.forEach(x => L.push(`・${x.tag}：${x.text}${x.odds ? '（' + x.odds + '）' : ''}`));
    }
    L.push('（描述性統計，不是預測）');
    L.push(location.origin + location.pathname + '#coinc');
    return L.join('\n');
  }
  function todayCard(game, C) {
    const T = C.today && C.today[game];
    if (!T || !T.cards.length) return '';
    const cards = T.cards, auto = autoIdx(cards);
    const i = Math.max(0, Math.min(cards.length - 1, tOff == null ? auto : tOff));
    const c = cards[i], R = c.result;
    const isToday = c.date === twNow().toISOString().slice(0, 10);
    window.__czShareText = () => todayText(c, game);
    const ballsHL = (nums, set) => nums.map(n => `<span class="cz-ball${set.has(n) ? ' cz-hit' : ''}">${f2(n)}</span>`).join('');
    const dset = new Set(c.datenums.map(d => d.n));
    return `<div class="cz-card cz-today">
      <div class="cz-thead"><button onclick="window.__czDay(${i - 1},'${game}')" ${i === 0 ? 'disabled' : ''}>‹</button>
        <h2>📅 ${c.md}（${c.wd}）${isToday ? '今天' : (i === auto ? '下一個開獎日' : '')}的巧合</h2>
        <button onclick="window.__czDay(${i + 1},'${game}')" ${i === cards.length - 1 ? 'disabled' : ''}>›</button>
        <button class="cz-share" onclick="window.__czShare()">📤 分享</button></div>
      <div class="cz-note">${NAME[game]}全歷史 ${T.total.toLocaleString()} 期（${T.span}）裡，跟「${c.md}」和「星期${c.wd}」有關的巧合。${c.samedig ? '<span class="cz-hl">今天是同號日</span>' : ''}</div>
      ${c.post ? `<div class="cz-line" style="margin-top:6px"><span class="cz-hl">🗓️ 禮拜日開獎</span> 禮拜六（${c.post}）沒開，順延到 ${c.md}。歷史上六合在禮拜日開過 <b>${c.wk_n}</b> 期。</div>` : ''}

      ${R ? `<div class="cz-sec"><b class="t">🎯 ${isToday ? '今天' : c.md} 開出（${esc(R.draw)}）</b>
        <div>${ballsHL(R.n, dset)}${R.e ? `<span class="cz-ball cz-sp${dset.has(R.e) ? ' cz-hit' : ''}">${f2(R.e)}</span>` : ''}</div>
        <div class="cz-line">${R.datehit.length ? `<span class="cz-hl">開出日期號碼 ${R.datehit.map(f2).join('、')}</span><br>` : ''}
        ${R.echo.map(x => `${f2(x.n)} 在歷年 ${c.md} 開過 <b>${x.c}</b> 次`).join('｜')}（隨機平均 ${c.same_mean}）
        ${R.items.map(x => `<br><span class="cz-tag ${rare(x.p)}">${esc(x.tag)}</span> ${esc(x.text)} <span class="cz-note">${esc(x.odds)}</span>`).join('')}</div></div>`
        : `<div class="cz-note" style="margin-top:6px">⏳ ${c.md} 還沒開獎，開出後這裡會自動加上當天的巧合。</div>`}

      <div class="cz-sec"><b class="t">🔢 號碼＝日期</b><div class="cz-line">
        ${c.datenums.map(d => `<b>${f2(d.n)}</b>（${d.why}）在歷年 ${c.md} 開出 <b>${d.hit}</b> 次${d.years.length ? '（' + d.years.join('、') + '）' : ''}，隨機平均 ${d.exp} 次`).join('<br>')}</div></div>

      <div class="cz-sec"><b class="t">🗓️ 歷年 ${c.md} 最常開</b><div class="cz-line">
        ${c.top_same.length ? c.top_same.map(x => `<span class="cz-ball">${f2(x.n)}</span>${x.c} 次`).join('　') : '沒有歷史資料'}
        <div class="cz-note">歷年 ${c.md} 共 ${c.same_n} 期，每顆隨機平均 ${c.same_mean} 次；但 ${game === 'm6' ? 49 : 39} 顆裡「最多的那顆」純隨機也常到 <b>${c.same_max}</b> 次，所以沒超過就很普通。</div></div></div>

      <div class="cz-sec"><b class="t">📆 星期${c.wd}最常／最少開</b><div class="cz-line">
        最常：${c.top_wk.map(x => `<span class="cz-ball">${f2(x.n)}</span>${x.c}`).join('　')}<br>
        最少：${c.cold_wk.map(x => `<span class="cz-ball">${f2(x.n)}</span>${x.c}`).join('　')}
        <div class="cz-note">歷史上星期${c.wd}共 ${c.wk_n.toLocaleString()} 期，每顆隨機平均 ${c.wk_mean} 次，最多那顆純隨機也常到 ${c.wk_max} 次。</div></div></div>

      <div class="cz-sec"><b class="t">📜 歷年 ${c.md} 開獎</b>
        ${c.hist.length ? `<div class="cz-hist">${c.hist.map(h => `<span>${h.y}</span><span class="cz-note">星期${h.wd}</span><span>${ballsHL(h.n, dset)}${h.e ? `<span class="cz-ball cz-sp${dset.has(h.e) ? ' cz-hit' : ''}">${f2(h.e)}</span>` : ''}</span>`).join('')}</div>
          <div class="cz-note">黃底＝日期號碼。沒列到的年份是那天沒開獎。</div>` : '<div class="cz-note">沒有歷史資料。</div>'}</div>
      <div class="cz-note" style="margin-top:8px">這是描述，不是預測：歷年今天開過什麼，不會讓今天更容易或更不容易開，不構成任何選號建議。</div>
    </div>`;
  }
  window.__czDay = function (i, game) { tOff = i; window.renderCoinc(document.getElementById('content'), game); };
  window.__czShare = async function () {
    const t = window.__czShareText ? window.__czShareText() : '';
    try {
      if (navigator.share) { await navigator.share({ text: t }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
    try { await navigator.clipboard.writeText(t); alert('已複製，可以直接貼上分享 👍'); }
    catch (e) { prompt('複製下面這段文字：', t); }
  };

  window.renderCoinc = function (el, game) {
    const C = window.COINC;
    if (!C) { el.innerHTML = '<div class="cz-card">巧合資料還沒載入（data_coinc.js）。</div>'; return; }
    const G = C.games[game];
    const items = G.items.filter(x => filt === 'all' || x.kind === filt);
    const st = C.studies[0], h = st.hist, t = st.track;
    const pct = v => (v * 100).toFixed(1) + '%';
    const watch = C.watch.filter(w => w.game === game || (game !== 'm6' && w.game === 'all'));
    el.innerHTML = `<style>${CSS}</style><div class="cz-wrap">
      ${todayCard(game, C)}
      ${window.__wkTailHTML ? window.__wkTailHTML(game) : ''}
      <div class="cz-card cz-warn"><div class="cz-note">🎲 <b>巧合雷達</b>：自動掃描最近 ${G.recent} 期的「有趣巧合」，每條都附<b>純隨機大約每幾期會出現一次</b>。
        顏色越紅＝越少見。<b>這是描述，不是預測</b>：巧合發生過不代表下一期更容易或更不容易開出，不構成任何選號建議。
        資料更新：${esc(C.generated)}｜本彩種最新：${esc(G.last.draw)}（${G.last.date}）</div>
        <div class="cz-legend"><span class="cz-tag cz-r0">常見 &gt;1/15</span><span class="cz-tag cz-r1">少見 ≤1/15</span><span class="cz-tag cz-r2">罕見 ≤1/30</span><span class="cz-tag cz-r3">很罕見 ≤1/100</span></div></div>

      <div class="cz-card"><h3>🔎 最近 ${G.recent} 期的巧合（${G.items.length} 條）</h3>
        <div class="cz-filter">${[['all', '全部'], ['date', KIND.date], ['struct', KIND.struct], ['seq', KIND.seq]].map(([k, v]) =>
          `<button class="${filt === k ? 'on' : ''}" onclick="window.__czFilt('${k}','${game}')">${v}</button>`).join('')}</div>
        ${items.length ? items.map(x => `<div class="cz-row"><span class="cz-date">${x.date}<br>${esc(x.draw)}</span>
          <span class="cz-tag ${rare(x.p)}">${esc(x.tag)}</span><span class="cz-text">${esc(x.text)}</span>
          <span>${balls(x.nums, x.e)}</span><span class="cz-odds">${esc(x.odds)}</span></div>`).join('')
          : '<div class="cz-note">這個分類最近沒有巧合。</div>'}
      </div>

      <div class="cz-card"><h3>${game === 'm6' ? '🌙 539 × 六合：同一晚撞號' : '☀️→🌙 早上 F5 × 晚上 539：同一天撞號'}</h3>
        <div class="cz-note">${game === 'm6' ? '兩個彩種同一晚都有開才配對（六合含特別號）；六合順延到禮拜日那期，539 沒開，所以不列。' : 'F5 台灣早上約 10:30 公布，539 晚上開；同一個台灣日期配對。'}黃底＝兩邊都開的號碼。</div>
        ${crossRows(game, C)}
      </div>

      ${game !== 'm6' ? `<div class="cz-card"><h3>🧪 研究 ${esc(st.id)}：${esc(st.title)}</h3>
        <div class="cz-note">事前登記：${esc(st.registered)}｜歷史配對 ${h.n.toLocaleString()} 天（${esc(h.span)}）</div>
        <div class="cz-kv"><span></span><span>實際</span><span>隨機</span>
          <span>平均撞幾碼</span><b>${h.a.obs.toFixed(3)}</b><span>${h.a.exp.toFixed(3)}</span>
          <span>至少撞 1 碼</span><b>${pct(h.b.obs)}</b><span>${pct(h.b.exp)}</span>
          <span>平均撞幾個尾數</span><b>${h.c.obs.toFixed(3)}</b><span>${h.c.exp.toFixed(3)}</span>
          <span>撞 2 碼以上</span><b>${pct(h.d.obs)}</b><span>${pct(h.d.exp)}</span></div>
        <div class="cz-note">✅ <b>結論</b>：${esc(st.verdict)}<br>${esc(h.ctrl)}。<br>🏅 ${esc(h.best)}。<br>
          📈 <b>往後追蹤</b>（${esc(C.studies[0].track.n ? '' : '從 2026-12-13 起')}）：已累積 ${t.n}／${t.target} 天${t.n ? `，平均撞 ${t.mean.toFixed(3)} 碼（隨機 ${t.exp.toFixed(3)}）、至少撞 1 碼 ${pct(t.ge1)}（隨機 ${pct(t.ge1_exp)}）` : ''}。</div></div>` : ''}

      ${watch.length ? `<div class="cz-card"><h3>👀 觀察中（事後挑出，還不算證據）</h3>
        ${watch.map(w => `<div class="cz-row"><span class="cz-text">${esc(w.title)}</span><div class="cz-note" style="flex-basis:100%">${esc(w.note)}</div></div>`).join('')}
        <div class="cz-note">這些是看完舊資料才挑出來的，「切得夠多一定會切出怪東西」。只能從現在起往後看會不會繼續。</div></div>` : ''}
    </div>`;
  };
  window.__czFilt = function (k, game) { filt = k; window.renderCoinc(document.getElementById('content'), game); };
})();

// 網址帶 #coinc 直接開巧合分頁（2026-12-12，方便收藏）
window.addEventListener('load', function () {
  if (location.hash === '#coinc' && typeof window.go === 'function') window.go('coinc');
});
