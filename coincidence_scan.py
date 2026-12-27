#!/usr/bin/env python3
"""巧合雷達：掃三彩種最近的開獎，找出「有趣的巧合」，輸出 data_coinc.js 給三個網頁的「🎲 巧合」分頁。

2026-12-12 鈞洋要求：「把這些發現放在我們三個系統上面，方便我可以去參考發現其中有趣的巧合」。

定位（不可改）：**描述性，不是預測**。每條巧合都附「純隨機大約每幾期出現一次」，
讓人一眼分辨「真的少見」與「本來就常發生」。不進選號、不改 sfg、不構成任何選號建議。
研究型結論只認 BACKTEST_REGISTRY.md 事前註冊的檢定（目前 §10 C1）。

用法：
    python3 coincidence_scan.py            # 產生 data_coinc.js，有變動就 commit＋push
    python3 coincidence_scan.py --no-push  # 只產生檔案（測試用）
由 update_all.sh 在三個 fetch 之後呼叫。

日期口徑：539、六合的 dt 是台灣日期；F5 的 dt 是美國日期，台灣日期＝dt＋1（台灣早上約 10:30 公布）。
六合「有沒有出現」口徑含特別號（CLAUDE.md），兌獎口徑不在本檔使用。
"""
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from math import comb

HOME = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HOME, "data_coinc.js")
RECENT = 30                 # 每彩種列最近幾期
MAX_ODDS = 20               # 「巧合」門檻：純隨機每期機率 ≤ 1/20 才列（號碼＝日期例外，鈞洋點名要看）
MC_N = 60000                # 機率用 Monte Carlo 估，固定種子 ⇒ 每次結果相同
TRACK_FROM = "2026-12-13"   # C1 往後追蹤起點（BACKTEST_REGISTRY §10）

GAMES = {
    "539": dict(name="今彩 539", file="data_539.js", M=39, K=5, special=False, tw_shift=0,
                zones=[(1, 9), (10, 19), (20, 29), (30, 39)]),
    "f5": dict(name="加州天天樂 F5", file="data_f5.js", M=39, K=5, special=False, tw_shift=1,
               zones=[(1, 9), (10, 19), (20, 29), (30, 39)]),
    "m6": dict(name="六合彩", file="data_m6.js", M=49, K=6, special=True, tw_shift=0,
               zones=[(1, 9), (10, 19), (20, 29), (30, 39), (40, 49)]),
}

# ── §10 C1 全歷史結果（2026-12-12 執行，事前註冊後才算；配對 5,781 日，2008-01-02～2026-12-11）──
C1_HIST = dict(
    n=5781, span="2008-01-02～2026-12-11",
    a=dict(obs=0.6501, exp=0.6410, p=0.331),
    b=dict(obs=0.5214, exp=0.5167, p=0.479),
    c=dict(obs=1.8455, exp=1.8311, p=0.222),
    d=dict(obs=0.1180, exp=0.1140, p=0.339),
    ctrl="陰性對照（539 開完之後才開的 F5）四項 p＝0.143／0.279／0.841／0.099，同樣都不顯著",
    best="歷史最多一次撞 4 碼：2022-06-30（10、16、24、34）；撞 3 碼共 60 次（隨機平均 56 次）",
)

# 事後挑出、未經註冊的「觀察中」項目：只列不判，舊資料不算證據
WATCH = [
    dict(game="539", title="每月 11 號：25+38、38+39、15+29 常同期開",
         note="2008～2026 共 191 期各 10 次（平均每組 2.6 次）。三組同時到 10 次在隨機世界約 0.1%，"
              "但這是看完資料才挑出的指標，只能從現在起觀察。"),
    dict(game="539", title="每月 12 號偏少開連號",
         note="188 期只有 33.0% 有連號（平常 43.6%）。同樣是事後挑出的，31 天×十幾種指標總會有一個極端。"),
    dict(game="f5", title="台灣每月 12 號也偏少開連號",
         note="227 期 38.3%（平常 43.6%），隨機約 6% 機率；跟 539 同一天偏少，比較像巧合。"),
]


def load_rec(fname):
    s = open(os.path.join(HOME, fname), encoding="utf-8").read()
    m = re.search(r"const BASE_REC = \[(.*?)\n\];?", s, re.DOTALL)
    body = re.sub(r"(\b[a-z]\w*\b):", r'"\1":', m.group(1).strip().rstrip(","))
    recs = json.loads("[" + body + "]")
    recs = [r for r in recs if r.get("dt")]
    recs.sort(key=lambda r: (r["dt"], r["p"]))
    return recs


def tw_date(r, g):
    d = date.fromisoformat(r["dt"]) + timedelta(days=GAMES[g]["tw_shift"])
    return d


def codes(r, g):
    """「有沒有出現」口徑的號碼集合：六合含特別號"""
    s = set(r["n"])
    if GAMES[g]["special"] and r.get("e"):
        s.add(r["e"])
    return s


def label(r, g):
    return r.get("draw") or str(r["p"])


# ── 單期結構巧合（判定函式：輸入主號排序清單＋該期資訊，回傳描述或 None）──
def run_len(n):
    best = cur = 1
    for a, b in zip(n, n[1:]):
        cur = cur + 1 if b - a == 1 else 1
        best = max(best, cur)
    return best


def zones_hit(n, zones):
    return sum(any(lo <= x <= hi for x in n) for lo, hi in zones)


def checks(g):
    cfg = GAMES[g]
    Z = cfg["zones"]
    nz = len(Z)
    return [
        ("run3", "三連號以上", lambda n: run_len(n) >= 3,
         lambda n: "開出 %d 連號" % run_len(n)),
        ("tail3", "同尾 3 碼以上", lambda n: max(Counter(x % 10 for x in n).values()) >= 3,
         lambda n: "尾 %d 開了 %d 碼" % max(((t, c) for t, c in Counter(x % 10 for x in n).items()), key=lambda tc: tc[1])),
        ("allodd", "全單", lambda n: all(x % 2 for x in n), lambda n: "%d 碼全是單數" % len(n)),
        ("alleven", "全雙", lambda n: all(x % 2 == 0 for x in n), lambda n: "%d 碼全是雙數" % len(n)),
        ("zones", "只開 %d 區以內" % (nz - 2), lambda n: zones_hit(n, Z) <= nz - 2,
         lambda n: "%d 區裡只開了 %d 區" % (nz, zones_hit(n, Z))),
    ]


def mc_struct(g):
    """每種結構巧合的單期機率（Monte Carlo，固定種子）"""
    cfg = GAMES[g]
    rnd = random.Random(f"coinc-{g}")
    cnt = Counter()
    sums = []
    for _ in range(MC_N):
        n = sorted(rnd.sample(range(1, cfg["M"] + 1), cfg["K"]))
        sums.append(sum(n))
        for key, _, f, _ in checks(g):
            if f(n):
                cnt[key] += 1
    sums.sort()
    lo, hi = sums[int(MC_N * 0.02)], sums[int(MC_N * 0.98)]
    return {k: cnt[k] / MC_N for k, *_ in checks(g)}, lo, hi


def hyp_ge(k, M, a, b):
    """兩組獨立抽號（M 選 a、M 選 b）交集 ≥k 的精確機率（超幾何）"""
    return sum(comb(a, j) * comb(M - a, b - j) for j in range(k, min(a, b) + 1)) / comb(M, b)


def both_in(M, K):
    """兩個指定號碼同時出現在 M 選 K 的機率"""
    return comb(M - 2, K - 2) / comb(M, K)


def odds_text(p):
    if p <= 0:
        return "極罕見"
    n = 1 / p
    if n >= 1000:
        return "隨機約每 %s 期一次" % format(round(n, -2), ",.0f")
    if n >= 100:
        return "隨機約每 %d 期一次" % round(n, -1)
    return "隨機約每 %d 期一次" % round(n)


def p_overlap_ge(k, a_set_size, b_pool, b_size, a_pool, trials=MC_N, seed="ov"):
    rnd = random.Random(seed)
    hit = 0
    for _ in range(trials):
        A = set(rnd.sample(range(1, a_pool + 1), a_set_size))
        B = set(rnd.sample(range(1, b_pool + 1), b_size))
        hit += len(A & B) >= k
    return hit / trials


def scan_game(g, recs, all_recs):
    cfg = GAMES[g]
    probs, s_lo, s_hi = mc_struct(g)
    items = []
    start = max(0, len(recs) - RECENT)
    p_day = cfg["K"] / cfg["M"] if not cfg["special"] else 7 / 49
    for i in range(start, len(recs)):
        r = recs[i]
        n = sorted(r["n"])
        d = tw_date(r, g)
        base = dict(date=d.isoformat(), draw=label(r, g), nums=n, e=r.get("e"))
        found = []
        # 日期型（鈞洋點名：12 號開 12）
        cs = codes(r, g)
        if d.day in cs:
            found.append(dict(kind="date", tag="號碼＝日期", text="%d 號開出 %02d" % (d.day, d.day),
                              odds=odds_text(p_day), p=p_day))
        if d.month != d.day and d.month in cs and d.day in cs:
            pm = both_in(cfg["M"], cfg["K"] + (1 if cfg["special"] else 0))
            found.append(dict(kind="date", tag="月＋日都開", text="%d/%d 同時開出 %02d、%02d" % (d.month, d.day, d.month, d.day),
                              odds=odds_text(pm), p=pm))
        if d.month == d.day:
            found.append(dict(kind="date", tag="同號日", text="%d/%d 同號日" % (d.month, d.day), odds="", p=1 / 30))
        # 結構型
        for key, tag, f, desc in checks(g):
            if f(n) and probs[key] <= 1 / MAX_ODDS:
                found.append(dict(kind="struct", tag=tag, text=desc(n), odds=odds_text(probs[key]), p=probs[key]))
        sm = sum(n)
        if sm <= s_lo or sm >= s_hi:
            found.append(dict(kind="struct", tag="和值極端", text="%d 碼合計 %d（%s）" % (len(n), sm, "特別小" if sm <= s_lo else "特別大"),
                              odds=odds_text(0.02), p=0.02))
        # 序列型：連莊（與上一期重複）
        if i > 0:
            prev = set(recs[i - 1]["n"])
            rep = sorted(set(n) & prev)
            k = len(rep)
            if k >= 3:
                pr = hyp_ge(k, cfg["M"], cfg["K"], cfg["K"])
                found.append(dict(kind="seq", tag="連莊 %d 碼" % k, text="跟上一期重複 " + "、".join("%02d" % x for x in rep),
                                  odds=odds_text(pr), p=pr))
        # 期號型：期號末兩碼＝開出號碼（只列兩個以上才算少見）
        tail = int(str(r["p"])[-2:]) if str(r.get("p", "")).isdigit() else None
        if tail and tail in cs and tail == d.day:
            found.append(dict(kind="seq", tag="期號＝日期＝號碼", text="第 %s 期、%d 號、開出 %02d" % (label(r, g), d.day, tail),
                              odds=odds_text(p_day / 30), p=p_day / 30))
        for f_ in found:
            items.append({**base, **f_})
    items.sort(key=lambda x: (x["date"], x["p"]), reverse=True)
    return dict(name=cfg["name"], items=items, recent=RECENT,
                last=dict(date=tw_date(recs[-1], g).isoformat(), draw=label(recs[-1], g)))


def cross(recs):
    """跨彩種：同一個台灣日期"""
    by = {g: {} for g in GAMES}
    for g in GAMES:
        for r in recs[g]:
            by[g][tw_date(r, g).isoformat()] = r
    days = sorted(set(by["539"]) | set(by["f5"]) | set(by["m6"]))[-45:]
    p_f5_539 = {k: hyp_ge(k, 39, 5, 5) for k in (2, 3)}
    p_539_m6 = {k: p_overlap_ge(k, 5, 49, 7, 39, seed=f"m6-{k}") for k in (2, 3)}
    rnd = random.Random("tri")
    tri_hit = 0
    for _ in range(MC_N):
        A = set(rnd.sample(range(1, 40), 5)); B = set(rnd.sample(range(1, 40), 5)); C = set(rnd.sample(range(1, 50), 7))
        tri_hit += bool(A & B & C)
    p_tri = tri_hit / MC_N
    rows = []
    for d in days:
        a, b, c = by["f5"].get(d), by["539"].get(d), by["m6"].get(d)
        row = dict(date=d, f5=a and dict(draw=label(a, "f5"), nums=sorted(a["n"])),
                   s539=b and dict(draw=label(b, "539"), nums=sorted(b["n"])),
                   m6=c and dict(draw=label(c, "m6"), nums=sorted(c["n"]), e=c.get("e")), notes=[])
        if a and b:
            ov = sorted(set(a["n"]) & set(b["n"]))
            row["f5_539"] = ov
            if len(ov) >= 2:
                row["notes"].append(dict(tag="早上 F5 → 晚上 539 撞 %d 碼" % len(ov), text="、".join("%02d" % x for x in ov),
                                         odds=odds_text(p_f5_539[min(len(ov), 3)])))
        if b and c:
            ov = sorted(set(b["n"]) & codes(c, "m6"))
            row["s539_m6"] = ov
            if len(ov) >= 2:
                row["notes"].append(dict(tag="539 × 六合 同晚撞 %d 碼" % len(ov), text="、".join("%02d" % x for x in ov),
                                         odds=odds_text(p_539_m6[min(len(ov), 3)])))
        if a and b and c:
            tri = sorted(set(a["n"]) & set(b["n"]) & codes(c, "m6"))
            if tri:
                row["notes"].append(dict(tag="三彩種同一天都開", text="、".join("%02d" % x for x in tri), odds=odds_text(p_tri).replace("期", "個同開日")))
        rows.append(row)
    rows.reverse()
    return rows


def c1_track(recs):
    """§10 C1 往後追蹤：TRACK_FROM 起的配對日"""
    f5 = {tw_date(r, "f5").isoformat(): set(r["n"]) for r in recs["f5"]}
    pairs = [(r["dt"], f5[r["dt"]], set(r["n"])) for r in recs["539"] if r["dt"] >= TRACK_FROM and r["dt"] in f5]
    n = len(pairs)
    ov = [len(a & b) for _, a, b in pairs]
    return dict(n=n, target=200, mean=(sum(ov) / n) if n else None, exp=0.6410,
                ge1=(sum(x >= 1 for x in ov) / n) if n else None, ge1_exp=0.5167)


def main():
    # 2026-12-12：順便產生「📅 每週」分頁資料（weekly_scan.py），雲端 workflow 不用改
    try:
        import weekly_scan
        wk_changed = weekly_scan.build()
    except Exception as e:  # 每週統計壞掉不可拖垮巧合雷達
        print("⚠️ 每週統計失敗：", e)
        wk_changed = False
    # 2026-12-26：「📐 規律」分頁資料（rule_watch.py），同樣由這裡帶，雲端也會更新；通知另由 update_all.sh 在 Mac 發
    try:
        import rule_watch
        wk_changed = rule_watch.build() or wk_changed
    except Exception as e:
        print("⚠️ 規律追蹤失敗：", e)
    recs = {g: load_rec(GAMES[g]["file"]) for g in GAMES}
    out = dict(
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
        games={g: scan_game(g, recs[g], recs) for g in GAMES},
        cross=cross(recs),
        studies=[dict(id="C1", title="早上 F5 → 晚上 539：早上開的號碼，晚上會不會跟著開？",
                      registered="2026-12-12（BACKTEST_REGISTRY §10，看結果前先登記）",
                      hist=C1_HIST, track=c1_track(recs),
                      verdict="四項全部與隨機無異（門檻 p<0.0125），跟事前預期一致：兩邊是不同國家、不同機器的獨立開獎。")],
        watch=WATCH,
    )
    # 2026-12-13：「📅 今天的巧合」——以開獎日為主角（coinc_today.py）
    try:
        import coinc_today
        out["today"] = coinc_today.build(GAMES, recs, {g: out["games"][g]["items"] for g in GAMES})
    except Exception as e:  # 壞掉不可拖垮巧合雷達
        print("⚠️ 今天的巧合失敗：", e)
    js = ("// 巧合雷達資料，由 coincidence_scan.py 產生，請勿手改\n"
          "// 描述性統計，不是預測，不構成任何選號建議\n"
          "window.COINC = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    strip = lambda s: re.sub(r'"generated":"[^"]*",', "", s)
    coinc_changed = strip(old) != strip(js)
    if not coinc_changed:
        print("巧合雷達：沒有變動")
        if not wk_changed:
            return
    else:
        open(OUT, "w", encoding="utf-8").write(js)
    n_items = sum(len(v["items"]) for v in out["games"].values())
    if coinc_changed: print("巧合雷達：已更新 data_coinc.js（%d 條單期巧合、%d 天跨彩種）" % (n_items, len(out["cross"])))
    if "--no-push" in sys.argv:
        return
    try:
        subprocess.run(["git", "add", "data_coinc.js", "data_weekly.js", "data_rules.js", "order_539.json"], cwd=HOME, check=True)
        subprocess.run(["git", "commit", "-m", "巧合雷達更新 " + out["generated"]], cwd=HOME, check=True, capture_output=True)
        subprocess.run(["git", "push"], cwd=HOME, check=True, capture_output=True)
        print("巧合雷達：已推上線")
    except subprocess.CalledProcessError as e:
        print("⚠️ 巧合雷達 git 失敗：", (e.stderr or b"").decode(errors="ignore")[:300])


if __name__ == "__main__":
    main()
