#!/usr/bin/env python3
"""近期規律追蹤：今彩539、天天樂 F5、六合彩（2026-12-26 加）各一份規律清單，輸出 data_rules.js 給網頁「📐 規律」分頁，並發桌面通知。

2026-12-26 鈞洋要求：「把這一些規律放在各自的選牌規律裡面，規律牌時間到期通知我，每次規律斷了還是有發現新規律，跟我說」。

三種規律：
- 組合型：每期算出一組號碼，至少開一顆＝有中（尾數加減、隔 k 期重開、連莊、鄰號、尾數、區段…）
- 固定間隔型：同一號碼最近兩次間隔相同（g、g）⇒ 下一次照 g 期後到期
- 帶號型：A 開出後第 k 期開 B（近 30 期）
- 條件尾數型（2026-12-27 鈞洋提出）：符合條件時才到期，看某一顆的尾數有沒有再開（COND）
- 不出尾數型（2026-12-27）：反過來看哪個尾數近期都沒開，沒開＝準（AVOID）；不併入到期號碼與重疊次數
- 不出號碼型（2027-01-02）：條件成立 ⇒ 下一期不出某一顆，沒開＝準（NOPE）；自己一區、自己累計，不拿掉規律牌，只標衝突
- 幾期內開型（2026-12-28 鈞洋提出）：x 開在第 p 顆 ⇒ 下 w 期內開出 nums 任一顆就算準（WIN）；獨立追蹤，不併入到期號碼與重疊次數
🔴 暫停規則（2026-12-28 鈞洋提出）：任何一條規律連續 PAUSE_AT 次沒準（不出尾數只要 1 次）就暫停，不進到期號碼、多條點到、不出尾數、幾期內開與它們的中獎追蹤；
   背景照算，準一次就自動恢復。條件型／帶號型照「到期的次數」算，不是照期數。PAUSE_SINCE 之前的紀錄不回頭改
🔴 斷版規則（2027-01-01 鈞洋提出，CUT_SINCE 起取代上面的暫停規則）：斷 1 次就整條不顯示、不列入任何清單與追蹤；背景照算，連中 BACK_AT 次才放回來。
   「不出尾數」跟規律牌衝突時比連續次數（resolve）：規律牌較多→那個尾數不顯示；尾數較多→規律裡那幾顆不顯示；一樣多→兩邊都不顯示
通知三種：到期（開獎前）、斷了、新規律。同一彩種同一期合併成一則。

設計：清單與事件全部由歷史開獎「重播」算出，不存狀態 ⇒ 雲端與 Mac 算出來一樣，漏跑也不會錯亂。
唯一的本機狀態是「通知過哪些」（.rule_notify.json，不進版控）。
六合彩口徑：位置（第 N 顆）只用主 6 碼由小到大；「有沒有開」含特別號共 7 碼（CLAUDE.md「有沒有出現」口徑）。
開獎日先照二／四／六推算，HKJC 停開時隔天自動往後推到下一個開獎日。
定位：**描述近期走勢，不是預測**，不進選號、不改 sfg、不構成任何選號建議。

用法：
  python3 rule_watch.py            產生資料＋發通知（update_all.sh 用，只在 Mac）
  python3 rule_watch.py --show     只印目前清單
  python3 rule_watch.py --digest   印出還沒推到手機的訊息並標成已推（lottery-daily 用）
  python3 rule_watch.py --replay   回放最近一年，統計通知頻率
"""
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from math import comb

HOME = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HOME, "data_rules.js")
STATE = os.path.join(HOME, ".rule_notify.json")
TW = timezone(timedelta(hours=8))
GAMES = ("539", "f5", "m6")
NAMES = {"539": "今彩539", "f5": "天天樂", "m6": "六合彩"}
BIG = {"539": 39, "f5": 39, "m6": 49}       # 號碼上限
DRAWN = {"539": 5, "f5": 5, "m6": 7}        # 一期開幾個號碼（六合含特別號）
POSN = {"539": 5, "f5": 5, "m6": 6}         # 位置數（六合只算主 6 碼）
DAYS = {"539": {0, 1, 2, 3, 4, 5}, "f5": set(range(7)), "m6": {1, 3, 5}}
CLOSE = {"539": (20, 30), "f5": (10, 30), "m6": (21, 30)}   # 開獎時間（台灣）

P_IN = 0.004        # 近 10 期命中數在隨機下的機率低於此 ⇒ 列為新規律
P_OUT = 0.12        # 已列入的規律高於此 ⇒ 退燒移出
BREAK_MIN = 3       # 連續幾期以上中斷才算「斷了」
MAX_GAP = 12        # 固定間隔只看 12 期以內
PAIR_WIN, PAIR_K, PAIR_MIN, PAIR_RATE = 30, 7, 5, 0.8
WARM = 60           # 重播暖機期數
LOG = 10            # 網頁列最近幾期的事件
TRACK_START = "2026-12-26"   # 到期號碼「中獎追蹤」正式起算日（這天起都是開獎前就算好的號碼）
TRACK_BACK = 300    # 起算日之前回推幾期當參考（不含釘選帶號，因為那些是看過歷史才挑的）


PAUSE_AT = 3                    # 連續幾次沒準就暫停
PAUSE_AVOID = 1                 # 不出尾數：上次有開出來就暫停，等再一次真的沒開才恢復（2026-12-28 鈞洋）
PAUSE_SINCE = "2026-12-29"      # 從哪一期開始套用
CUT_SINCE = "2027-01-02"        # 從這期起改用斷版規則；之前公布過的追蹤照舊規則重播，不改寫
BACK_AT = 2                     # 斷了以後，連中幾次才放回來


def ff(s):
    return " ".join("%02d" % x for x in sorted(s))


def p_any(k, M, K):
    """一組 k 個號碼、單期至少開一顆的隨機機率"""
    return 1 - comb(M - k, K) / comb(M, K) if k else 0.0


def tail_p(ps, h):
    """各期機率 ps，至少中 h 期的機率"""
    d = [1.0]
    for p in ps:
        d = [(d[i] * (1 - p) if i < len(d) else 0) + (d[i - 1] * p if i else 0) for i in range(len(d) + 1)]
    return sum(d[h:])


def cnt10(D, i, ALL):
    c = dict.fromkeys(ALL, 0)
    for j in range(i - 10, i):
        for x in D[j][1]:
            c[x] += 1
    return c


# ── 組合型規律：key → (名稱, f(D, i) 回傳第 i 期的候選號碼；只可用 i 之前的資料) ──
def make_rules(g):
    F, M, N = {}, BIG[g], POSN[g]
    ALL = range(1, M + 1)
    s = lambda D, i: D[i][2]
    ok = lambda c: {x for x in c if 1 <= x <= M}
    tail_set = lambda t: {x for x in ALL if x % 10 == t % 10}
    for a, b in combinations(range(N), 2):
        F["sum%d%d" % (a + 1, b + 1)] = ("上期第%d＋第%d 的尾數" % (a + 1, b + 1),
                                        lambda D, i, a=a, b=b: tail_set(s(D, i-1)[a] + s(D, i-1)[b]))
        F["dif%d%d" % (b + 1, a + 1)] = ("上期第%d−第%d 的尾數" % (b + 1, a + 1),
                                        lambda D, i, a=a, b=b: tail_set(s(D, i-1)[b] - s(D, i-1)[a]))
    for a in range(N):
        for b in range(N):
            F["xsum%d%d" % (a + 1, b + 1)] = ("上期第%d＋前2期第%d 的尾數" % (a + 1, b + 1),
                                             lambda D, i, a=a, b=b: tail_set(s(D, i-1)[a] + s(D, i-2)[b]))
            F["xdif%d%d" % (a + 1, b + 1)] = ("上期第%d−前2期第%d 的尾數" % (a + 1, b + 1),
                                             lambda D, i, a=a, b=b: tail_set(abs(s(D, i-1)[a] - s(D, i-2)[b])))
    for k in range(1, 16):
        F["lag%d" % k] = ("連莊（上期號碼再開）" if k == 1 else "隔第%d期重開" % k, lambda D, i, k=k: set(D[i-k][1]))
    F["plus1"] = ("上期號碼加1", lambda D, i: ok({x + 1 for x in D[i-1][1]}))
    F["minus1"] = ("上期號碼減1", lambda D, i: ok({x - 1 for x in D[i-1][1]}))
    F["near1"] = ("上期左右鄰號（±1）", lambda D, i: ok({x + e for x in D[i-1][1] for e in (1, -1)}) - D[i-1][1])
    F["near2"] = ("上期號碼±2", lambda D, i: ok({x + e for x in D[i-1][1] for e in (2, -2)}) - D[i-1][1])
    F["sametail"] = ("上期同尾號（不含本號）",
                     lambda D, i: {x for x in ALL if x % 10 in {y % 10 for y in D[i-1][1]}} - D[i-1][1])
    F["mirror"] = ("%d減上期號碼" % (M + 1), lambda D, i: {M + 1 - x for x in D[i-1][1]})
    F["hot3"] = ("熱號再開（近10期開3次以上）", lambda D, i: {x for x, c in cnt10(D, i, ALL).items() if c >= 3})
    F["cold10"] = ("冷號（近10期沒開）", lambda D, i: {x for x, c in cnt10(D, i, ALL).items() if c == 0})
    for name, lo, hi in (("z1", 1, 9), ("z2", 10, 19), ("z3", 20, 29), ("z4", 30, 39), ("z5", 40, 49))[:M // 10 + 1]:
        F[name] = ("%02d～%02d 至少開一顆" % (lo, hi), lambda D, i, lo=lo, hi=hi: set(range(lo, hi + 1)))
    for t in range(10):
        F["tail%d" % t] = ("尾數%d" % t, lambda D, i, t=t: tail_set(t))
    return F


ALL_RULES = {g: make_rules(g) for g in GAMES}
# 2026-12-26 跟鈞洋談過的規律：固定留在清單，斷了也不移出（只標示狀態）
PIN = {
    "m6": ["mirror", "xdif35", "xsum63", "xsum11", "lag9", "z5"],
    "f5": ["sum14", "lag3", "z1", "hot3", "lag1", "tail1"],
    "539": ["xdif53", "lag9", "lag12", "sametail", "near1", "minus1", "tail6", "tail9"],
}
# 2027-01-01 鈞洋：539 的「左右鄰號（±1）」拆成加1、減1 兩條。1/2 這期起改用新清單，之前公布過的追蹤照舊清單重播、不改寫
SPLIT_539 = "2027-01-02"
PIN_NEW_539 = ["plus1" if k == "near1" else k for k in PIN["539"]]


def pins_at(g, dt):
    """開獎日 dt 那期固定保留的組合型規律"""
    return PIN_NEW_539 if g == "539" and dt >= SPLIT_539 else PIN[g]


def keys_at(g, dt, active, pinned=True):
    """開獎日 dt 那期列入清單的組合型規律；539 拆開後不再算合併的 ±1（免得同一顆重複計票）"""
    return (set(active) | (set(pins_at(g, dt)) if pinned else set())) - ({"near1"} if g == "539" and dt >= SPLIT_539 else set())


PIN_PAIR = {"f5": [], "m6": [(38, 3, 8), (18, 6, 11)], "539": [(16, 3, 38), (6, 4, 36), (36, 1, 16), (39, 6, 12), (39, 6, 32)]}


# 之後新增釘選帶號時，在這裡填 {(彩種, (A, k, B)): "起算日"}，中獎追蹤才不會回頭算進挑選前的期數
PIN_SINCE = {}


# ── 條件尾數：平常不出號，符合條件的那一期才到期。f(D, i, dt) 回傳第 i 期（開獎日 dt）的候選號碼，沒到期回空集合 ──
def tail_nums(g, t):
    return {x for x in range(1, BIG[g] + 1) if x % 10 == t % 10}


def cond_pos(g, p, x, q):
    """上期 x 開在第 p 顆 ⇒ 這期看上期第 q 顆的尾數"""
    return lambda D, i, dt: tail_nums(g, D[i-1][2][q-1]) if D[i-1][2][p-1] == x else set()


def slot(g, d):
    """六合禮拜日開＝禮拜六那期順延（2023 年以來 31 次，那幾週禮拜六都沒開），禮拜幾的規律一律當禮拜六"""
    return d - timedelta(days=1) if g == "m6" and d.weekday() == 6 else d


def cond_week(g, a, p, b):
    """禮拜 a 第 p 顆的尾數 ⇒ 同一輪禮拜 b 再開（a、b 為台灣日期，0＝禮拜一）"""
    def f(D, i, dt):
        dt = slot(g, dt)
        if dt.weekday() != b:
            return set()
        src = dt - timedelta(days=(b - a) % 7 or 7)
        r = next((D[j] for j in range(i - 1, max(-1, i - 9), -1) if slot(g, D[j][0]) == src), None)
        return tail_nums(g, r[2][p-1]) if r else set()
    return f


# ── 539 落球順序（開出先後，不是由小到大）：{開獎日: [5 顆]}，來源＝台彩官方 API drawNumberAppear，2007 年起 ──
ORDER_FILE = os.path.join(HOME, "order_539.json")
ORDER_API = "https://api.taiwanlottery.com/TLCAPIWEB/Lottery/Daily539Result"
_order = None


def order():
    global _order
    if _order is None:
        try:
            _order = json.load(open(ORDER_FILE, encoding="utf-8"))
        except (OSError, ValueError):
            _order = {}
    return _order


def sync_order(D):
    """補上還沒有落球順序的期數；號碼跟開獎紀錄對不上就不收。雲端連不到官方 API（403）時略過，等 Mac 補"""
    od = order()
    miss = {d[0].isoformat(): d[1] for d in D[-60:] if d[0].isoformat() not in od}
    if not miss:
        return False
    got = {}
    try:
        import requests
        for ym in sorted({k[:7] for k in miss}):
            r = requests.get("%s?period&month=%s&pageNum=1&pageSize=50" % (ORDER_API, ym), headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            r.raise_for_status()
            for it in (r.json().get("content") or {}).get("daily539Res") or []:
                k, a = it["lotteryDate"][:10], it.get("drawNumberAppear") or []
                if k in miss and len(a) == 5 and set(a) == set(miss[k]):
                    got[k] = a
    except Exception as e:  # noqa: BLE001  抓不到不影響其他規律
        print("⚠️ 落球順序這次抓不到：", str(e)[:120])
    if not got:
        return False
    od.update(got)
    tmp = ORDER_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("{\n" + ",\n".join('"%s":%s' % (k, json.dumps(od[k], separators=(",", ":"))) for k in sorted(od)) + "\n}\n")
    os.replace(tmp, ORDER_FILE)
    print("落球順序：補上 %d 期" % len(got))
    return True


def one_num(v, total, add):
    """獨支：total 有值＝total 減它，否則＝它加 add；超出 1～39 不算"""
    return {total - v if total else v + add} & set(range(1, 40))


def cond_olag(k, p, total, add):
    """k 期前落球第 p 顆算出的獨支"""
    def f(D, i, dt):
        v = order().get(D[i-k][0].isoformat())
        return one_num(v[p-1], total, add) if v else set()
    return f


def cond_osum(a, p, total, b, add=0):
    """禮拜 a 落球第 p 顆算出的獨支 ⇒ 同一輪禮拜 b 開"""
    def f(D, i, dt):
        if dt.weekday() != b:
            return set()
        v = order().get((dt - timedelta(days=(b - a) % 7 or 7)).isoformat())
        return one_num(v[p-1], total, add) if v else set()
    return f


# since＝開始追蹤日：中獎追蹤只從這天起算，不回頭算進挑選前的期數
WEEK = "一二三四五六日"


def cweek(g, a, p, b, since):
    return dict(name="禮拜%s第%d顆的尾數 → %s禮拜%s再開" % (WEEK[a], p, "下" if b <= a else "", WEEK[b]),
                short="禮拜%s第%d顆" % (WEEK[a], p), wait="等禮拜%s開獎" % WEEK[a], since=since, f=cond_week(g, a, p, b))


def cpos(g, p, x, q, since):
    return dict(name="%02d 開在第%d顆 → 下一期開第%d顆的尾數" % (x, p, q), short="%02d在第%d顆" % (x, p),
                wait="等 %02d 開在第%d顆" % (x, p), since=since, f=cond_pos(g, p, x, q))


def otxt(total, add):
    """(規律名稱用, 簡稱用)"""
    return ("，%d減它" % total, "合%d" % total) if total else (("加%d" % add,) * 2 if add > 0 else ("減%d" % -add,) * 2)


def cosum(a, p, total, b, since, add=0):
    t = otxt(total, add)
    return dict(name="禮拜%s落球第%d顆%s → %s禮拜%s開這顆（獨支）" % (WEEK[a], p, t[0], "下" if b <= a else "", WEEK[b]),
                short="禮拜%s落球第%d顆%s" % (WEEK[a], p, t[1]), wait="等禮拜%s開獎" % WEEK[a], since=since, f=cond_osum(a, p, total, b, add))


def colag(k, p, total, since, add=0):
    t = otxt(total, add)
    return dict(name="落球第%d顆%s → 第%d期後開這顆（獨支）" % (p, t[0], k), short="%d期前落球第%d顆%s" % (k, p, t[1]),
                wait="這期算出來超出 1～39，不看", lag=True, since=since, f=cond_olag(k, p, total, add))


def cplag(k, p, total, since, add=0):
    """k 期前第 p 顆（由小到大）算出的獨支"""
    t = otxt(total, add)
    return dict(name="第%d顆%s → 第%d期後開這顆（獨支）" % (p, t[0], k), short="%d期前第%d顆%s" % (k, p, t[1]),
                wait="這期算出來超出 1～39，不看", lag=True, since=since, f=lambda D, i, dt: one_num(D[i-k][2][p-1], total, add))


def cpweek(a, p, b, since):
    """禮拜 a 第 p 顆（由小到大）⇒ 同一輪禮拜 b 開同一顆（獨支）"""
    def f(D, i, dt):
        if dt.weekday() != b:
            return set()
        src = dt - timedelta(days=(b - a) % 7 or 7)
        r = next((D[j] for j in range(i - 1, max(-1, i - 9), -1) if D[j][0] == src), None)
        return {r[2][p-1]} if r else set()
    return dict(name="禮拜%s第%d顆 → %s禮拜%s開同一顆（獨支）" % (WEEK[a], p, "下" if b <= a else "", WEEK[b]),
                short="禮拜%s第%d顆同一顆" % (WEEK[a], p), wait="等禮拜%s開獎" % WEEK[a], since=since, f=f)


def cwtail(g, b, t, since):
    """固定禮拜 b 開尾 t"""
    return dict(name="禮拜%s開尾%d" % (WEEK[b], t), short="禮拜%s" % WEEK[b], wait="等禮拜%s" % WEEK[b],
                since=since, f=lambda D, i, dt: tail_nums(g, t) if dt.weekday() == b else set())


def same2(g, D, j):
    """第 j 期跟前一期重複的號碼（六合含特別號）"""
    return D[j][1] & D[j-1][1] if j else frozenset()


def cgap(g, a, b, v, q, add, since):
    """上期第 b 顆減第 a 顆＝v ⇒ 下一期開上期第 q 顆（加 add）的尾數"""
    return dict(name="第%d顆減第%d顆＝%d → 下一期開第%d顆%s的尾數" % (b, a, v, q, "加%d" % add if add else ""), short="第%d減第%d＝%d" % (b, a, v),
                wait="等第%d顆減第%d顆＝%d" % (b, a, v), since=since,
                f=lambda D, i, dt: tail_nums(g, D[i-1][2][q-1] + add) if D[i-1][2][b-1] - D[i-1][2][a-1] == v else set())


# ── 上一期（第 j 期）的型態條件，下面三種規律共用 ──
def two_tails(a, b):
    return lambda D, j: {a, b} <= {x % 10 for x in D[j][2]}


def gap_is(b, a, v):
    return lambda D, j: D[j][2][b-1] - D[j][2][a-1] == v


def zone_is(lo, hi, k):
    return lambda D, j: sum(lo <= x <= hi for x in D[j][2]) == k


def sum_tail(t):
    return lambda D, j: sum(D[j][2]) % 10 == t


def pos_tail(p, t):
    return lambda D, j: D[j][2][p-1] % 10 == t


def ago(k, p, add=0):
    """要看的那一期往前 k 期的第 p 顆（k=1＝上期）"""
    return lambda D, j: D[j+1-k][2][p-1] + add


def iftail(g, text, cond, look, val, since, no=False):
    """上期符合 cond ⇒ 下一期開（no＝不出）val 的尾數"""
    return dict(name="%s → 下一期%s%s" % (text, "不出" if no else "開", look), short=text, wait="等" + text, since=since,
                f=lambda D, i, dt: tail_nums(g, val(D, i - 1)) if i > 14 and cond(D, i - 1) else set())


def ifnum(g, text, cond, look, val, since):
    """上期符合 cond ⇒ 下一期不出 val 這一顆（超出號碼範圍就不看）"""
    return dict(name="%s → 下一期不出%s" % (text, look), short=text, wait="等" + text, since=since,
                f=lambda D, i, dt: {val(D, i - 1)} & set(range(1, BIG[g] + 1)) if i > 14 and cond(D, i - 1) else set())


def cyc(g, src, p, k, c, a, b, plus=False):
    """輪流獨支（2027-01-01 鈞洋提供的合數版路）：每 c 期看一次，那一期往前 k 期的第 p 顆（src＝大小／落球），
    用 a、b 兩個數輪流算（合＝數字減它，plus＝它加數字）。期數從 CYC_FROM 之後第一期起算，那期用 a，前一輪用 b"""
    def f(D, i, dt):
        q = i - next(j for j in range(len(D) - 1, -1, -1) if D[j][0].isoformat() <= CYC_FROM[g]) - 1
        if q % c or i - k < 0:
            return set()
        d = D[i-k]
        v = order().get(d[0].isoformat()) if src == "落球" else d[2]
        if not v:
            return set()
        n = a if q // c % 2 == 0 else b
        return {v[p-1] + n if plus else n - v[p-1]} & set(range(1, BIG[g] + 1))
    t = lambda n: ("加%d" % n if n >= 0 else "減%d" % -n) if plus else "合%d" % n
    nm = "%s第%d顆 %s、%s輪流" % ("落球" if src == "落球" else "", p, t(b), t(a))
    return dict(name="%s → %s開這顆（獨支，%s）" % (nm, "下一期" if k == 1 else "第%d期後" % k, "每期都看" if c == 1 else "每%d期看一次" % c), short=nm,
                wait="每%d期看一次，還沒輪到" % c, since=SINCE, f=f)


def chtail(g, src, p, t, k, since):
    """合尾數（2027-01-02 鈞洋提供的版路）：每期都看，往前 k 期第 p 顆（src＝大小／落球）的尾數，合 t 的那個尾數會開"""
    def f(D, i, dt):
        d = D[i-k]
        v = order().get(d[0].isoformat()) if src == "落球" else d[2]
        return tail_nums(g, (t - v[p-1]) % 10) if v else set()
    nm = "%s第%d顆 尾數合%d" % (src, p, t)
    return dict(name="%s → %s開這個尾數" % (nm, "下一期" if k == 1 else "第%d期後" % k), short="%d期前%s" % (k, nm),
                wait="每期都看，等落球順序補上", lag=True, since=since, f=f)


def last_ball(add):
    """539 上期落球第 5 顆加 add；那期還沒有落球順序時回 None"""
    return lambda D, j: order()[D[j][0].isoformat()][4] + add


def see(s):
    """條件規律這次看什麼：獨支寫號碼，其餘寫尾數"""
    return "%02d" % min(s) if len(s) == 1 else "尾%d" % (min(s) % 10)


CYC_FROM = {"539": "2027-01-01", "f5": "2027-01-01", "m6": "2026-12-27"}   # 輪流獨支的起算點：這天之後的第一期是第 0 輪
SINCE = "2027-01-02"       # 2027-01-01 晚上加的 22 條（強尾 6、不出尾 8、不出號碼 8）從這期起追蹤
COND = {
    "539": [cweek("539", 3, 4, 0, "2026-12-27"), cweek("539", 3, 5, 0, "2026-12-27"), cweek("539", 3, 1, 0, "2026-12-27"),
            cweek("539", 2, 5, 5, "2026-12-27"), cpos("539", 3, 21, 1, "2026-12-27"), cpos("539", 5, 34, 1, "2026-12-27"),
            cosum(2, 2, 41, 5, "2026-12-27"), cosum(2, 3, 34, 1, "2026-12-27"), cosum(4, 1, 0, 2, "2026-12-27", add=-4),
            cosum(4, 4, 45, 4, "2026-12-27"), cgap("539", 2, 4, 10, 5, 0, "2027-01-02"),
            cyc("539", "", 4, 1, 7, 44, 35), cyc("539", "落球", 5, 3, 7, 43, 44), cyc("539", "落球", 4, 2, 6, 45, 46),
            cyc("539", "落球", 2, 3, 6, 58, 41), cyc("539", "落球", 3, 4, 4, 46, 31),
            iftail("539", "尾6跟尾7同開", lambda D, j: two_tails(6, 7)(D, j) and D[j][0].isoformat() in order(), "落球第5顆加9的尾數", last_ball(9), SINCE),
            iftail("539", "第4顆減第3顆＝8", gap_is(4, 3, 8), "4期前第3顆的尾數", ago(4, 3), SINCE),
            chtail("539", "", 2, 6, 3, SINCE), chtail("539", "落球", 5, 1, 1, SINCE),
            chtail("539", "", 4, 2, 6, SINCE), chtail("539", "落球", 4, 6, 2, SINCE),
            colag(10, 2, 44, "2026-12-27"), colag(8, 1, 0, "2026-12-27", add=-2),
            colag(11, 1, 46, "2026-12-27")],
    "m6": [cweek("m6", 5, 4, 5, "2026-12-27"), cweek("m6", 1, 2, 5, "2026-12-27"), cpos("m6", 6, 43, 5, "2026-12-27"),
           cgap("m6", 5, 6, 2, 1, 8, "2027-01-02"),
           cyc("m6", "", 5, 5, 4, 46, 52), cyc("m6", "", 4, 1, 3, 48, 71), cyc("m6", "", 2, 5, 1, 11, 14, True),
           cyc("m6", "", 2, 2, 2, 5, -10, True), cyc("m6", "", 6, 7, 6, 1, -28, True),
           chtail("m6", "", 6, 6, 8, SINCE), chtail("m6", "", 4, 2, 10, SINCE), chtail("m6", "", 2, 1, 3, SINCE),
           iftail("m6", "第4顆減第3顆＝4", gap_is(4, 3, 4), "11期前第2顆的尾數", ago(11, 2), SINCE),
           iftail("m6", "第5顆減第4顆＝3", gap_is(5, 4, 3), "9期前第1顆的尾數", ago(9, 1), SINCE)],
    "f5": [
        dict(name="22 開在第3顆 → 下一期開第5顆的尾數", short="22在第3顆", wait="等 22 開在第3顆",
             since="2026-12-27", f=cond_pos("f5", 3, 22, 5)),
        dict(name="禮拜二第3顆的尾數 → 禮拜五再開", short="禮拜二第3顆", wait="等禮拜二開獎",
             since="2026-12-27", f=cond_week("f5", 1, 3, 4)),
        cplag(13, 5, 0, "2026-12-30", add=-1), cpweek(1, 3, 4, "2026-12-30"), cwtail("f5", 3, 3, "2026-12-31"),
        cyc("f5", "", 3, 1, 7, 48, 20), cyc("f5", "", 5, 2, 7, 53, 42), cyc("f5", "", 3, 1, 5, 46, 33),
        cyc("f5", "", 2, 7, 5, 40, 30), cyc("f5", "", 1, 4, 2, 26, 40), cyc("f5", "", 5, 3, 4, 56, 64),
        cyc("f5", "", 3, 1, 4, -6, -1, True),
        chtail("f5", "", 1, 5, 5, "2027-01-03"), chtail("f5", "", 2, 0, 13, "2027-01-03"), chtail("f5", "", 2, 8, 10, "2027-01-03"),
        iftail("f5", "同開兩顆尾7", lambda D, j: sum(x % 10 == 7 for x in D[j][2]) >= 2, "尾2", lambda D, j: 2, SINCE),
        iftail("f5", "第3顆減第2顆＝3", gap_is(3, 2, 3), "第1顆的尾數", ago(1, 1), SINCE),
    ],
}


def awk(g, a, p, b, since):
    return dict(name="禮拜%s第%d顆的尾數 → %s禮拜%s不出" % (WEEK[a], p, "下" if b <= a else "", WEEK[b]),
                wait="等禮拜%s那一期" % WEEK[b], since=since, f=cond_week(g, a, p, b))


def apos(g, p, x, q, since):
    return dict(name="%02d 開在第%d顆 → 下一期不出第%d顆的尾數" % (x, p, q), wait="等 %02d 開在第%d顆" % (x, p),
                since=since, f=cond_pos(g, p, x, q))


def akey(g, key, since):
    name, f = ALL_RULES[g][key]
    return dict(name=name + "不出", wait="", since=since, f=lambda D, i, dt: f(D, i))


def alag(g, k, p, since):
    return dict(name="%d期前第%d顆的尾數不出" % (k, p), wait="", since=since, f=lambda D, i, dt: tail_nums(g, D[i-k][2][p-1]))


AVOID = {
    "539": [alag("539", 7, 4, "2026-12-27"), alag("539", 3, 3, "2026-12-27"), akey("539", "xsum41", "2026-12-27"),
            awk("539", 0, 4, 0, "2026-12-27"),
            iftail("539", "第5顆開尾1", pos_tail(5, 1), "7期前第5顆的尾數", ago(7, 5), SINCE, True),
            iftail("539", "01～09開3顆", zone_is(1, 9, 3), "第4加第5的尾數", lambda D, j: D[j][2][3] + D[j][2][4], SINCE, True),
            iftail("539", "第5顆減第3顆＝16", gap_is(5, 3, 16), "第1顆加8的尾數", ago(1, 1, 8), SINCE, True)],
    "f5": [akey("f5", k, "2026-12-27") for k in ("dif51", "xsum54", "xdif53", "dif31", "sum45")] +
          [apos("f5", 1, 3, 4, "2026-12-27"), awk("f5", 3, 2, 6, "2026-12-27"), awk("f5", 2, 3, 5, "2026-12-27"),
           apos("f5", 5, 34, 4, "2026-12-27"), apos("f5", 3, 10, 4, "2026-12-27"),
           iftail("f5", "第4顆連兩期同尾", lambda D, j: D[j][2][3] % 10 == D[j-1][2][3] % 10, "5期前第4顆的尾數", ago(5, 4), SINCE, True),
           iftail("f5", "第5顆減第2顆＝21", gap_is(5, 2, 21), "5期前第4顆的尾數", ago(5, 4), SINCE, True),
           iftail("f5", "尾0跟尾9同開", two_tails(0, 9), "第1顆加7的尾數", ago(1, 1, 7), SINCE, True)],
    "m6": [awk("m6", 1, 5, 5, "2026-12-27"),
           iftail("m6", "01～09開3顆", zone_is(1, 9, 3), "第3減第2的尾數", lambda D, j: D[j][2][2] - D[j][2][1], SINCE, True),
           iftail("m6", "第6顆開尾5", pos_tail(6, 5), "第5顆加1的尾數", ago(1, 5, 1), SINCE, True)],
}

# 不出號碼：單一號碼本來每期就有約 87%（六合 86%）不會開，所以不跟規律牌比連續次數，只標衝突
NOPE = {
    "539": [ifnum("539", "尾5跟尾7同開", two_tails(5, 7), " 18", lambda D, j: 18, SINCE),
            ifnum("539", "尾1跟尾4同開", two_tails(1, 4), "第3顆加2", ago(1, 3, 2), SINCE),
            ifnum("539", "第5顆開尾9", pos_tail(5, 9), "上期第4顆", ago(1, 4), SINCE)],
    "f5": [ifnum("f5", "尾2跟尾6同開", two_tails(2, 6), "4期前第5顆", ago(4, 5), SINCE),
           ifnum("f5", "5顆總和尾數是7", sum_tail(7), " 30", lambda D, j: 30, SINCE),
           ifnum("f5", "第2顆減第1顆＝3", gap_is(2, 1, 3), " 30", lambda D, j: 30, SINCE)],
    "m6": [ifnum("m6", "10～19沒開", zone_is(10, 19, 0), " 20", lambda D, j: 20, SINCE),
           ifnum("m6", "尾2跟尾4同開", two_tails(2, 4), "第3顆減1", ago(1, 3, -1), SINCE)],
}


def draw_date(g, D, i):
    return D[i][0] if i < len(D) else next_date(g, D[-1][0])


def cond_hist(g, D, c, end, want=10):
    """第 end 期之前，最近 want 次到期：[(期數索引, 候選號碼, 有沒有中)]，舊的在前"""
    out = []
    for i in range(end - 1, 20, -1):
        s = c["f"](D, i, D[i][0])
        if s:
            out.append((i, s, bool(s & D[i][1])))
            if len(out) >= want:
                break
    return out[::-1]


def cond_next(g, D, c):
    """下一次到期：(日期, 候選號碼)。來源那期已開、目標日還沒到時，提前算出來"""
    d = D[-1][0]
    for _ in range(7):
        d = next_date(g, d)
        s = c["f"](D, len(D), d)
        if s:
            return d.isoformat(), s
        if c.get("lag"):
            break                   # 隔 k 期型每期來源不同，只能算下一期
    return None, set()


def cond_list(g, D):
    n, out = len(D), []
    for c in COND[g]:
        w = cond_hist(g, D, c, n, 60)
        st = 0
        while st < len(w) and w[-1 - st][2]:
            st += 1
        w = w[-10:]
        due, s = cond_next(g, D, c)
        out.append(dict(name=c["name"], wait=c["wait"], hit=sum(h for _, _, h in w), tot=len(w), streak=st,
                        exp=round(sum(p_any(len(k), BIG[g], DRAWN[g]) for _, k, _ in w), 1), seq=[int(h) for _, _, h in w], miss=miss_run(g, D, n, "cond", c), off=paused(g, D, n, "cond", c),
                        nums=sorted(s), due=due,
                        last=[dict(dt=D[i][0].isoformat(), nums=sorted(k), ok=sorted(k & D[i][1])) for i, k, _ in w[::-1][:5]]))
    return out


def avoid_at(g, D, i, rules):
    """第 i 期各條規律說不會出的尾數：{尾數: [規律名稱]}"""
    by = {}
    for c in rules:
        s = c["f"](D, i, draw_date(g, D, i))
        if s and not paused(g, D, i, "avoid", c):
            by.setdefault(min(s) % 10, []).append(c["name"])
    lost = resolve(g, D, i)[0]
    return {t: w for t, w in by.items() if t not in lost}


def avoid_data(g, D):
    """不出的尾數：清單、下一期、正式紀錄（同一期同一尾數被多條點到只算一次；沒開＝準）"""
    n, M, K = len(D), BIG[g], DRAWN[g]
    miss = lambda k: 1 - p_any(k, M, K)
    out = []
    for c in AVOID[g]:
        w = cond_hist(g, D, c, n, 60)
        st = 0
        while st < len(w) and not w[-1 - st][2]:
            st += 1
        w = w[-10:]
        s = c["f"](D, n, draw_date(g, D, n))
        out.append(dict(name=c["name"], wait=c["wait"], hit=sum(not h for _, _, h in w), tot=len(w), streak=st,
                        exp=round(sum(miss(len(k)) for _, k, _ in w), 1), seq=[int(not h) for _, _, h in w], miss=miss_run(g, D, n, "avoid", c),
                        tail=min(s) % 10 if s else None, off=paused(g, D, n, "avoid", c) or bool(s and min(s) % 10 in resolve(g, D, n)[0])))
    out.sort(key=lambda r: (r["tail"] is None, -r["hit"], -r["streak"]))
    rows, ok, tot, ex = [], 0, 0, 0.0
    for i in range(n - 1, 20, -1):
        dt = D[i][0].isoformat()
        by = avoid_at(g, D, i, [c for c in AVOID[g] if c["since"] <= dt])
        if dt < min((c["since"] for c in AVOID[g]), default="9"):
            break
        r = []
        for t, why in sorted(by.items()):
            good = int(not (tail_nums(g, t) & D[i][1]))
            ok, tot, ex = ok + good, tot + 1, ex + miss(len(tail_nums(g, t)))
            r.append(dict(t=t, ok=good, why="／".join(why)))
        if r:
            rows.append(dict(dt=dt, n=D[i][2], e=next(iter(D[i][1] - set(D[i][2])), None), t=r))
    return dict(rules=out, next=[dict(t=t, why=w) for t, w in sorted(avoid_at(g, D, n, AVOID[g]).items(), key=lambda z: (-len(z[1]), z[0]))],
                ok=ok, tot=tot, exp=round(ex, 1), rows=rows)


def nope_at(g, D, i):
    """第 i 期說不會出的號碼：{號碼: [規律名稱]}"""
    by, dt = {}, draw_date(g, D, i)
    for c in NOPE[g]:
        s = c["f"](D, i, dt) if c["since"] <= dt.isoformat() else set()
        if s and not paused(g, D, i, "nope", c):
            by.setdefault(min(s), []).append(c["name"])
    return by


def nope_data(g, D, cards):
    """不出號碼：清單、下一期、正式紀錄。cards＝下一期規律牌的號碼，用來標衝突"""
    n, M, K = len(D), BIG[g], DRAWN[g]
    rules = []
    for c in NOPE[g]:
        w = cond_hist(g, D, c, n, 10)
        s = c["f"](D, n, draw_date(g, D, n))
        rules.append(dict(name=c["name"], wait=c["wait"], hit=sum(not h for _, _, h in w), tot=len(w), exp=round(len(w) * (1 - K / M), 1),
                          streak=hit_run(g, D, n, "nope", c), seq=[int(not h) for _, _, h in w], num=min(s) if s else None,
                          miss=miss_run(g, D, n, "nope", c), off=paused(g, D, n, "nope", c)))
    rules.sort(key=lambda r: (r["num"] is None, -r["streak"]))
    rows, ok, tot = [], 0, 0
    for i in range(n - 1, 20, -1):
        if D[i][0].isoformat() < min((c["since"] for c in NOPE[g]), default="9"):
            break
        r = [dict(num=x, ok=int(x not in D[i][1]), why="／".join(w)) for x, w in sorted(nope_at(g, D, i).items())]
        if r:
            ok, tot = ok + sum(z["ok"] for z in r), tot + len(r)
            rows.append(dict(dt=D[i][0].isoformat(), n=D[i][2], e=next(iter(D[i][1] - set(D[i][2])), None), t=r))
    return dict(rules=rules, next=[dict(num=x, why=w, clash=int(x in cards)) for x, w in sorted(nope_at(g, D, n).items())],
                ok=ok, tot=tot, exp=round(tot * (1 - K / M), 1), rows=rows)


# ── 幾期內開：x 開在第 p 顆（由小到大）⇒ 下 w 期內開出 nums 任一顆＝準，開出就結束。since＝正式追蹤起算日 ──
def win(p, x, nums, since, w=3):
    return dict(p=p, x=x, nums=nums, since=since, w=w, name="%02d 開在第%d顆 → 下%s期內開 %s" % (x, p, "一二三四五六"[w-1], " ".join("%02d" % v for v in nums)))


def winany(x, nums, since, w=3):
    """只要開出 x（不管第幾顆）"""
    c = win(0, x, nums, since, w)
    return dict(c, name=c["name"].replace("%02d 開在第0顆" % x, "開出 %02d" % x), wait="等開出 %02d" % x)


def wintail(p, t, nums, since, w=3):
    """第 p 顆開尾 t"""
    c = win(p, 0, nums, since, w)
    return dict(c, t=t, name=c["name"].replace("00 開在第%d顆" % p, "第%d顆開尾%d" % (p, t)), wait="等第%d顆開尾%d" % (p, t))


def winif(text, fn, nums, since, w=3):
    """條件是一整期的型態（兩個尾數同開、跟上期重複幾顆、和值…）；fn(D, j) 判斷第 j 期成不成立"""
    c = win(0, 0, nums, since, w)
    return dict(c, fn=fn, name=c["name"].replace("00 開在第0顆", text), wait="等" + text)


def tails2(a, b):
    return lambda D, j: {a, b} <= {x % 10 for x in D[j][2]}


def samepos(p, mod):
    """第 p 顆連兩期同號（mod=100）或同尾（mod=10）"""
    return lambda D, j: j > 0 and D[j][2][p-1] % mod == D[j-1][2][p-1] % mod


def otail(p, t):
    """落球第 p 顆開尾 t（只有 539 有落球順序）"""
    return lambda D, j: (order().get(D[j][0].isoformat()) or [None] * 5)[p-1] in {x for x in range(1, 40) if x % 10 == t}


WIN = {"539": [win(3, 15, (24, 29, 35), "2026-12-28"), win(5, 34, (15, 20, 21), "2026-12-28"), win(5, 36, (6, 13, 15), "2026-12-28"),
               win(1, 1, (2, 18, 25), "2026-12-28"), win(5, 38, (7, 8, 30), "2026-12-28"), win(1, 2, (2, 30, 32), "2026-12-28"),
               win(2, 6, (11, 15, 16), "2026-12-29"),
               winif("尾4跟尾6同開", tails2(4, 6), (7, 30, 36), "2027-01-02"),
               winif("落球第1顆開尾2", otail(1, 2), (9, 15, 34), "2027-01-02"),
               winif("跟上期重複2顆", lambda D, j: len(same2("539", D, j)) == 2, (6, 7, 27), "2027-01-02"),
               winif("5顆總和尾數是2", lambda D, j: sum(D[j][2]) % 10 == 2, (6, 15, 30), "2027-01-02"),
               winif("第2顆連兩期同尾", samepos(2, 10), (7, 27, 29), "2027-01-02")],
       "f5": [win(1, 1, (5, 12, 23), "2026-12-28"), win(5, 36, (4, 12, 23), "2026-12-28"), win(5, 38, (4, 11, 12), "2026-12-28"),
              win(1, 4, (9, 17, 21), "2026-12-28"), win(2, 14, (20, 24, 33), "2026-12-30"), win(2, 7, (6, 10, 38), "2026-12-30"),
              win(1, 12, (18, 27, 39), "2026-12-30"), win(2, 10, (11, 30, 31), "2026-12-30"), win(5, 29, (29, 30, 32), "2026-12-30"),
              win(3, 26, (11, 17, 37), "2026-12-30")] +
             [winany(x, v, "2026-12-31") for x, v in ((12, (25, 27, 33)), (7, (13, 23, 39)), (21, (5, 13, 23)), (37, (2, 27, 39)),
                                                      (26, (6, 18, 31)), (20, (5, 21, 39)), (15, (5, 19, 39)))] +
             [wintail(p, t, v, "2026-12-31") for p, t, v in ((4, 4, (4, 19, 33)), (5, 4, (8, 27, 31)), (3, 8, (5, 17, 29)), (5, 3, (5, 10, 16)))] +
             [winif("尾0跟尾1同開", tails2(0, 1), (8, 13, 19), "2027-01-02"),
              winif("跟上期重複2顆", lambda D, j: len(same2("f5", D, j)) == 2, (3, 23, 33), "2027-01-02"),
              winif("20～29開3顆", lambda D, j: sum(20 <= x <= 29 for x in D[j][2]) == 3, (5, 23, 27), "2027-01-02"),
              winif("第5顆連兩期同號", samepos(5, 100), (9, 28, 33), "2027-01-02"),
              winif("2單3雙、2大3小（20以上算大）", lambda D, j: sum(x % 2 for x in D[j][2]) == 2 and sum(x >= 20 for x in D[j][2]) == 2,
                    (12, 13, 33), "2027-01-02")],
       "m6": [win(1, 2, (28, 47), "2026-12-28"), win(6, 47, (19, 20), "2026-12-28"),
              winif("跟上期完全沒重複", lambda D, j: j > 0 and not same2("m6", D, j), (5, 28), "2027-01-02"),
              winif("連莊號碼是尾7", lambda D, j: any(x % 10 == 7 for x in same2("m6", D, j)), (7, 19), "2027-01-02"),
              winif("第3顆減第2顆＝2", lambda D, j: D[j][2][2] - D[j][2][1] == 2, (11, 17), "2027-01-02"),
              winif("特別號開尾9", lambda D, j: any(x % 10 == 9 for x in D[j][1] - set(D[j][2])), (4, 18), "2027-01-02")]}


def fires(c, D, j):
    """第 j 期有沒有讓「幾期內開」的條件成立（位置＝由小到大）"""
    if "fn" in c:
        return bool(c["fn"](D, j))
    nums = D[j][2]
    if "t" in c:
        return nums[c["p"]-1] % 10 == c["t"]
    return c["x"] in nums if not c["p"] else nums[c["p"]-1] == c["x"]


def win_at(g, D, c, i):
    """第 i 期觸發的那一次：(第幾期中 或 None, 中的號碼, 結束了沒)"""
    for k in range(1, c["w"] + 1):
        if i + k >= len(D):
            return None, [], False
        h = sorted(set(c["nums"]) & D[i+k][1])
        if h:
            return k, h, True
    return None, [], True


def win_data(g, D):
    n, rules, rows, ok, tot, ex = len(D), [], [], 0, 0, 0.0
    for c in WIN[g]:
        p1 = p_any(len(c["nums"]), BIG[g], DRAWN[g])
        ev = [(i,) + win_at(g, D, c, i) for i in range(n) if fires(c, D, i)]
        done = [e for e in ev if e[3]]
        st = 0
        while st < len(done) and done[-1-st][1]:
            st += 1
        item = lambda e: dict(dt=D[e[0]][0].isoformat(), k=e[1], hd=D[e[0]+e[1]][0].isoformat() if e[1] else None, nums=e[2])
        rules.append(dict(name=c["name"], nums=list(c["nums"]), w=c["w"], streak=st, hit=sum(bool(e[1]) for e in done[-10:]), tot=len(done[-10:]),
                          exp=round(len(done[-10:]) * (1 - (1 - p1) ** c["w"]), 1), seq=[int(bool(e[1])) for e in done[-10:]], miss=miss_run(g, D, n, "win", c), off=paused(g, D, n, "win", c),
                          open=[dict(dt=D[e[0]][0].isoformat(), left=c["w"] - (n - 1 - e[0]), end=add_draws(g, D[-1][0], c["w"] - (n - 1 - e[0])).isoformat())
                                for e in ev if not e[3]],
                          last=[item(e) for e in done[::-1][:3]], wait=c.get("wait") or "等 %02d 開在第%d顆" % (c["x"], c["p"])))
        for e in done:                      # 正式紀錄：加入之後才開的期數才算；加入前已過的期數不算進隨機機率
            left = sum(D[j][0].isoformat() >= c["since"] for j in range(e[0] + 1, min(n, e[0] + c["w"] + 1)))
            end = D[e[0] + (e[1] or c["w"])][0].isoformat()
            if end >= c["since"] and not paused(g, D, e[0] + (1 if end < CUT_SINCE else e[1] or c["w"]), "win", c):
                ok, tot, ex = ok + bool(e[1]), tot + 1, ex + 1 - (1 - p1) ** left
                rows.append(dict(item(e), end=end, name=c["name"]))
    rules.sort(key=lambda r: (not r["open"], -r["streak"]))
    rows.sort(key=lambda r: r["end"], reverse=True)
    return dict(rules=rules, ok=ok, tot=tot, exp=round(ex, 1), rows=rows)


def gname(x, gp):
    return "%02d 每期連開" % x if gp == 1 else "%02d 每%d期" % (x, gp)


def load(g):
    import weekly_scan
    recs, full = weekly_scan.full_recs(g)
    if not full:
        raise RuntimeError("全歷史合併失敗，這次不更新規律（避免誤報）")
    sp = g == "m6"
    return sorted((date.fromisoformat(r["dt"]), frozenset(list(r["n"]) + ([r["e"]] if sp and r.get("e") else [])), sorted(r["n"]))
                  for r in recs)


def next_date(g, d):
    d += timedelta(days=1)
    while d.weekday() not in DAYS[g]:
        d += timedelta(days=1)
    # 六合會停開（賽馬季、節慶）：推算的日期隔天還沒有新資料＝那天沒開，往後推到下一個開獎日（2027-01-01）
    while g == "m6":
        late = (datetime.now(TW).date() - d).days
        if late < 1:
            break
        if d.weekday() == 5 and late <= 2:      # 禮拜六沒開、到了禮拜日（或禮拜一資料還沒進來）⇒ 順延到禮拜日
            return d + timedelta(days=1)
        d += timedelta(days=1)
        while d.weekday() not in DAYS[g]:
            d += timedelta(days=1)
    return d


def add_draws(g, d, k):
    for _ in range(k):
        d = next_date(g, d)
    return d


def gap_rules(D, i, M):
    """第 i 期開獎前，成立中的固定間隔：{號碼: (g, 已連續幾次, 到期期數索引)}"""
    out = {}
    for x in range(1, M + 1):
        pos, j = [], i - 1
        while j >= 0 and len(pos) < 8 and j > i - 130:
            if x in D[j][1]:
                pos.append(j)
            j -= 1
        gs = [a - b for a, b in zip(pos, pos[1:])]
        if len(gs) < 2 or gs[0] != gs[1] or gs[0] > MAX_GAP:
            continue
        due = pos[0] + gs[0]
        if due < i:
            continue            # 到期沒開，已斷
        run = 1
        while run < len(gs) and gs[run] == gs[0]:
            run += 1
        out[x] = (gs[0], run, due)
    return out


def pair_stats(D, i, x, k, y):
    occ = [j for j in range(max(0, i - PAIR_WIN), i - k) if x in D[j][1]]
    return sum(y in D[j + k][1] for j in occ), len(occ)


def pair_rules(D, i, pins):
    out = {}
    for k in range(1, PAIR_K + 1):
        tot, hit = {}, {}
        for j in range(i - PAIR_WIN, i - k):
            for x in D[j][1]:
                tot[x] = tot.get(x, 0) + 1
                for y in D[j + k][1]:
                    hit[(x, y)] = hit.get((x, y), 0) + 1
        for (x, y), v in hit.items():
            if v >= PAIR_MIN and v / tot[x] >= PAIR_RATE:
                out[(x, k, y)] = (v, tot[x])
    for key in pins:
        out[key] = pair_stats(D, i, *key)
    return out


# ── 暫停：第 i 期開獎前，這條規律已連續幾次沒準（只看第 i 期之前）──
def miss_run(g, D, i, kind, r):
    st = 0
    if kind == "rule":
        f = ALL_RULES[g][r][1]
        for j in range(i - 1, max(20, i - 60), -1):
            c = f(D, j)
            if c & D[j][1]:
                break
            st += bool(c)
    elif kind == "pair":
        x, k, y = r
        for j in range(i - 1, max(20, i - 400), -1):
            if x in D[j - k][1]:
                if y in D[j][1]:
                    break
                st += 1
    elif kind == "win":
        for j in range(i - 2, 20, -1):
            if fires(r, D, j):
                k, _, end = win_at(g, D[:i], r, j)
                if k:
                    break
                st += end
    else:                           # cond：沒開＝沒準；avoid：有開＝沒準
        for _, _, h in cond_hist(g, D, r, i, 40)[::-1]:
            if h == (kind == "cond"):
                break
            st += 1
    return st


def limit(kind):
    return PAUSE_AVOID if kind in ("avoid", "nope") else PAUSE_AT


_runs = {}


def hit_run(g, D, i, kind, r):
    """第 i 期開獎前，這條規律連續準了幾次（沒有對應號碼的期數跳過；不出尾數＝連續幾次沒開）"""
    key = (g, i, kind, r if isinstance(r, (str, tuple)) else r["name"])
    if key in _runs:
        return _runs[key]
    st = 0
    if kind == "rule":
        f = ALL_RULES[g][r][1]
        for j in range(i - 1, 20, -1):
            c = f(D, j)
            if c and not c & D[j][1]:
                break
            st += bool(c)
    elif kind == "pair":
        x, k, y = r
        for j in range(i - 1, 20, -1):
            if x in D[j - k][1]:
                if y not in D[j][1]:
                    break
                st += 1
    elif kind == "win":
        for j in range(i - 2, 20, -1):
            if fires(r, D, j):
                k, _, end = win_at(g, D[:i], r, j)
                if end and not k:
                    break
                st += end
    else:
        for _, _, h in cond_hist(g, D, r, i, 400)[::-1]:
            if h != (kind == "cond"):
                break
            st += 1
    _runs[key] = st
    return st


def paused(g, D, i, kind, r):
    """第 i 期開獎前，這條規律是不是不顯示"""
    dt = draw_date(g, D, i).isoformat()
    if dt >= CUT_SINCE:
        return hit_run(g, D, i, kind, r) < BACK_AT
    return dt >= PAUSE_SINCE and miss_run(g, D, i, kind, r) >= limit(kind)


_plist = {}


def active_at(g, D, i):
    """第 i 期開獎前，系統自動判定成立的組合型規律（從該期往前 LOG＋WARM 期重播，跟開獎前網頁顯示的一樣）"""
    out = set()
    for key, (_, f) in ALL_RULES[g].items():
        on = False
        for j in range(i - LOG - WARM, i):
            if (g, key, j) not in _plist:
                w = []
                for q in range(j - 9, j + 1):
                    if (g, key, q, "h") not in _plist:
                        c = f(D, q)
                        _plist[(g, key, q, "h")] = (bool(c & D[q][1]), p_any(len(c), BIG[g], DRAWN[g]))
                    w.append(_plist[(g, key, q, "h")])
                _plist[(g, key, j)] = tail_p([b for _, b in w], sum(a for a, _ in w))
            p = _plist[(g, key, j)]
            on = p <= P_OUT if on else p <= P_IN
        if on:
            out.add(key)
    return out


_res = {}


def resolve(g, D, i):
    """第 i 期：不出尾數跟規律牌衝突時比連續次數。回傳 (不顯示的不出尾數, 規律牌要拿掉的尾數, 說明)"""
    dt = draw_date(g, D, i).isoformat()
    if dt < CUT_SINCE:
        return set(), set(), []
    if (g, i) in _res:
        return _res[(g, i)]
    av = {}
    for c in AVOID[g]:
        s = c["f"](D, i, draw_date(g, D, i)) if c["since"] <= dt else set()
        if s and not paused(g, D, i, "avoid", c):
            t = min(s) % 10
            av[t] = max(av.get(t, (0, "")), (hit_run(g, D, i, "avoid", c), c["name"]))
    src = []                    # (連續次數, 名稱, 號碼)
    for k in keys_at(g, dt, active_at(g, D, i)):
        src.append(("rule", k, ALL_RULES[g][k][0], ALL_RULES[g][k][1](D, i)))
    for (x, k, y) in pair_rules(D, i, [p for p in PIN_PAIR[g] if PIN_SINCE.get((g, p), TRACK_START) <= dt]):
        if x in D[i - k][1]:
            src.append(("pair", (x, k, y), "%02d後第%d期開%02d" % (x, k, y), {y}))
    for c in COND[g]:
        if c["since"] <= dt:
            src.append(("cond", c, c["name"], c["f"](D, i, draw_date(g, D, i))))
    for c in WIN[g]:
        if c["since"] <= dt and any(fires(c, D, j) and not any(set(c["nums"]) & D[q][1] for q in range(j + 1, i)) for j in range(i - c["w"], i)):
            src.append(("win", c, c["name"], set(c["nums"])))
    src = [(hit_run(g, D, i, kind, r), name, s) for kind, r, name, s in src if s and not paused(g, D, i, kind, r)]
    src += [(run + 1, gname(x, gp), {x}) for x, (gp, run, due) in gap_rules(D, i, BIG[g]).items() if due == i]     # 兩次同間隔＝連續 2 次
    lost, drop, why = set(), set(), []
    for t, (a, name) in sorted(av.items()):
        vs = [(st, nm, sorted(x for x in s if x % 10 == t)) for st, nm, s in src if any(x % 10 == t for x in s)]
        if not vs:
            continue
        b = max(vs)
        if b[0] >= a:
            lost.add(t)
        if b[0] <= a:
            drop.add(t)
        why.append(dict(t=t, a=a, avoid=name, b=b[0], rule=b[1], nums=b[2]))
    _res[(g, i)] = (lost, drop, why)
    return _res[(g, i)]


def pause_list(g, D, i, active, pairs, at):
    """第 i 期開獎前不顯示的規律：{(種類, 識別): (名稱, 連續幾次沒準, 前一期之前連準幾次)}；第 at 期已開始追蹤的才算"""
    L = [("rule", k, ALL_RULES[g][k][0], k) for k in ALL_RULES[g] if k in keys_at(g, draw_date(g, D, i).isoformat(), active)]
    L += [("pair", k, "%02d後第%d期開%02d" % (k[0], k[1], k[2]), k) for k in pairs]
    L += [(t, c["name"], c["name"], c) for t, cs in (("cond", COND[g]), ("avoid", AVOID[g]), ("win", WIN[g]), ("nope", NOPE[g])) for c in cs if c["since"] <= D[min(i, at)][0].isoformat()]
    out, cut = {}, D[min(i, at)][0].isoformat() >= CUT_SINCE      # 新舊規則交接的那一期照舊規則寫，不把換規則當成「斷了」
    for kind, key, name, r in L:
        if hit_run(g, D, i, kind, r) < BACK_AT if cut else miss_run(g, D, i, kind, r) >= limit(kind):
            out[(kind, key)] = (name, miss_run(g, D, i, kind, r), hit_run(g, D, i - 1, kind, r))
    return out


def due_at(g, D, i, pins, conds=()):
    """第 i 期開獎前到期的號碼：[(號碼, 種類, 說明)]；只用第 i 期之前的資料"""
    out = [(x, "gap", "每期連開" if gp == 1 else "每%d期開一次" % gp)
           for x, (gp, _, due) in sorted(gap_rules(D, i, BIG[g]).items()) if due == i]
    out += [(y, "pair", "%02d後第%d期" % (x, k)) for (x, k, y) in sorted(pair_rules(D, i, pins)) if x in D[i - k][1] and not paused(g, D, i, "pair", (x, k, y))]
    for c in conds:
        s = c["f"](D, i, draw_date(g, D, i))
        if s and paused(g, D, i, "cond", c):
            continue
        out += [(x, "cond", "%s，看%s" % (c["short"], see(s))) for x in sorted(s)]
    drop = resolve(g, D, i)[1]
    return [z for z in out if z[0] % 10 not in drop]


def track(g, D):
    """到期號碼的中獎追蹤。同一期同一號碼被多條規律點到只算一顆"""
    n = len(D)
    first = next((i for i in range(n) if D[i][0].isoformat() >= TRACK_START), n)

    def rows(a, b, pinned):
        out = []
        for i in range(a, b):
            dt = D[i][0].isoformat()
            pins = [k for k in PIN_PAIR[g] if PIN_SINCE.get((g, k), TRACK_START) <= dt] if pinned else []
            conds = [c for c in COND[g] if c["since"] <= dt] if pinned else []
            by = {}
            for x, kind, why in due_at(g, D, i, pins, conds):
                by.setdefault(x, []).append((kind, why))
            out.append(dict(dt=dt, n=D[i][2], e=next(iter(D[i][1] - set(D[i][2])), None),
                            due=[dict(num=x, ok=int(x in D[i][1]), kind=sorted({k for k, _ in w}), why="／".join(t for _, t in w))
                                 for x, w in sorted(by.items())]))
        return out

    def summ(R):
        def c(kind=None):
            v = [d["ok"] for r in R for d in r["due"] if kind is None or kind in d["kind"]]
            return [sum(v), len(v)]
        q = [r for r in R if r["due"]]
        # 隨機對照：同樣顆數下，一期至少中一顆的機率加總
        return dict(draws=len(R), days=len(q), win=sum(any(d["ok"] for d in r["due"]) for r in q),
                    winexp=round(sum(p_any(len(r["due"]), BIG[g], DRAWN[g]) for r in q), 1),
                    all=c(), gap=c("gap"), pair=c("pair"), cond=c("cond"))

    live, back = rows(first, n, True), rows(max(200, first - TRACK_BACK), first, False)
    return dict(start=TRACK_START, rnd=round(100 * DRAWN[g] / BIG[g], 1), live=summ(live), back=summ(back),
                rows=live[::-1], brows=[r for r in back if r["due"]][::-1][:20])


def votes_at(g, D, i, keys, due):
    """第 i 期各號碼被幾條規律點到（組合型＋到期號碼），只留兩條以上：[(號碼, 條數)]，多的在前"""
    v = {}
    for key in keys:
        if paused(g, D, i, "rule", key):
            continue
        for x in ALL_RULES[g][key][1](D, i):
            if x % 10 not in resolve(g, D, i)[1]:
                v[x] = v.get(x, 0) + 1
    for x, _, _ in due:
        v[x] = v.get(x, 0) + 1
    return sorted(((x, c) for x, c in v.items() if c >= 2), key=lambda t: (-t[1], t[0]))


def top_track(g, D):
    """「多條規律同時點到」的中獎追蹤，按條數分 2／3／4 以上。
    每期清單照當時網頁的算法重建（從該期往前 LOG＋WARM 期開始重播），所以跟開獎前顯示的一樣"""
    n, M, K = len(D), BIG[g], DRAWN[g]
    first = next((i for i in range(n) if D[i][0].isoformat() >= TRACK_START), n)
    a = max(200, first - TRACK_BACK)
    P = {}                      # 規律 → {期: 近 10 期命中數的隨機機率}
    for key, (_, f) in ALL_RULES[g].items():
        h = {}
        for i in range(a - LOG - WARM - 9, n):
            c = f(D, i)
            h[i] = (bool(c & D[i][1]), p_any(len(c), M, K))
        P[key] = {i: tail_p([h[j][1] for j in range(i - 9, i + 1)], sum(h[j][0] for j in range(i - 9, i + 1)))
                  for i in range(a - LOG - WARM, n)}

    def active_at(i):
        out = set()
        for key, p in P.items():
            on = False
            for j in range(i - LOG - WARM, i):
                on = p[j] <= P_OUT if on else p[j] <= P_IN
            if on:
                out.add(key)
        return out

    def rows(lo, hi, pinned):
        out = []
        for i in range(lo, hi):
            dt = D[i][0].isoformat()
            pins = [k for k in PIN_PAIR[g] if PIN_SINCE.get((g, k), TRACK_START) <= dt] if pinned else []
            conds = [c for c in COND[g] if c["since"] <= dt] if pinned else []
            keys = keys_at(g, dt, active_at(i), pinned)
            t = votes_at(g, D, i, keys, due_at(g, D, i, pins, conds))
            out.append(dict(dt=dt, n=D[i][2], e=next(iter(D[i][1] - set(D[i][2])), None),
                            t=[dict(num=x, v=c, ok=int(x in D[i][1])) for x, c in t]))
        return out

    def summ(R):
        def c(lo, hi):
            v = [d["ok"] for r in R for d in r["t"] if lo <= d["v"] <= hi]
            return [sum(v), len(v)]
        q = [r for r in R if r["t"]]
        return dict(days=len(q), win=sum(any(d["ok"] for d in r["t"]) for r in q),
                    winexp=round(sum(p_any(len(r["t"]), M, K) for r in q), 1),
                    all=c(2, 99), v2=c(2, 2), v3=c(3, 3), v4=c(4, 99))

    live, back = rows(first, n, True), rows(a, first, False)
    return dict(live=summ(live), back=dict(summ(back), draws=len(back)), rows=live[::-1])


def replay(g, D, span):
    """重播最近 span 期。回傳 (目前成立的組合規律集合, 每期事件, 各規律命中表)"""
    n, M, RULES = len(D), BIG[g], ALL_RULES[g]
    start = n - span - WARM
    H = {}
    for key, (_, f) in RULES.items():
        H[key] = {}
        for i in range(start - 10, n):
            c = f(D, i)
            H[key][i] = (bool(c & D[i][1]), p_any(len(c), M, DRAWN[g]), c)
    active, log = set(), []
    for i in range(start, n):
        pin = set(pins_at(g, D[i][0].isoformat()))
        gone = {"near1"} - keys_at(g, D[i][0].isoformat(), {"near1"})      # 539 拆開後，合併的 ±1 不再報斷了／新規律
        new, broke, cool, nkeys = [], [], [], {}
        for key in set(RULES) - gone if gone else RULES:
            w = [H[key][j] for j in range(i - 9, i + 1)]
            h = sum(a for a, _, _ in w)
            p = tail_p([b for _, b, _ in w], h)
            was = key in active or key in pin
            if was and not H[key][i][0]:
                st, j = 0, i - 1
                while j in H[key] and H[key][j][0]:
                    st, j = st + 1, j - 1
                if st >= BREAK_MIN:
                    broke.append("%s（連%d期）" % (RULES[key][0], st))
            if key not in active and p <= P_IN:
                active.add(key)
                if key not in pin:
                    new.append("%s（近10期中%d期）" % (RULES[key][0], h))
                    nkeys[new[-1]] = key
            elif key in active and p > P_OUT:
                active.discard(key)
                if key not in pin:
                    cool.append(RULES[key][0])
        if i < n - span:
            continue
        due_hit, hkeys, gbroke = [], [], set()
        G0, G1 = gap_rules(D, i, M), gap_rules(D, i + 1, M)
        for x, (gp, run, due) in G0.items():
            drawn = x in D[i][1]
            if due == i and drawn:
                due_hit.append(gname(x, gp))
                hkeys.append((due_hit[-1], None))
            elif due == i or drawn:
                broke.append(gname(x, gp) + ("（到期沒開）" if due == i else "（提早開）"))
                gbroke.add(broke[-1])
        for x, (gp, run, due) in G1.items():
            if run == 2 and x not in G0 or (x in G0 and G0[x][0] != gp):
                new.append(gname(x, gp))
        P0, P1 = pair_rules(D, i, PIN_PAIR[g]), pair_rules(D, i + 1, PIN_PAIR[g])
        for (x, k, y) in P0:
            if x in D[i - k][1]:
                if y in D[i][1]:
                    due_hit.append("%02d後第%d期開%02d" % (x, k, y))
                    hkeys.append((due_hit[-1], ("pair", (x, k, y))))
                elif not paused(g, D, i, "pair", (x, k, y)):
                    broke.append("%02d後第%d期開%02d（到期沒開）" % (x, k, y))
        today = D[i][0].isoformat()
        for c in COND[g]:
            s = c["f"](D, i, D[i][0]) if today >= c["since"] else set()       # 加入之前的期數不寫進變化紀錄
            if s and s & D[i][1]:
                due_hit.append("%s看%s" % (c["short"], see(s)))
                hkeys.append((due_hit[-1], ("cond", c["name"])))
            elif s and not paused(g, D, i, "cond", c):
                broke.append("%s看%s（到期沒開）" % (c["short"], see(s)))
        for c in WIN[g]:
            if today < c["since"]:
                continue
            for j in range(i - c["w"], i):
                if fires(c, D, j):
                    k, h, end = win_at(g, D[:i+1], c, j)
                    if end and k == i - j:
                        t = "%s（中%s）" % (c["name"], ff(h))
                        if t not in due_hit:        # 條件連兩期成立、同一期一起結算時只寫一次
                            due_hit.append(t)
                            hkeys.append((t, ("win", c["name"])))
                    elif end and not k and j + c["w"] == i and not paused(g, D, i, "win", c):
                        broke.append("%s（都沒開）" % c["name"])
        for c in AVOID[g]:
            if today < c["since"]:
                continue
            w = cond_hist(g, D, c, i + 1, 40)
            if w and w[-1][0] == i and w[-1][2]:
                st, j = 0, len(w) - 2
                while j >= 0 and not w[j][2]:
                    st, j = st + 1, j - 1
                if st >= BREAK_MIN:
                    broke.append("%s（連%d次沒開，這期開了尾%d）" % (c["name"], st, min(w[-1][1]) % 10))
        for key in P1:
            if key not in P0:
                new.append("%02d後第%d期開%02d（近30期%d次中%d次）" % (key[0], key[1], key[2], P1[key][1], P1[key][0]))
        stop, back = [], []
        if D[i][0].isoformat() >= PAUSE_SINCE:
            cut = D[i][0].isoformat() >= CUT_SINCE
            b0, b1 = pause_list(g, D, i, active, set(P0) | set(P1), i), pause_list(g, D, i + 1, active, set(P0) | set(P1), i)
            if cut:                     # 斷版規則：原本有顯示的，這期一斷就寫「斷了」；沒在顯示的不寫
                broke = [t for t in broke if t in gbroke] + ["%s（連%d次）" % (v[0], v[2]) for k, v in b1.items() if k not in b0]
                due_hit = [t for t, k in hkeys if k not in b0]
                new = [t for t in new if t not in nkeys or ("rule", nkeys[t]) not in b1]
            stop = [] if cut else [v[0] + ("（有開出來）" if k[0] == "avoid" else "（連%d次沒準）" % v[1]) for k, v in b1.items() if k not in b0]
            back = [v[0] for k, v in b0.items() if k not in b1]
        log.append(dict(stop=stop, back=back, dt=D[i][0].isoformat(), n=D[i][2], e=next(iter(D[i][1] - set(D[i][2])), None), broke=broke, hit=due_hit, new=new, cool=cool))
    return active, log, H


def scan(g):
    D = load(g)
    n = len(D)
    active, log, H = replay(g, D, LOG)
    nd = next_date(g, D[-1][0])
    pin = pins_at(g, nd.isoformat())
    keys = keys_at(g, nd.isoformat(), active)
    lost, drop, clash = resolve(g, D, n)
    rules = []
    for key, (name, f) in ALL_RULES[g].items():
        if key not in keys:
            continue
        w = [H[key][j] for j in range(n - 10, n)]
        h = sum(a for a, _, _ in w)
        st, j = 0, n - 1
        while j in H[key] and H[key][j][0]:
            st, j = st + 1, j - 1
        rules.append(dict(name=name, nums=[x for x in sorted(f(D, n)) if x % 10 not in drop], off=paused(g, D, n, "rule", key), seq=[int(a) for a, _, _ in w], hit=h, streak=st,
                          exp=round(sum(b for _, b, _ in w), 1), pin=key in pin, miss=miss_run(g, D, n, "rule", key)))
    rules.sort(key=lambda r: (-(r["hit"] - r["exp"]), -r["streak"]))
    gaps = [dict(num=x, gap=gp, run=run, due=add_draws(g, D[-1][0], due - n + 1).isoformat(),
                 dates=[D[due - gp * q][0].isoformat() for q in range(run + 1, 0, -1)])
            for x, (gp, run, due) in gap_rules(D, n, BIG[g]).items()]
    gaps.sort(key=lambda r: (r["due"], r["num"]))
    pairs = []
    for (x, k, y), (v, t) in pair_rules(D, n, PIN_PAIR[g]).items():
        last = max((j for j in range(n - k, n) if x in D[j][1]), default=None)
        nxt = min((j + k for j in range(n - k, n) if x in D[j][1]), default=None)
        pairs.append(dict(x=x, k=k, y=y, hit=v, tot=t, pin=(x, k, y) in PIN_PAIR[g], miss=miss_run(g, D, n, "pair", (x, k, y)), off=paused(g, D, n, "pair", (x, k, y)), streak=hit_run(g, D, n, "pair", (x, k, y)),
                          due=add_draws(g, D[-1][0], nxt - n + 1).isoformat() if last is not None else None))
    pairs.sort(key=lambda r: (r["due"] or "9", -r["hit"] / max(1, r["tot"])))
    due = due_at(g, D, n, PIN_PAIR[g], COND[g])
    due_nums = [dict(num=x, why=w) for x, _, w in due]
    top = [dict(num=x, v=v) for x, v in votes_at(g, D, n, keys, due)]
    cards = {d["num"] for d in due_nums} | {d["num"] for d in top}
    wins = win_data(g, D)
    cards |= {x for r in wins["rules"] if r["open"] and not r["off"] for x in r["nums"] if x % 10 not in drop}
    return dict(last=log[-1]["dt"], last_n=log[-1]["n"], next=nd.isoformat(), drop=sorted(drop), clash=clash, rules=rules, gaps=gaps, pairs=pairs, conds=cond_list(g, D), avoid=avoid_data(g, D), wins=wins, nope=nope_data(g, D, cards),
                due=due_nums, top=top, log=log[::-1], track=track(g, D), toptrack=top_track(g, D))


def build():
    """產生 data_rules.js；回傳有沒有變動。由 coincidence_scan.py 呼叫（雲端與 Mac 都會跑）"""
    synced = sync_order(load("539"))
    data = dict(games={g: scan(g) for g in GAMES})
    js = ("// 近期規律資料，由 rule_watch.py 產生，請勿手改\n"
          "// 描述近期走勢，不是預測，不構成任何選號建議\n"
          "window.RULEWATCH = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if old == js:
        print("規律追蹤：沒有變動")
        return synced
    open(OUT, "w", encoding="utf-8").write(js)
    print("規律追蹤：已更新 data_rules.js")
    return True


# ── 通知（只在 Mac） ──
def md(s):
    return "%d/%d" % (int(s[5:7]), int(s[8:10]))


def due_text(S):
    by = {}
    for d in S["due"]:
        by.setdefault(d["num"], []).append(d["why"])
    grp = {}                    # 理由相同的號碼併在一起（條件尾數一次 3～5 顆）
    for x, w in sorted(by.items()):
        grp.setdefault("／".join(w), []).append(x)
    return "、".join(["%s（%s）" % (ff(xs), w) for w, xs in grp.items()] +
                    ["%s（%s，剩%d期）" % (ff(x for x in r["nums"] if x % 10 not in S["drop"]), r["name"], o["left"]) for r in S["wins"]["rules"] if not r["off"] for o in r["open"] if [x for x in r["nums"] if x % 10 not in S["drop"]]])


def result_text(g, e):
    parts = []
    for tag, k in (("斷了", "broke"), ("新規律", "new"), ("到期有開", "hit"), ("退燒", "cool"), ("先暫停", "stop"), ("放回來", "back")):
        if e[k]:
            parts.append("%s：%s" % (tag, "、".join(e[k])))
    return "%s %s 開 %s｜%s" % (NAMES[g], md(e["dt"]), ff(e["n"]) + (" 特%02d" % e["e"] if e["e"] else ""), "｜".join(parts)) if parts else ""


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:  # noqa: BLE001  第一次跑或檔案壞掉
        return {}


def save_state(st):
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, STATE)


def desktop(title, msg):
    q = lambda s: s.replace("\\", "").replace('"', "")
    subprocess.run(["osascript", "-e", 'display notification "%s" with title "%s" sound name "Glass"' % (q(msg), q(title))],
                   capture_output=True, timeout=20)


def notify(now=None, send=desktop):
    now = now or datetime.now(TW)
    st = load_state()
    q = st.setdefault("queue", [])
    for g in GAMES:
        S = scan(g)
        first = "res_" + g not in st
        # 開獎結果：每期只通知一次；該彩種第一次啟用只記住目前期數，不補發舊事件
        if st.get("res_" + g) != S["last"]:
            for e in S["log"][::-1]:        # 一次補進好幾期時，每期各自說明
                t = "" if first or e["dt"] <= st.get("res_" + g, "") else result_text(g, e)
                if t:
                    send("📐 規律變化", t)
                    q.append(dict(t=t, exp=None))
            st["res_" + g] = S["last"]
        # 到期提醒：開獎前才發。539、六合當天 10:00 起；F5（早上 10:30 開）前一天晚上起
        nd = date.fromisoformat(S["next"])
        lead = datetime(nd.year, nd.month, nd.day, 10, tzinfo=TW) if g != "f5" else \
            datetime(nd.year, nd.month, nd.day, 10, tzinfo=TW) - timedelta(hours=12)
        close = datetime(nd.year, nd.month, nd.day, *CLOSE[g], tzinfo=TW)
        if due_text(S) and lead <= now < close and st.get("due_" + g) != S["next"]:
            t = "%s %s 到期：%s" % (NAMES[g], md(S["next"]), due_text(S))
            send("⏰ 規律牌到期", t)
            q.append(dict(t=t, exp=close.isoformat()))
            st["due_" + g] = S["next"]
    save_state(st)


def digest(now=None):
    now = now or datetime.now(TW)
    st = load_state()
    live = [m["t"] for m in st.get("queue", []) if not m["exp"] or datetime.fromisoformat(m["exp"]) > now]
    st["queue"] = []
    if st.get("res_539"):
        save_state(st)
    print("\n".join(live) if live else "（沒有新的規律通知）")


def show():
    for g in GAMES:
        S = scan(g)
        print("\n══ %s｜最新 %s 開 %s｜下一期 %s" % (NAMES[g], S["last"], ff(S["last_n"]), S["next"]))
        print("到期：", due_text(S) or "無")
        for t, k in (("正式", "live"), ("回推", "back")):
            v = S["track"][k]
            print("中獎追蹤（%s）：%d 期有到期號碼，%d 期有中；%d 顆中 %d 顆（隨機約 %s%%）；間隔 %s 帶號 %s 條件 %s" % (
                t, v["days"], v["win"], v["all"][1], v["all"][0], S["track"]["rnd"], v["gap"], v["pair"], v["cond"]))
        for r in S["track"]["rows"][:3]:
            print("  ", r["dt"], "開", ff(r["n"]), "｜到期", " ".join("%02d%s" % (d["num"], "✓" if d["ok"] else "✗") for d in r["due"]) or "無")
        for t, k in (("正式", "live"), ("回推", "back")):
            v = S["toptrack"][k]
            print("多條點到追蹤（%s）：%d 期 %d 顆中 %d 顆；×2 %s ×3 %s ×4以上 %s；%d 期至少中一顆（隨機約 %s）" % (
                t, v["days"], v["all"][1], v["all"][0], v["v2"], v["v3"], v["v4"], v["win"], v["winexp"]))
        for r in S["toptrack"]["rows"][:3]:
            print("  ", r["dt"], "開", ff(r["n"]), "｜多條點到", " ".join("%02d×%d%s" % (d["num"], d["v"], "✓" if d["ok"] else "") for d in r["t"]) or "無")
        for r in S["rules"]:
            if r["off"]:
                continue
            print("  %s 近10期%d（隨機%.1f）連%d %s → %s" % ("📌" if r["pin"] else "🆕", r["hit"], r["exp"], r["streak"], r["name"], ff(r["nums"])))
        for r in S["gaps"]:
            print("  間隔 %02d 每%d期 ×%d → %s" % (r["num"], r["gap"], r["run"], r["due"]))
        for r in S["pairs"]:
            if r["off"]:
                continue
            print("  帶號 %02d後第%d期開%02d %d/%d → %s" % (r["x"], r["k"], r["y"], r["hit"], r["tot"], r["due"]))
        for r in S["conds"]:
            if r["off"]:
                continue
            print("  條件 %s 近%d次中%d（隨機%.1f）連%d → %s" % (r["name"], r["tot"], r["hit"], r["exp"], r["streak"],
                                                       "%s %s" % (r["due"], ff(r["nums"])) if r["due"] else r["wait"]))
        for r in S["avoid"]["rules"]:
            if r["off"]:
                continue
            print("  不出 %s 近%d次沒開%d（隨機%.1f）連%d → %s" % (r["name"], r["tot"], r["hit"], r["exp"], r["streak"],
                                                       "尾%d" % r["tail"] if r["tail"] is not None else r["wait"]))
        for r in S["wins"]["rules"]:
            if r["off"]:
                continue
            print("  幾期內 %s 近%d次中%d（隨機%.1f）連%d → %s" % (r["name"], r["tot"], r["hit"], r["exp"], r["streak"],
                  "、".join("%s 觸發，剩%d期（到 %s）" % (o["dt"], o["left"], o["end"]) for o in r["open"]) or r["wait"]))
        off = [(r.get("name") or "%02d後第%d期開%02d" % (r["x"], r["k"], r["y"]), r["miss"]) for L in (S["rules"], S["pairs"], S["conds"], S["wins"]["rules"], S["avoid"]["rules"], S["nope"]["rules"]) for r in L if r["off"] and r["streak"] < BACK_AT]
        print("斷版不顯示：", "、".join("%s（連%d次沒準）" % z for z in off) or "無")
        for z in S["clash"]:
            print("衝突：不出尾%d（連%d，%s） vs %s（連%d，%s） → %s" % (z["t"], z["a"], z["avoid"], z["rule"], z["b"], ff(z["nums"]),
                  "留規律牌" if z["b"] > z["a"] else "留不出尾數" if z["b"] < z["a"] else "一樣久，都不顯示"))
        if S["wins"]["rules"]:
            print("幾期內開追蹤：%d 次準 %d 次（隨機約 %s）" % (S["wins"]["tot"], S["wins"]["ok"], S["wins"]["exp"]))
        print("不出尾數追蹤：%d 次準 %d 次（隨機約 %s）" % (S["avoid"]["tot"], S["avoid"]["ok"], S["avoid"]["exp"]))
        for r in S["nope"]["rules"]:
            if not r["off"]:
                print("  不出號 %s 近%d次準%d（隨機%.1f）連%d → %s" % (r["name"], r["tot"], r["hit"], r["exp"], r["streak"], "%02d" % r["num"] if r["num"] else r["wait"]))
        print("不出號碼：", " ".join("%02d%s" % (z["num"], "⚠️衝突" if z["clash"] else "") for z in S["nope"]["next"]) or "無", "｜追蹤 %d 次準 %d 次（隨機約 %s）" % (S["nope"]["tot"], S["nope"]["ok"], S["nope"]["exp"]))
        print("重疊：", " ".join("%02d(%d)" % (t["num"], t["v"]) for t in S["top"]))
        for e in S["log"][:5]:
            print(" ", e["dt"], ff(e["n"]), {k: e[k] for k in ("broke", "new", "hit", "cool", "stop", "back") if e[k]})


def replay_report():
    for g in GAMES:
        D = load(g)
        _, log, _ = replay(g, D, 300)
        c = {k: sum(len(e[k]) for e in log) / len(log) for k in ("broke", "new", "hit", "cool")}
        c["新：組合型"] = sum("近10期" in t for e in log for t in e["new"]) / len(log)
        c["新：間隔"] = sum("近" not in t for e in log for t in e["new"]) / len(log)
        c["新：帶號"] = sum("近30期" in t for e in log for t in e["new"]) / len(log)
        c["有事件的期數比例"] = sum(any(e[k] for k in ("broke", "new", "hit", "cool")) for e in log) / len(log)
        print(NAMES[g], {k: round(v, 2) for k, v in c.items()})


if __name__ == "__main__":
    if "--show" in sys.argv:
        show()
    elif "--digest" in sys.argv:
        digest()
    elif "--replay" in sys.argv:
        replay_report()
    else:
        build()
        notify()
