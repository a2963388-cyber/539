#!/usr/bin/env python3
"""巧合分頁「📅 今天的巧合」：以開獎日為主角的日期巧合統計，給 coincidence_scan.py 呼叫。

2026-12-13 鈞洋要求：「巧合那頁面改成當天開獎日的任何巧合可以分享事件，舉例明天 12/14 禮拜一，
巧合那頁面就放 12/14 禮拜一相關有趣的巧合統計資料」。

產出：每彩種預先算好「今天起 8 天」裡每個開獎日的卡片，網頁依當下台灣時間挑一天顯示
（當天是開獎日就顯示當天，晚上 22:00 後且已開出就換下一個開獎日）。內容：
  ① 歷年今天（同月同日）的開獎、② 號碼＝日期、③ 歷年今天最常開的號碼、
  ④ 這個星期幾最常開的號碼、⑤ 若當天已開：今天的號碼在歷年今天開過幾次＋當天的巧合
定位：**描述性，不是預測**。每個「最常開」都附「純隨機下 39 顆裡最多那顆也常到幾次」，
避免把「本來就會有人最多」誤看成規律。六合「有沒有出現」口徑含特別號。

資料：539 歷史只有期號 → 日期來自 dates_539.json（2026-12-13 由台彩官方 API 一次抓齊、與 BASE_REC 逐期核對一致）；
F5 dt 是美國日期，台灣日期＝dt＋1；新開的期數由 data_*.js 的 BASE_REC 補上。
"""
import json
import os
import random
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

HOME = os.path.dirname(os.path.abspath(__file__))
TW = timezone(timedelta(hours=8))
WD = "一二三四五六日"
DAYS_AHEAD = 8
MC = 4000

DRAW_DAYS = {"539": {0, 1, 2, 3, 4, 5}, "f5": {0, 1, 2, 3, 4, 5, 6}, "m6": {1, 3, 5}}


def m6_postponed(drawn, D):
    """六合禮拜六沒開 ⇒ 順延到禮拜日（2026-12-27）。drawn＝已開獎日期集合；D 是不是順延的那個禮拜日"""
    return D.weekday() == 6 and D - timedelta(days=1) not in drawn


def is_draw_day(g, drawn, D, today):
    if D in drawn:
        return True
    if g != "m6":
        return D.weekday() in DRAW_DAYS[g]
    if D.weekday() == 6:                      # 禮拜六過了還沒開，才把禮拜日當開獎日
        return D - timedelta(days=1) < today and m6_postponed(drawn, D)
    return D.weekday() in DRAW_DAYS[g] and D >= today   # 過了沒開的日子不放


def all_draws(g, base_rec, cfg):
    """全歷史（台灣日期）：[(date, nums_main, special)]，以台灣日期去重，BASE_REC 優先"""
    out = {}
    if g == "539":
        dates = json.load(open(os.path.join(HOME, "dates_539.json")))
        for r in json.load(open(os.path.join(HOME, "history_539.json"))):
            dt = dates.get(str(r["p"]))
            if dt:
                out[dt] = (sorted(r["n"]), None, str(r["p"]))
    else:
        for r in json.load(open(os.path.join(HOME, "history_%s.json" % g))):
            if r.get("dt"):
                d = date.fromisoformat(r["dt"]) + timedelta(days=cfg["tw_shift"])
                out[d.isoformat()] = (sorted(r["n"]), r.get("e"), r.get("draw") or str(r["p"]))
    for r in base_rec:
        d = date.fromisoformat(r["dt"]) + timedelta(days=cfg["tw_shift"])
        out[d.isoformat()] = (sorted(r["n"]), r.get("e"), r.get("draw") or str(r["p"]))
    return sorted((date.fromisoformat(k), *v) for k, v in out.items())


def codes(n, e, special):
    return set(n) | ({e} if special and e else set())


def exp_max(N, M, k, seed):
    """N 期裡，M 顆號碼中出現最多那顆的次數（隨機中位數），Monte Carlo"""
    if N == 0:
        return 0
    rnd = random.Random(seed)
    mx = []
    for _ in range(MC if N < 300 else 300):
        c = Counter()
        for _ in range(N):
            c.update(rnd.sample(range(1, M + 1), k))
        mx.append(max(c.values()))
    mx.sort()
    return mx[len(mx) // 2]


def card(g, cfg, draws, D, items_by_date):
    M, special = cfg["M"], cfg["special"]
    k = cfg["K"] + (1 if special else 0)
    p1 = k / M
    same = [x for x in draws if x[0].month == D.month and x[0].day == D.day and x[0] < D]
    today = next((x for x in draws if x[0] == D), None)
    wk = [x for x in draws if x[0].weekday() == D.weekday() and x[0] < D]

    # ① 歷年今天
    hist = [dict(y=x[0].year, wd=WD[x[0].weekday()], draw=x[3], n=x[1], e=x[2] if special else None) for x in reversed(same)]

    # ② 號碼＝日期
    datenums = []
    for v, why in ((D.day, "日"), (D.month, "月"), (D.month + D.day, "月＋日")):
        if 1 <= v <= M and v not in [d["n"] for d in datenums]:
            hit = [x[0].year for x in same if v in codes(x[1], x[2], special)]
            datenums.append(dict(n=v, why=why, hit=len(hit), years=hit[-6:], exp=round(len(same) * p1, 1)))

    # ③ 歷年今天最常開
    cs = Counter()
    for x in same:
        cs.update(codes(x[1], x[2], special))
    top_same = [dict(n=n, c=c) for n, c in sorted(cs.items(), key=lambda t: (-t[1], t[0]))[:5]]
    emax_same = exp_max(len(same), M, k, "same-%s-%d" % (g, len(same)))

    # ④ 星期幾
    cw = Counter()
    for x in wk:
        cw.update(codes(x[1], x[2], special))
    top_wk = [dict(n=n, c=c) for n, c in sorted(cw.items(), key=lambda t: (-t[1], t[0]))[:5]]
    cold_wk = [dict(n=n, c=cw.get(n, 0)) for n in sorted(range(1, M + 1), key=lambda n: (cw.get(n, 0), n))[:3]]
    emax_wk = exp_max(len(wk), M, k, "wk-%s-%d" % (g, len(wk)))

    out = dict(date=D.isoformat(), wd=WD[D.weekday()], md="%d/%d" % (D.month, D.day),
               same_n=len(same), first_year=same[0][0].year if same else None,
               hist=hist, datenums=datenums,
               top_same=top_same, same_mean=round(len(same) * p1, 1), same_max=emax_same,
               wk_n=len(wk), top_wk=top_wk, cold_wk=cold_wk, wk_mean=round(len(wk) * p1, 1), wk_max=emax_wk,
               samedig=D.month == D.day)

    if g == "m6" and D.weekday() == 6 and m6_postponed({x[0] for x in draws}, D):
        out["post"] = "%d/%d" % ((D - timedelta(days=1)).month, (D - timedelta(days=1)).day)

    # ⑤ 當天已開
    if today:
        tc = codes(today[1], today[2], special)
        echo = [dict(n=n, c=cs.get(n, 0)) for n in sorted(tc)]
        out["result"] = dict(draw=today[3], n=today[1], e=today[2] if special else None,
                             echo=echo, datehit=[d["n"] for d in datenums if d["n"] in tc],
                             items=items_by_date.get(D.isoformat(), []))
    return out


def build(games, base_recs, items_by_game):
    now = datetime.now(TW)
    t0 = now.date()
    res = {}
    for g, cfg in games.items():
        draws = all_draws(g, base_recs[g], cfg)
        ibd = defaultdict(list)
        for it in items_by_game[g]:
            ibd[it["date"]].append(dict(tag=it["tag"], text=it["text"], odds=it["odds"], p=it["p"]))
        drawn = {x[0] for x in draws}
        days = [t0 + timedelta(days=i) for i in range(-1, DAYS_AHEAD)]
        cards = [card(g, cfg, draws, D, ibd) for D in days if is_draw_day(g, drawn, D, t0)]
        res[g] = dict(span="%d～%d" % (draws[0][0].year, draws[-1][0].year), total=len(draws), cards=cards)
    return res
