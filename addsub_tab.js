// ➕➖ 加減分頁（今彩539、天天樂、六合彩共用）— 2026-12-26 鈞洋的加減法
// 規則：前一期的第 N 顆，加、減再前一期的每一顆。超過上限減上限，負數去負號，0 和重複不算。
// 全部在瀏覽器用 BASE_REC 現算，開獎資料更新就跟著更新。描述過去，不是預測，不構成任何選號建議。
(function () {
  const CFG = {
    '539': { M: 39, N: 5, days: [1, 2, 3, 4, 5, 6], shift: 0, unit: '五' },
    f5: { M: 39, N: 5, days: [0, 1, 2, 3, 4, 5, 6], shift: 1, unit: '五' },   // 資料是美國日期，台灣＋1 天
    m6: { M: 49, N: 6, days: [2, 4, 6], shift: 0, unit: '六' },
  };
  const f2 = n => String(n).padStart(2, '0');
  const DAY = 864e5, toT = s => Date.parse(s + 'T00:00:00Z');
  const wd = t => new Date(t).getUTCDay();
  const md = t => { const d = new Date(t); return (d.getUTCMonth() + 1) + '/' + d.getUTCDate(); };
  const full = t => new Date(t).getUTCFullYear() + '/' + md(t) + '（' + '日一二三四五六'[wd(t)] + '）';
  const monday = t => t - ((wd(t) + 6) % 7) * DAY;
  const pct = (a, b) => b ? (100 * a / b).toFixed(1) + '%' : '—';
  const S = { p: null, win: 30, list: 10, calc: false };
  let G = '539', el = null, R = [], C = CFG['539'], memo = {};

  const CSS = `
  .as-wrap{display:flex;flex-direction:column;gap:12px}
  .as-wrap .card{margin:0;padding:14px 12px}
  .as-note{font-size:.78rem;color:var(--muted);line-height:1.55}
  .as-nav{display:flex;gap:6px;align-items:center}
  .as-nav select{flex:1;min-width:0;border:1.5px solid var(--border);border-radius:8px;padding:8px 6px;background:var(--card);color:var(--text)}
  .as-nav button,.as-seg button{border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:8px;padding:9px 12px;font-size:.85rem;font-weight:600;cursor:pointer}
  .as-nav button:disabled{opacity:.35}
  .as-seg{display:flex;gap:6px;margin-bottom:8px}
  .as-seg button{flex:1;padding:7px 4px}
  .as-seg button.on{background:var(--primary);color:#fff;border-color:transparent}
  .as-src{display:grid;grid-template-columns:auto 1fr;gap:4px 10px;align-items:center;margin-top:10px;font-size:.8rem}
  .as-g{padding:9px 0;border-top:1px dashed var(--border)}
  .as-g:first-of-type{border-top:none}
  .as-h{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;font-size:.85rem}
  .as-row{display:grid;gap:3px}
  .as-n{display:flex;align-items:center;justify-content:center;height:28px;border-radius:7px;background:var(--bg);font-size:.82rem;font-weight:700;font-variant-numeric:tabular-nums}
  .as-n.hit{background:var(--primary);color:#fff}
  .as-n.sp{background:#d97706;color:#fff}
  .as-n.s1{background:#dbeafe;color:#1e40af}
  .as-n.s2{background:#ffe4e6;color:#9f1239}
  .as-n.s3{background:#fde68a;color:#78350f}
  .as-n.s1.hit,.as-n.s1.sp{background:#1d4ed8;color:#fff}
  .as-n.s2.hit,.as-n.s2.sp{background:#e11d48;color:#fff}
  .as-n.s3.hit,.as-n.s3.sp{background:#b45309;color:#fff}
  .as-n.sp{box-shadow:inset 0 0 0 3px #0f172a}
  .as-leg{display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;margin:4px 0 8px}
  .as-leg .as-n{height:24px;padding:0 9px;font-size:.76rem}
  .as-rep{display:grid;grid-template-columns:44px 1fr;gap:6px;padding:7px 0;border-top:1px dashed var(--border);align-items:start}
  .as-rep:first-of-type{border-top:none}
  .as-balls{display:flex;flex-wrap:wrap;gap:3px}
  .as-balls .as-n{min-width:30px;padding:0 5px}
  .as-n small{font-size:.62rem;font-weight:600;opacity:.75;margin-left:2px}
  .as-wrap table{table-layout:auto;font-variant-numeric:tabular-nums}
  .as-wrap th,.as-wrap td{padding:7px 3px;text-align:center}
  .as-wrap td:first-child,.as-wrap th:first-child{text-align:left;white-space:nowrap}
  .as-hist tbody tr{cursor:pointer}
  .as-hist tr.sel td{background:#dcfce7}
  .as-hist td{font-size:.76rem}
  .as-z{color:#94a3b8}
  .as-hi{color:var(--primary);font-weight:800}
  .as-calc{font-size:.76rem;color:var(--muted);line-height:1.7}
  `;

  function load(game) {
    G = game; C = CFG[game]; memo = {};
    R = (typeof BASE_REC !== 'undefined' ? BASE_REC : []).filter(r => r.dt).map(r => ({ p: +r.p, t: toT(r.dt) + C.shift * DAY, n: r.n.slice().sort((a, b) => a - b), e: r.e || null }))
      .sort((a, b) => a.p - b.p);
    let t = R[R.length - 1].t + DAY;
    while (!C.days.includes(wd(t))) t += DAY;
    // 六合禮拜六沒開、到了禮拜日（或禮拜一資料還沒進來）⇒ 順延到禮拜日（台灣日期）
    const late = Math.floor((Date.now() + 8 * 36e5) / DAY) - t / DAY;
    if (game === 'm6' && wd(t) === 6 && late >= 1 && late <= 2) t += DAY;
    R.next = t;
  }
  const L = () => R.length;                       // 索引 L()＝還沒開的下一期
  const timeOf = i => i < L() ? R[i].t : R.next;
  const drawn = i => i < L() ? new Set(R[i].e ? R[i].n.concat(R[i].e) : R[i].n) : null;   // 六合「有沒有開」含特別號

  function calc(i) {
    if (memo[i]) return memo[i];
    const A = R[i - 1].n, B = R[i - 2].n, rep = new Array(C.M + 1).fill(0);
    const sg = [], all = new Array(C.M + 1).fill(0);   // 來源：1＝加、2＝減、3＝加減都有；sg 分組看，all 各組合起來看
    const groups = A.map(a => {
      const s = {}, put = (x, v) => s[x] = (s[x] || 0) | v;
      B.forEach(b => { put(a + b > C.M ? a + b - C.M : a + b, 1); if (a !== b) put(Math.abs(a - b), 2); });
      const g = Object.keys(s).map(Number).sort((x, y) => x - y);
      g.forEach(x => { rep[x]++; all[x] |= s[x]; });
      sg.push(s);
      return g;
    });
    return memo[i] = { A, B, groups, rep, sg, all };
  }
  // 本週累計：台灣週一起算，到第 i 期為止（含這一期），各號碼被算出來幾次
  function week(i) {
    const w = new Array(C.M + 1).fill(0), m = monday(timeOf(i));
    let c = 0;
    for (let j = i; j >= 2 && timeOf(j) >= m; j--) { calc(j).rep.forEach((v, x) => w[x] += v); c++; }
    return { w, c };
  }
  const cell = (x, i, D, sm, sg) => `<span class="as-n ${sg ? 's' + sg + ' ' : ''}${D && D.has(x) ? (R[i].e === x ? 'sp' : 'hit') : ''}">${f2(x)}${sm == null ? '' : `<small>${sm}</small>`}</span>`;
  const range = k => Array.from({ length: k }, (_, x) => x);

  function stats(m) {
    const from = Math.max(2, L() - m), g = range(C.N).map(() => [0, 0, 0]), rp = {}, wk = {}, un = [0, 0, 0];
    for (let i = from; i < L(); i++) {
      const c = calc(i), D = drawn(i), w = week(i).w;
      c.groups.forEach((s, k) => { const h = s.filter(x => D.has(x)).length; g[k][0] += h; g[k][1] += s.length; g[k][2] += h > 0; });
      for (let x = 1; x <= C.M; x++) {
        const d = D.has(x) ? 1 : 0;
        [[rp, c.rep[x]], [wk, w[x]]].forEach(([o, k]) => { o[k] = o[k] || [0, 0]; o[k][0] += d; o[k][1]++; });
        if (c.rep[x]) { un[0] += d; un[1]++; }
      }
    }
    return { g, rp, wk, un, q: L() - from };
  }

  function draw() {
    const n = L();
    let i = S.p == null ? n : R.findIndex(r => r.p === S.p);
    if (i < 2) i = n;
    const c = calc(i), D = drawn(i), W = week(i), next = i === n, T = stats(S.win === 0 ? n : S.win);
    const per = p => typeof fmtP === 'function' ? fmtP(p) : p;
    const base = 100 * (C.N + (G === 'm6' ? 1 : 0)) / C.M;
    const cols = `grid-template-columns:repeat(${C.N * 2},1fr)`;
    const hits = s => D ? s.filter(x => D.has(x)).length : 0;
    const opt = [`<option value="" ${next ? 'selected' : ''}>下一期 ${full(R.next)}</option>`];
    for (let j = n - 1; j >= 2; j--) opt.push(`<option value="${R[j].p}" ${i === j ? 'selected' : ''}>${full(R[j].t)} 第 ${per(R[j].p)} 期</option>`);

    const reps = range(C.N + 1).reverse().map(k => {
      const a = []; for (let x = 1; x <= C.M; x++) if (c.rep[x] === k) a.push(x);
      if (!a.length) return '';
      return `<div class="as-rep"><b>${k} 組</b><div><div class="as-balls">${a.map(x => cell(x, i, D, W.w[x], c.all[x])).join('')}</div>
        ${D ? `<div class="as-note">${a.length} 顆開 ${hits(a)} 顆</div>` : ''}</div></div>`;
    }).join('');

    const by = {}; for (let x = 1; x <= C.M; x++) (by[W.w[x]] = by[W.w[x]] || []).push(x);
    const weekRows = Object.keys(by).map(Number).sort((a, b) => b - a).map(k =>
      `<div class="as-rep"><b>${k} 次</b><div class="as-balls">${by[k].map(x => cell(x, i, D)).join('')}</div></div>`).join('');

    const hist = [];
    for (let j = n - 1; j >= Math.max(2, n - S.list); j--) {
      const q = calc(j), d = drawn(j), h = q.groups.map(s => s.filter(x => d.has(x)).length);
      const u = [...d].filter(x => q.rep[x]).length;
      hist.push(`<tr class="${j === i ? 'sel' : ''}" onclick="__as('p',${R[j].p})"><td><b>${md(R[j].t)}</b></td>
        <td>${R[j].n.map(f2).join(' ')}${R[j].e ? `<br><span class="as-note">特 ${f2(R[j].e)}</span>` : ''}</td>
        ${h.map(v => `<td class="${v ? (v > 1 ? 'as-hi' : '') : 'as-z'}">${v}</td>`).join('')}<td><b>${u}</b></td></tr>`);
    }
    const seg = (k, arr) => `<div class="as-seg">${arr.map(([v, t]) => `<button class="${S[k] === v ? 'on' : ''}" onclick="__as('${k}',${v})">${t}</button>`).join('')}</div>`;
    const rate = (o, name, nums) => Object.keys(o).map(Number).map(k => [k, ...o[k]]).sort((a, b) => b[1] / b[2] - a[1] / a[2] || b[2] - a[2])
      .map(([k, a, b]) => `<tr><td><b>${k} ${name}</b></td><td>${a}/${b}${b < 30 ? '<span class="as-note"> 少</span>' : ''}</td><td><b>${pct(a, b)}</b></td><td class="as-note" style="text-align:left">${(nums(k) || []).map(f2).join(' ') || '—'}</td></tr>`).join('');
    const repNums = k => range(C.M + 1).slice(1).filter(x => c.rep[x] === k);
    const leg = `<div class="as-leg"><span class="as-n s1">加</span><span class="as-n s2">減</span><span class="as-n s3">加減都有</span>${D ? `<span class="as-note">深色＝有開出${G === 'm6' ? '，黑框＝特別號' : ''}</span>` : ''}</div>`;
    const who = next ? '下一期' : md(timeOf(i));

    el.innerHTML = `<style>${CSS}</style><div class="as-wrap">
      <div class="card"><h3>➕➖ 加減法查詢</h3>
        <div class="as-nav"><button onclick="__as('step',-1)" ${i <= 2 ? 'disabled' : ''} aria-label="前一期">◀</button>
          <select onchange="__as('p',this.value)" aria-label="選擇期數">${opt.join('')}</select>
          <button onclick="__as('step',1)" ${next ? 'disabled' : ''} aria-label="後一期">▶</button></div>
        <div class="as-src"><b>前一期 ${md(R[i - 1].t)}</b><div class="as-balls">${c.A.map(x => cell(x)).join('')}</div>
          <b>再前一期 ${md(R[i - 2].t)}</b><div class="as-balls">${c.B.map(x => cell(x)).join('')}</div>
          ${D ? `<b>這期開出</b><div class="as-balls">${R[i].n.map(x => cell(x, i, D)).join('')}${R[i].e ? cell(R[i].e, i, D) : ''}</div>` : ''}</div>
      </div>
      <div class="card"><h3>🎯 ${who} 的${C.unit}組號碼</h3>${leg}
        ${c.groups.map((s, k) => `<div class="as-g"><div class="as-h"><span>第 ${k + 1} 顆 <b>${f2(c.A[k])}</b> 加減</span>${D ? `<b class="${hits(s) ? 'as-hi' : 'as-z'}">中 ${hits(s)}</b>` : `<span class="as-note">${s.length} 顆</span>`}</div>
          <div class="as-row" style="${cols}">${s.map(x => cell(x, i, D, null, c.sg[k][x])).join('')}</div>
          ${S.calc ? `<div class="as-calc">${c.B.map(b => { const a = c.A[k], u = a + b; return `${f2(a)}＋${f2(b)}＝${u > C.M ? `${u}→${f2(u - C.M)}` : f2(u)}，${f2(a)}−${f2(b)}＝${a === b ? '0（不算）' : f2(Math.abs(a - b))}`; }).join('<br>')}</div>` : ''}</div>`).join('')}
        <button class="btn btn-gray" style="margin-top:8px;font-size:.78rem;padding:7px 12px" onclick="__as('calc')">${S.calc ? '收起算式' : '看算式'}</button>
      </div>
      <div class="card"><h3>🔁 重複幾組</h3><div class="as-note">同一顆出現在幾組裡。小字＝本週累計次數。顏色把各組合起來看：有的組用加、有的組用減，也算「都有」。</div>${leg}${reps}</div>
      <div class="card"><h3>📅 本週累計次數</h3><div class="as-note">${md(monday(timeOf(i)))}（一）到 ${md(timeOf(i))} 共 ${W.c} 期，每顆被算出來幾次（不是實際開出次數）。</div>${weekRows}</div>
      <div class="card"><h3>📜 每期中幾顆</h3>${seg('list', [[10, '10 期'], [30, '30 期'], [100, '100 期']])}
        <table class="as-hist"><thead><tr><th>日期</th><th>開獎</th>${range(C.N).map(k => `<th>組${k + 1}</th>`).join('')}<th>合計</th></tr></thead><tbody>${hist.join('')}</tbody></table>
        <div class="as-note" style="margin-top:6px">合計＝開出的號碼有幾顆落在任一組。點一列可以看那期的完整號碼。</div></div>
      <div class="card"><h3>📊 開獎率</h3>${seg('win', [[10, '10 期'], [30, '30 期'], [100, '100 期'], [0, '全部']])}
        <div class="as-note">統計 ${T.q} 期，隨機約 <b>${base.toFixed(1)}%</b>。「少」＝不到 30 顆，容易忽高忽低。</div>
        <table><thead><tr><th>組別</th><th>開出</th><th>開獎率</th><th>有中的期數</th></tr></thead><tbody>
          ${T.g.map((a, k) => `<tr><td><b>第 ${k + 1} 組</b></td><td>${a[0]}/${a[1]}</td><td><b>${pct(a[0], a[1])}</b></td><td>${a[2]}/${T.q}</td></tr>`).join('')}
          <tr><td><b>${C.unit}組合起來</b></td><td>${T.un[0]}/${T.un[1]}</td><td><b>${pct(T.un[0], T.un[1])}</b></td><td>—</td></tr></tbody></table>
        <h3 style="margin:16px 0 4px">重複組數（高到低）</h3>
        <table><thead><tr><th>重複</th><th>開出</th><th>開獎率</th><th style="text-align:left">${who}的號碼</th></tr></thead><tbody>${rate(T.rp, '組', repNums)}</tbody></table>
        <h3 style="margin:16px 0 4px">本週累計次數（高到低）</h3>
        <table><thead><tr><th>累計</th><th>開出</th><th>開獎率</th><th style="text-align:left">${who}的號碼</th></tr></thead><tbody>${rate(T.wk, '次', k => by[k])}</tbody></table>
      </div>
      <div class="card as-note"><b>算法</b>：前一期的第 N 顆（由小到大），加、減再前一期的每一顆。超過 ${C.M} 減 ${C.M}，負數去負號，0 和重複不算。
        ${G === 'm6' ? '加減只用主 6 碼；有沒有開含特別號。下期日期照二、四、六推算。' : ''}${G === 'f5' ? '日期都是台灣日期。' : ''}
        這頁整理過去的開獎，僅供參考，不構成任何選號建議。</div>
    </div>`;
  }

  window.__as = function (k, v) {
    if (k === 'step') {
      const i = S.p == null ? L() : R.findIndex(r => r.p === S.p), j = Math.max(2, i + v);
      S.p = j >= L() ? null : R[j].p;
    } else if (k === 'p') {
      S.p = v ? +v : null;
      if (typeof v === 'number') window.scrollTo({ top: el.offsetTop, behavior: 'smooth' });
    } else if (k === 'calc') S.calc = !S.calc;
    else S[k] = v;
    draw();
  };
  window.renderAddsub = function (e, game) {
    el = e; load(game);
    if (R.length < 3) { e.innerHTML = '<div class="empty">開獎資料不足</div>'; return; }
    draw();
  };
  window.addEventListener('load', () => { if (location.hash === '#addsub' && typeof window.go === 'function') window.go('addsub'); });
})();
