#!/usr/bin/env python3
"""每週開出統計：三彩種「每個禮拜都有開出來的號碼」，輸出 data_weekly.js 給三個網頁的「📅 每週」分頁。

2026-12-12 鈞洋要求：「統計一下三個系統開獎號每一個禮拜都有開出來的號碼，把這些號碼放在系統裡面，一個禮拜統計一次」。

口徑：
- 一週＝台灣日期的星期一～星期日。539、六合的 dt 是台灣日期；F5 的 dt 是美國日期，台灣日期＝dt＋1
- 「有開出來」＝該週任一期開出就算；六合含特別號（CLAUDE.md「有沒有出現」口徑）
- **只統計已結束的完整週**（每週日中午過後把本週算進來）＝「一個禮拜統計一次」；本週進行中另列、不計入連續週數
- 連續週數＝從最近一個完整週往回數，連續每週都有開出的週數

定位：**描述性，不是預測**。附「純隨機下預期有幾個號碼能連這麼多週」，不進選號、不改 sfg。

用法：python3 weekly_scan.py [--no-push]；平常由 coincidence_scan.py 一起呼叫（雲端排程不用改 workflow）。
"""
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

TW = timezone(timedelta(hours=8))   # 雲端排程跑在 UTC，日期與「週日中午」一律用台灣時間

HOME = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HOME, "data_weekly.js")
WEEKS = 12          # 網頁表格顯示幾個完整週

GAMES = {
    "539": dict(name="今彩 539", file="data_539.js", M=39, K=5, special=False, tw_shift=0, min_streak=3),
    "f5": dict(name="加州天天樂 F5", file="data_f5.js", M=39, K=5, special=False, tw_shift=1, min_streak=3),
# min_streak＝連續幾週以上才列進「連續每週都開」（六合一週只開 2~3 期，連 3 週本來就少見，所以放寬到 2）
    "m6": dict(name="六合彩", file="data_m6.js", M=49, K=6, special=True, tw_shift=0, min_streak=2),
}


def load_rec(fname):
    s = open(os.path.join(HOME, fname), encoding="utf-8").read()
    m = re.search(r"const BASE_REC = \[(.*?)\n\];?", s, re.DOTALL)
    body = re.sub(r"(\b[a-z]\w*\b):", r'"\1":', m.group(1).strip().rstrip(","))
    return [r for r in json.loads("[" + body + "]") if r.get("dt")]


def full_recs(g):
    """全歷史（2026-12-16 鈞洋拍板：跟平均間隔同一個母體）：history_*.json＋BASE_REC，
    沿用 coinc_today.all_draws 的合併（台灣日期去重、BASE_REC 優先）。回傳的 dt 已是台灣日期。
    合併失敗就退回只用 BASE_REC（標 full=False）"""
    G = GAMES[g]
    base = load_rec(G["file"])
    try:
        import coinc_today
        rows = coinc_today.all_draws(g, base, {"tw_shift": G["tw_shift"]})
        return [dict(dt=d.isoformat(), n=n, e=e) for d, n, e, _ in rows], True
    except Exception as e:  # noqa: BLE001
        print("⚠️ 每週統計：全歷史合併失敗，退回近期資料：", e)
        return [dict(r, dt=(date.fromisoformat(r["dt"]) + timedelta(days=G["tw_shift"])).isoformat()) for r in base], False


def scan_game(g, today):
    G = GAMES[g]
    recs, has_full = full_recs(g)
    per_draw = (G["K"] + (1 if G["special"] else 0)) / G["M"]   # 單一號碼單期開出機率
    weeks = {}   # 週一日期 → {"draws": n, "nums": {號碼: 次數}}
    for r in recs:
        d = date.fromisoformat(r["dt"])   # full_recs 已換成台灣日期
        wk = d - timedelta(days=d.weekday())
        w = weeks.setdefault(wk, {"draws": 0, "nums": {}})
        w["draws"] += 1
        nums = list(r["n"]) + ([r["e"]] if G["special"] and r.get("e") else [])
        for n in nums:
            w["nums"][n] = w["nums"].get(n, 0) + 1

    this_monday = today - timedelta(days=today.weekday())
    # 2026-12-13 鈞洋要求週日就要看到本週：星期日中午後（F5 週日早上 10:30 已公布，539 週日不開，
    # 六合若禮拜六沒開、順延到今天，等開完才算）本週視為完整週，「本週進行中」改從下週一開始
    if today.weekday() == 6 and datetime.now(TW).hour >= 12 and today == datetime.now(TW).date():
        got = {r["dt"] for r in recs}
        wait = g == "m6" and today.isoformat() not in got and (today - timedelta(days=1)).isoformat() not in got
        if not wait:
            this_monday += timedelta(days=7)
    done = sorted([wk for wk in weeks if wk < this_monday], reverse=True)   # 已結束的週，新→舊
    # 中間停開整週（六合賽馬季空窗）也算一週：該週 0 期、沒有號碼 ⇒ 連續中斷
    if done:
        wk, full = done[0], []
        while wk >= done[-1]:
            full.append(wk)
            wk -= timedelta(days=7)
        done = full

    def wk_info(wk):
        w = weeks.get(wk, {"draws": 0, "nums": {}})
        return dict(start=wk.isoformat(), end=(wk + timedelta(days=6)).isoformat(),
                    draws=w["draws"], nums=sorted(w["nums"]), cnt={str(k): v for k, v in w["nums"].items()})

    # 每個號碼的連續週數＋純隨機機率
    streaks = []
    for n in range(1, G["M"] + 1):
        s, p = 0, 1.0
        for wk in done:
            w = weeks.get(wk)
            if not w or n not in w["nums"]:
                break
            s += 1
            p *= 1 - (1 - per_draw) ** w["draws"]
        if s >= G["min_streak"]:
            streaks.append(dict(n=n, weeks=s, p=p, since=done[s - 1].isoformat()))
    streaks.sort(key=lambda x: (-x["weeks"], x["n"]))
    for x in streaks:
        x["exp"] = round(G["M"] * x["p"], 2)   # 純隨機下預期有幾個號碼連這麼多週

    # ── 尾數（2026-12-16 鈞洋要求「放上連續週數都有開出的尾數」）──
    # 尾數 t 的號碼個數：1..M 中 n%10==t；單期開出該尾數的機率＝1−C(M−c,K')/C(M,K')（K'＝含特碼的出球數）
    from math import comb
    Kp = G["K"] + (1 if G["special"] else 0)
    tails = []
    for t in range(10):
        c = sum(1 for n in range(1, G["M"] + 1) if n % 10 == t)
        q = 1 - comb(G["M"] - c, Kp) / comb(G["M"], Kp)
        has = [any(n % 10 == t for n in weeks.get(wk, {"nums": {}})["nums"]) for wk in done]   # 新→舊
        s, p = 0, 1.0
        for i, wk in enumerate(done):
            if not has[i]:
                break
            s += 1
            p *= 1 - (1 - q) ** weeks[wk]["draws"]
        best = run = 0
        best_end = None
        for i in range(len(done) - 1, -1, -1):   # 舊→新找歷史最長
            run = run + 1 if has[i] else 0
            if run > best:
                best, best_end = run, done[i]
        miss = next((done[i] for i in range(len(done)) if not has[i]), None)
        tails.append(dict(t=t, cnt=c, weeks=s, p=round(p, 4),
                          since=done[s - 1].isoformat() if s else None,
                          best=best, best_end=best_end.isoformat() if best_end else None,
                          last_miss=miss.isoformat() if miss else None,
                          misses=sum(1 for h in has if not h), total=len(has)))
    tails.sort(key=lambda x: (-x["weeks"], x["t"]))

    shown = done[:WEEKS]
    hit12 = []
    for n in range(1, G["M"] + 1):
        k = sum(1 for wk in shown if n in weeks.get(wk, {"nums": {}})["nums"])
        hit12.append(dict(n=n, k=k))

    avg_draws = sum(weeks.get(wk, {"draws": 0})["draws"] for wk in shown) / max(len(shown), 1)
    cur = weeks.get(this_monday)
    return dict(
        name=G["name"], M=G["M"], special=G["special"], min_streak=G["min_streak"],
        full=has_full, first=done[-1].isoformat() if done else None,
        week_p=round(1 - (1 - per_draw) ** avg_draws, 4),      # 一般一週有開出的機率
        latest=wk_info(done[0]) if done else None,
        current=(wk_info(this_monday) if cur else None),
        weeks=[wk_info(wk) for wk in shown],
        streaks=streaks,
        tails=tails,
        hit=hit12,
    )


def build(today=None):
    """產生 data_weekly.js；有變動回傳 True"""
    today = today or datetime.now(TW).date()
    out = dict(generated=datetime.now(TW).strftime("%Y-%m-%d %H:%M"),
               games={g: scan_game(g, today) for g in GAMES})
    js = ("// 每週開出統計，由 weekly_scan.py 產生，請勿手改\n"
          "// 描述性統計，不是預測，不構成任何選號建議\n"
          "window.WEEKLY = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    strip = lambda s: re.sub(r'"generated":"[^"]*",', "", s)
    if strip(old) == strip(js):
        print("每週統計：沒有變動")
        return False
    open(OUT, "w", encoding="utf-8").write(js)
    for g, v in out["games"].items():
        top = v["streaks"][:5]
        print("每週統計 %s：最近完整週 %s～%s，連續 ≥%d 週 %d 顆%s" % (
            g, v["latest"]["start"], v["latest"]["end"], v["min_streak"], len(v["streaks"]),
            "（" + "、".join("%02d×%d週" % (x["n"], x["weeks"]) for x in top) + "）" if top else ""))
    return True


def main():
    if not build() or "--no-push" in sys.argv:
        return
    try:
        subprocess.run(["git", "add", "data_weekly.js"], cwd=HOME, check=True)
        subprocess.run(["git", "commit", "-m", "每週開出統計更新"], cwd=HOME, check=True, capture_output=True)
        subprocess.run(["git", "push"], cwd=HOME, check=True, capture_output=True)
        print("每週統計：已推上線")
    except subprocess.CalledProcessError as e:
        print("⚠️ 每週統計 git 失敗：", (e.stderr or b"").decode(errors="ignore")[:300])


if __name__ == "__main__":
    main()
