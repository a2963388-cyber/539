// 📐 規律分頁（今彩539、天天樂、六合彩共用）— 2026-12-26
// 資料來自 data_rules.js（rule_watch.py 產生，每次有新開獎就重算）。描述近期走勢，不是預測，不構成任何選號建議。
(function () {
  const f2 = n => String(n).padStart(2, '0');
  const md = s => +s.slice(5, 7) + '/' + +s.slice(8, 10);
  const CSS = `
  .ru-wrap{display:flex;flex-direction:column;gap:14px}
  .ru-card{background:var(--card,#fff);border:1px solid var(--border,#e2e8f0);border-radius:12px;padding:14px 16px}
  .ru-card h3{margin:0 0 8px;font-size:1rem}
  .ru-note{font-size:.8rem;color:var(--muted,#475569);line-height:1.55}
  .ru-row{padding:9px 0;border-top:1px dashed var(--border,#e2e8f0)}
  .ru-row:first-of-type{border-top:none}
  .ru-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
  .ru-ball{display:inline-flex;align-items:center;justify-content:center;min-width:28px;height:28px;font-size:.82rem;font-weight:700;margin:2px;border-radius:50%;background:var(--bg,#f0f4f8)}
  .ru-ball.due{background:#16a34a;color:#fff}
  .ru-ball small{font-size:.62rem;margin-left:1px;opacity:.75}
  .ru-tag{font-size:.72rem;font-weight:700;border-radius:999px;padding:2px 8px;background:#dcfce7;color:#166534}
  .ru-tag.off{background:#fee2e2;color:#991b1b}
  .ru-ball.no{background:#fee2e2;color:#991b1b;border-radius:8px;padding:0 6px;white-space:nowrap}
  .ru-seq{display:inline-flex;gap:2px}
  .ru-seq i{width:10px;height:14px;border-radius:2px;background:var(--border,#cbd5e1)}
  .ru-seq i.on{background:#16a34a}
  `;
  const balls = (a, c) => a.map(n => `<span class="ru-ball ${c || ''}">${f2(n)}</span>`).join('');
  // 理由相同的號碼併成一列（條件尾數一次 3～5 顆），手機上才不會拉很長
  const group = list => {
    const by = {}, out = {};
    list.forEach(d => { const o = by[d.num] = by[d.num] || { num: d.num, ok: d.ok, w: [] }; o.w.push(d.why); });
    Object.values(by).sort((a, b) => a.num - b.num).forEach(o => (out[o.w.join('／')] = out[o.w.join('／')] || []).push(o));
    return Object.entries(out);
  };
  const gapName = r => r.gap === 1 ? `連續 ${r.run + 1} 期都開` : `每 ${r.gap} 期開一次`;

  window.renderRules = function (el, game) {
    const W = window.RULEWATCH, G = W && W.games[game];
    if (!G) { el.innerHTML = '<div class="ru-card">規律資料還沒載入，請重新整理。</div>'; return; }
    const rule = r => `<div class="ru-row"><div class="ru-head"><b>${r.name}</b>
        ${r.streak ? `<span class="ru-tag">連 ${r.streak} 期</span>` : offTag(r, '沒開')}
        <span class="ru-seq" title="近 10 期，左舊右新">${r.seq.map(x => `<i class="${x ? 'on' : ''}"></i>`).join('')}</span>
        <span class="ru-note">近 10 期中 ${r.hit} 期（隨機約 ${r.exp}）</span></div>
        <div>${balls(r.nums) || '<span class="ru-note">這期沒有對應號碼</span>'}</div></div>`;
    const log = e => {
      const p = [['斷了', e.broke], ['新規律', e.new], ['到期有開', e.hit], ['退燒', e.cool], ['先暫停', e.stop || []], ['放回來', e.back || []]].filter(x => x[1].length);
      return `<div class="ru-row"><b>${md(e.dt)}</b> 開 ${e.n.map(f2).join(' ')}${e.e ? ' 特' + f2(e.e) : ''}
        ${p.length ? p.map(x => `<div class="ru-note"><b>${x[0]}</b>：${x[1].join('、')}</div>`).join('') : '<div class="ru-note">沒有變化</div>'}</div>`;
    };
    const live = a => a.filter(r => !r.off);          // 斷 1 次就不顯示，連中 2 次才放回來（2027-01-01 鈞洋）
    const offTag = (r, t) => `<span class="ru-tag off">上次${t}</span>`;
    const keep = a => a.filter(x => !(G.drop || []).includes(x % 10));   // 不出尾數連得比較久時，那幾顆不顯示
    const none = t => `<div class="ru-note">${t}</div>`;
    el.innerHTML = `<style>${CSS}</style><div class="ru-wrap">
      <div class="ru-card"><h3>⏰ ${md(G.next)} 這期到期的號碼</h3>
        ${G.due.length ? group(G.due).map(([w, v]) => `<div class="ru-head"><span>${balls(v.map(o => o.num), 'due')}</span><span class="ru-note">${w}</span></div>`).join('') : none('這期沒有到期號碼。')}
        ${G.top.length ? `<h3 style="margin-top:12px">多條規律同時點到</h3><div>${G.top.map(t => `<span class="ru-ball">${f2(t.num)}<small>×${t.v}</small></span>`).join('')}</div>` : ''}</div>
      <div class="ru-card"><h3>📐 每期都有對應號碼的規律</h3>${none(`下面是 ${md(G.next)} 這期的號碼。至少開出一顆就算有中，綠格＝有中。只列還在連續的，斷 1 次就拿掉，連中 2 次才放回來。`)}${live(G.rules).map(rule).join('') || none('目前沒有連續中的。')}</div>
      <div class="ru-card"><h3>🔁 固定間隔</h3>${none('同一個號碼最近兩次間隔一樣，照同樣間隔算下一次。')}
        ${G.gaps.length ? G.gaps.map(r => `<div class="ru-row ru-head"><span class="ru-ball">${f2(r.num)}</span><b>${gapName(r)}</b><span class="ru-note">${r.dates.map(md).join(' → ')}，下次 <b>${md(r.due)}</b></span></div>`).join('') : none('目前沒有。')}</div>
      <div class="ru-card"><h3>🔗 開 A 之後開 B</h3>
        ${live(G.pairs).length ? live(G.pairs).map(r => `<div class="ru-row ru-head"><b>${f2(r.x)} 開出後第 ${r.k} 期開 ${f2(r.y)}</b><span class="ru-note">近 30 期 ${r.tot} 次中 ${r.hit} 次${r.due ? `，下次 <b>${md(r.due)}</b>` : `，等 ${f2(r.x)} 開出`}</span></div>`).join('') : none('目前沒有。')}</div>
      ${live(G.conds || []).length ? `<div class="ru-card"><h3>🧩 符合條件才看的號碼</h3>${none('平常不看，條件成立的那一期才到期。綠格＝那次有中。' + (game === '539' ? '「落球第幾顆」是開出的先後順序，其他規律的第幾顆是由小到大。' : ''))}
        ${live(G.conds).map(r => `<div class="ru-row"><div class="ru-head"><b>${r.name}</b>
          ${r.streak ? `<span class="ru-tag">連中 ${r.streak} 次</span>` : offTag(r, '沒中')}
          <span class="ru-seq" title="近 10 次，左舊右新">${r.seq.map(x => `<i class="${x ? 'on' : ''}"></i>`).join('')}</span>
          <span class="ru-note">近 ${r.tot} 次中 ${r.hit} 次（隨機約 ${r.exp}）</span></div>
          ${r.due ? `<div class="ru-head"><span class="ru-note"><b>${md(r.due)} 到期</b></span><span>${balls(r.nums, 'due')}</span></div>` : `<div class="ru-note">${r.wait}</div>`}
          ${r.last.map(x => `<div class="ru-note">${md(x.dt)} 看${x.nums.length === 1 ? ' ' + f2(x.nums[0]) : '尾 ' + x.nums[0] % 10}：${x.ok.length ? '✓ 開 ' + x.ok.map(f2).join(' ') : '✗ 沒開'}</div>`).join('')}</div>`).join('')}</div>` : ''}
      ${G.wins && live(G.wins.rules).length ? `<div class="ru-card"><h3>⏳ 幾期內會開的號碼</h3>${none('條件成立後，期限內開出任何一顆就算準，開出就結束。第幾顆是由小到大。綠格＝那次有中。')}
        ${live(G.wins.rules).map(r => `<div class="ru-row"><div class="ru-head"><b>${r.name}</b>
          ${r.streak ? `<span class="ru-tag">準 ${r.streak} 次</span>` : offTag(r, '沒中')}
          <span class="ru-seq" title="近 10 次，左舊右新">${r.seq.map(x => `<i class="${x ? 'on' : ''}"></i>`).join('')}</span>
          <span class="ru-note">近 ${r.tot} 次中 ${r.hit} 次（隨機約 ${r.exp}）</span></div>
          ${r.open.length && keep(r.nums).length ? r.open.map(o => `<div class="ru-head"><span>${balls(keep(r.nums), 'due')}</span><span class="ru-note">${md(o.dt)} 成立，<b>${o.left === 1 ? `剩最後 1 期（${md(o.end)}）` : `剩 ${o.left} 期（到 ${md(o.end)}）`}</b></span></div>`).join('') : `<div class="ru-note">${r.wait}</div>`}
          ${r.last.map(x => `<div class="ru-note">${md(x.dt)}：${x.k ? `✓ 第 ${x.k} 期 ${md(x.hd)} 開 ${x.nums.map(f2).join(' ')}` : '✗ 都沒開'}</div>`).join('')}</div>`).join('')}</div>` : ''}
      ${G.avoid && G.avoid.rules.length ? `<div class="ru-card"><h3>🚫 不出的尾數</h3>${none(`反過來看：這些尾數近期照規律都沒開，只列還在連續的；開出來就拿掉，連 2 次沒開才放回來。跟規律牌衝突時，留連得比較久的那邊。綠格＝那次真的沒開。下面是 ${md(G.next)} 這期。`)}
        ${G.avoid.next.map(a => `<div class="ru-head"><span class="ru-ball no">尾 ${a.t}</span><span class="ru-note">${a.why.length} 條規律點到</span></div>`).join('') || none('這期沒有。')}
        ${live(G.avoid.rules).map(r => `<div class="ru-row"><div class="ru-head"><b>${r.name}</b>
          ${r.streak ? `<span class="ru-tag">連 ${r.streak} 次沒開</span>` : offTag(r, '有開')}
          <span class="ru-seq" title="近 10 次，左舊右新">${r.seq.map(x => `<i class="${x ? 'on' : ''}"></i>`).join('')}</span>
          <span class="ru-note">近 ${r.tot} 次沒開 ${r.hit} 次（隨機約 ${r.exp}）｜${r.tail === null ? r.wait : `這期 <b>尾 ${r.tail}</b>`}</span></div></div>`).join('')}</div>` : ''}
      ${G.nope && live(G.nope.rules).length ? `<div class="ru-card"><h3>⛔ 不出的號碼</h3>${none(`條件成立後，下一期看哪一顆不會開。任何一顆號碼本來每期就有約 ${game === 'm6' ? 86 : 87}% 不會開，所以很容易連很久。跟規律牌衝突只標出來，不拿掉規律牌。下面是 ${md(G.next)} 這期。`)}
        ${G.nope.next.map(a => `<div class="ru-head"><span class="ru-ball no">不出 ${f2(a.num)}</span><span class="ru-note">${a.why.length} 條規律點到${a.clash ? '｜⚠️ 跟規律牌衝突' : ''}</span></div>`).join('') || none('這期沒有。')}
        ${live(G.nope.rules).map(r => `<div class="ru-row"><div class="ru-head"><b>${r.name}</b><span class="ru-tag">連 ${r.streak} 次沒開</span>
          <span class="ru-seq" title="近 10 次，左舊右新">${r.seq.map(x => `<i class="${x ? 'on' : ''}"></i>`).join('')}</span>
          <span class="ru-note">近 ${r.tot} 次沒開 ${r.hit} 次（隨機約 ${r.exp}）｜${r.num === null ? r.wait : `這期 <b>${f2(r.num)}</b>`}</span></div></div>`).join('')}</div>` : ''}
      <div class="ru-card"><h3>📝 最近 10 期的變化</h3>${G.log.map(log).join('')}</div>
      <div class="ru-card"><div class="ru-note">這頁整理<b>近期走勢</b>，跟「🎯 選號」的 A/B/C/D 四組是分開的。斷了的規律不顯示，只在上面的「最近變化」記一行。
        規律是從很多種組合裡找出來的，${game === 'm6' ? '六合彩有沒有開含特別號，位置（第幾顆）只算主 6 碼；下期日期照二、四、六推算，當天沒開隔天就往後推，禮拜六沒開會順延到禮拜日（算同一期）。' : ''}近期常出現不代表下一期機率比較高，僅供參考，不構成任何選號建議。</div></div>
    </div>`;
  };

  // 「🏆 中獎追蹤」分頁用：規律到期號碼的中獎率
  window.ruleTrackCard = function (game) {
    const G = window.RULEWATCH && window.RULEWATCH.games[game], T = G && G.track;
    if (!T) return '';
    const pct = a => a[1] ? (100 * a[0] / a[1]).toFixed(1) + '%' : '—';
    const td = (x, b) => `<td style="text-align:center${b ? ';font-weight:700' : ''}">${x}</td>`;
    const line = (name, a) => `<tr><td>${name}</td>${td(a[1])}${td(a[0])}${td(pct(a), 1)}${td(T.rnd + '%')}</tr>`;
    const table = S => `<div style="overflow-x:auto"><table>
        <thead><tr><th>到期種類</th><th>到期顆數</th><th>開出</th><th>中獎率</th><th>隨機約</th></tr></thead>
        <tbody>${line('<b>全部</b>', S.all)}${line('固定間隔', S.gap)}${line('開 A 之後開 B', S.pair)}${S.cond && S.cond[1] ? line('符合條件', S.cond) : ''}</tbody></table></div>
      <div class="ru-note" style="margin-top:6px">有到期號碼的 ${S.days} 期裡，<b>${S.win} 期至少中一顆</b>（${pct([S.win, S.days])}），隨機約 ${S.winexp} 期。</div>`;
    const row = r => `<div class="ru-row"><div class="ru-head"><b>${md(r.dt)}</b>
        <span class="ru-note">開 ${r.n.map(f2).join(' ')}${r.e ? ' 特' + f2(r.e) : ''}</span>
        ${r.due.length ? `<span class="ru-tag ${r.due.some(d => d.ok) ? '' : 'off'}">${r.due.length} 顆中 ${r.due.filter(d => d.ok).length} 顆</span>` : '<span class="ru-note">這期沒有到期號碼</span>'}</div>
        ${group(r.due).map(([w, v]) => `<div class="ru-head"><span>${v.map(o => balls([o.num], o.ok ? 'due' : '')).join('')}</span><span class="ru-note">${v.some(o => o.ok) ? '✓ 開 ' + v.filter(o => o.ok).map(o => f2(o.num)).join(' ') : '✗ 沒開'}｜${w}</span></div>`).join('')}</div>`;
    const next = group(G.due);
    // 多條規律同時點到：按被點到的條數分開累計
    const K = G.toptrack;
    const vball = o => `<span class="ru-ball ${o.ok ? 'due' : ''}">${f2(o.num)}<small>×${o.v}</small></span>`;
    const ktable = S => `<div style="overflow-x:auto"><table>
        <thead><tr><th>被點到</th><th>顆數</th><th>開出</th><th>中獎率</th><th>隨機約</th></tr></thead>
        <tbody>${line('<b>全部</b>', S.all)}${line('4 條以上', S.v4)}${line('3 條', S.v3)}${line('2 條', S.v2)}</tbody></table></div>
      <div class="ru-note" style="margin-top:6px">${S.days} 期裡，<b>${S.win} 期至少中一顆</b>（${pct([S.win, S.days])}），隨機約 ${S.winexp} 期。</div>`;
    const krow = r => `<div class="ru-row"><div class="ru-head"><b>${md(r.dt)}</b>
        <span class="ru-note">開 ${r.n.map(f2).join(' ')}${r.e ? ' 特' + f2(r.e) : ''}</span>
        ${r.t.length ? `<span class="ru-tag ${r.t.some(d => d.ok) ? '' : 'off'}">${r.t.length} 顆中 ${r.t.filter(d => d.ok).length} 顆</span>` : '<span class="ru-note">這期沒有</span>'}</div>
        <div>${r.t.map(vball).join('')}</div></div>`;
    const topCard = !K ? '' : `<div class="card" style="border-top:4px solid #16a34a">
      <h3>🎯 多條規律同時點到 中獎率</h3>
      <div class="ru-note">同一顆號碼被 2 條以上規律點到。×3＝3 條點到，綠色＝有開出。</div>
      <div style="margin-top:8px"><b>⏳ ${md(G.next)} 等開獎</b></div>
      <div>${G.top.map(vball).join('') || '<span class="ru-note">這期沒有。</span>'}</div>
      <h3 style="margin-top:14px">正式紀錄（${md(T.start)} 起）</h3>
      ${K.live.days ? ktable(K.live) : '<div class="ru-note">還沒有開獎結果，開獎後自動結算。</div>'}
      ${K.rows.slice(0, 20).map(krow).join('')}
      ${K.rows.length > 20 ? `<details><summary class="ru-note" style="cursor:pointer">更早的 ${K.rows.length - 20} 期</summary>${K.rows.slice(20).map(krow).join('')}</details>` : ''}
      <h3 style="margin-top:14px">回推參考（${md(T.start)} 之前 ${K.back.draws} 期）</h3>
      ${ktable(K.back)}
      <div class="ru-note" style="margin-top:8px">回推只算系統自動判定的規律，不含人工保留的。${game === 'm6' ? '六合彩含特別號。' : ''}僅供參考，不構成任何選號建議。</div>
    </div>`;
    return `<style>${CSS}</style><div class="card" style="border-top:4px solid #2563eb">
      <h3>📐 規律到期號碼中獎率</h3>
      <div><b>⏳ ${md(G.next)} 等開獎</b></div>
      ${next.length ? next.map(([w, v]) => `<div class="ru-head"><span>${balls(v.map(o => o.num))}</span><span class="ru-note">${w}</span></div>`).join('') : '<div class="ru-note">這期沒有到期號碼。</div>'}
      <h3 style="margin-top:14px">正式紀錄（${md(T.start)} 起）</h3>
      ${T.live.days ? table(T.live) : '<div class="ru-note">還沒有開獎結果，開獎後自動結算。</div>'}
      ${T.rows.slice(0, 20).map(row).join('')}
      ${T.rows.length > 20 ? `<details><summary class="ru-note" style="cursor:pointer">更早的 ${T.rows.length - 20} 期</summary>${T.rows.slice(20).map(row).join('')}</details>` : ''}
      <h3 style="margin-top:14px">回推參考（${md(T.start)} 之前 ${T.back.draws} 期）</h3>
      ${table(T.back)}
      <details style="margin-top:6px"><summary class="ru-note" style="cursor:pointer">看最近 ${T.brows.length} 期回推明細</summary>${T.brows.map(row).join('')}</details>
      ${G.wins && G.wins.rules.length ? `<h3 style="margin-top:14px">⏳ 幾期內會開（12/28 起）</h3>
        ${G.wins.rules.filter(r => !r.off).map(r => r.open.filter(() => r.nums.some(x => !(G.drop || []).includes(x % 10))).map(o => `<div class="ru-head"><span>${balls(r.nums.filter(x => !(G.drop || []).includes(x % 10)))}</span><span class="ru-note">${r.name}｜剩 ${o.left} 期（到 ${md(o.end)}）</span></div>`).join('')).join('') || '<div class="ru-note">目前沒有在等的。</div>'}
        <div class="ru-note">${G.wins.tot ? `${G.wins.tot} 次裡 <b>準 ${G.wins.ok} 次</b>（${pct([G.wins.ok, G.wins.tot])}），隨機約 ${G.wins.exp} 次。` : '還沒有結果，開獎後自動結算。'}</div>
        ${G.wins.rows.slice(0, 20).map(r => `<div class="ru-row"><b>${md(r.end)}</b> <span class="ru-note">${r.name}｜${md(r.dt)} 成立，${r.k ? `✓ 第 ${r.k} 期開 ${r.nums.map(f2).join(' ')}` : '✗ 都沒開'}</span></div>`).join('')}` : ''}
      ${G.avoid && G.avoid.rules.length ? `<h3 style="margin-top:14px">🚫 不出的尾數（12/27 起）</h3>
        <div class="ru-head"><b>⏳ ${md(G.next)}</b>${G.avoid.next.map(a => `<span class="ru-ball no">尾 ${a.t}</span>`).join('') || '<span class="ru-note">這期沒有</span>'}</div>
        <div class="ru-note">${G.avoid.tot ? `${G.avoid.tot} 次裡 <b>${G.avoid.ok} 次真的沒開</b>（${pct([G.avoid.ok, G.avoid.tot])}），隨機約 ${G.avoid.exp} 次。` : '還沒有開獎結果，開獎後自動結算。'}</div>
        ${G.avoid.rows.slice(0, 20).map(r => `<div class="ru-row"><div class="ru-head"><b>${md(r.dt)}</b><span class="ru-note">開 ${r.n.map(f2).join(' ')}${r.e ? ' 特' + f2(r.e) : ''}</span></div>
          <div class="ru-note">${r.t.map(x => `尾 ${x.t} ${x.ok ? '✓ 沒開' : '✗ 有開'}`).join('｜')}</div></div>`).join('')}` : ''}
      ${G.nope && G.nope.rules.length ? `<h3 style="margin-top:14px">⛔ 不出的號碼（1/2 起）</h3>
        <div class="ru-head"><b>⏳ ${md(G.next)}</b>${G.nope.next.map(a => `<span class="ru-ball no">不出 ${f2(a.num)}</span>`).join('') || '<span class="ru-note">這期沒有</span>'}</div>
        <div class="ru-note">${G.nope.tot ? `${G.nope.tot} 次裡 <b>${G.nope.ok} 次真的沒開</b>（${pct([G.nope.ok, G.nope.tot])}），隨機約 ${G.nope.exp} 次。` : '還沒有開獎結果，開獎後自動結算。'}</div>
        ${G.nope.rows.slice(0, 20).map(r => `<div class="ru-row"><div class="ru-head"><b>${md(r.dt)}</b><span class="ru-note">開 ${r.n.map(f2).join(' ')}${r.e ? ' 特' + f2(r.e) : ''}</span></div>
          <div class="ru-note">${r.t.map(x => `${f2(x.num)} ${x.ok ? '✓ 沒開' : '✗ 有開'}`).join('｜')}</div></div>`).join('')}` : ''}
      <div class="ru-note" style="margin-top:8px">同一期同一顆被兩條規律點到只算一顆，分類各算一次。${game === 'm6' ? '六合彩含特別號。' : ''}回推只算當時系統自動判定的規律，不含後來人工保留的帶號（那些是看過結果才挑的，算進去會虛高）。僅供參考，不構成任何選號建議。</div>
    </div>${topCard}`;
  };

  // 網址帶 #rules、#track 直接開規律／中獎追蹤分頁
  window.addEventListener('load', () => {
    if (['#rules', '#track'].includes(location.hash) && typeof window.go === 'function') window.go(location.hash.slice(1));
  });
})();
