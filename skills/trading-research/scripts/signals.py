#!/usr/bin/env python3
"""Score trading signals against real candles.

usage:
  signals.py SIGNALS.csv [--interval 1h] [--expiry-h 24] [--max-h 168]
             [--fee 0.05] [--be-after-tp1] [--candles DIR] [--json] [--out FILE]

SIGNALS.csv columns (header required; extra columns ignored):
  time      signal time, ISO 8601; no offset = Asia/Seoul (KST)
  symbol    BTC, BTC_USDT, BTCUSDT (-> Gate.io USDT perpetual) or KRW-BTC (-> Upbit)
  side      long | short   (also buy/sell, 롱/숏)
  entry     price, a range "100-102" (midpoint, limit) or empty / "market"
  stop      stop-loss price
  tp1..tp5  take-profit prices (at least one); position is split equally
  leverage  optional, default 1 (only scales the % result)

Rules (conservative, stated in the report):
  - Limit entry fills when price trades at or through it (long: low <= entry,
    short: high >= entry) before --expiry-h, otherwise "not filled". Scored
    at the signal's entry price. Market entry = open of the first
    candle at/after the signal time.
  - If stop and a target fall inside the same candle, the stop counts first.
  - --be-after-tp1 moves the stop to entry once TP1 is hit.
  - Still open after --max-h: closed at that candle's close ("timeout").
  - Fees: --fee percent per side, on the notional, times leverage.
Results in R (risk multiples: 1R = entry-to-stop distance) and in %.
Stdlib only. Candles are cached in ~/.cache/trading-research/candles.
"""
import argparse, csv, json, math, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
IV = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}
UA = {"User-Agent": "Mozilla/5.0 (research script)"}
CACHE = os.path.expanduser("~/.cache/trading-research/candles")


def die(msg):
    print(msg, file=sys.stderr); sys.exit(2)


def fmt(x):
    return "-" if x is None else (f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.6g}")


def num(x):
    x = (x or "").replace(",", "").strip()
    return float(x) if x else None


def parse_time(s):
    s = s.strip().replace("/", "-")
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        die(f"bad time: {s!r} (use ISO, e.g. 2026-12-20 14:30)")
    return t if t.tzinfo else t.replace(tzinfo=KST)


def norm_symbol(s):
    s = s.strip().upper()
    if s.startswith("KRW-"):
        return "upbit", s
    s = s.replace("/", "").replace("-", "").replace("_", "").replace(".P", "")
    if s.endswith("PERP"):
        s = s[:-4]
    if s.endswith("USDT"):
        s = s[:-4]
    return "gate", s + "_USDT"


def get_json(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return json.load(r)
        except Exception as e:
            if i == 3:
                raise
            time.sleep(1.5 * (i + 1))


def fetch(venue, sym, interval, start, end):
    """Candles [(ts, o, h, l, c)] covering [start, end] (epoch seconds)."""
    step = IV[interval]
    out = {}
    if venue == "gate":
        t = start
        while t <= end:
            t2 = min(end, t + step * 1900)
            url = ("https://api.gateio.ws/api/v4/futures/usdt/candlesticks?"
                   f"contract={sym}&interval={interval}&from={t}&to={t2}")
            for k in get_json(url):
                out[int(k["t"])] = (int(k["t"]), float(k["o"]), float(k["h"]), float(k["l"]), float(k["c"]))
            t = t2 + step
    else:  # upbit, newest first, paged with `to`
        unit = {"1m": "minutes/1", "5m": "minutes/5", "15m": "minutes/15", "30m": "minutes/30",
                "1h": "minutes/60", "4h": "minutes/240", "1d": "days"}[interval]
        to = end + step
        while True:
            q = datetime.fromtimestamp(to, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            url = (f"https://api.upbit.com/v1/candles/{unit}?market={sym}&count=200&to="
                   + urllib.request.quote(q))
            rows = get_json(url)
            if not rows:
                break
            for k in rows:
                ts = int(datetime.fromisoformat(k["candle_date_time_utc"]).replace(tzinfo=timezone.utc).timestamp())
                out[ts] = (ts, k["opening_price"], k["high_price"], k["low_price"], k["trade_price"])
            oldest = min(out)
            if oldest <= start or len(rows) < 200:
                break
            to = oldest
            time.sleep(0.12)
    return [out[k] for k in sorted(out) if start - step <= k <= end]


def candles_for(venue, sym, interval, start, end, cdir):
    if cdir:  # offline: DIR/<SYMBOL>.csv with ts|time,open,high,low,close
        p = os.path.join(cdir, sym + ".csv")
        if not os.path.exists(p):
            die(f"missing candles file {p}")
        rows = []
        for r in csv.DictReader(open(p, encoding="utf-8")):
            ts = r.get("ts") or r.get("time") or r.get("date")
            ts = int(float(ts)) if ts.replace(".", "").isdigit() else int(parse_time(ts).timestamp())
            rows.append((ts, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
        return [k for k in sorted(rows) if start - IV[interval] <= k[0] <= end]
    os.makedirs(CACHE, exist_ok=True)
    key = os.path.join(CACHE, f"{venue}_{sym}_{interval}_{start}_{end}.json")
    if os.path.exists(key):
        return [tuple(x) for x in json.load(open(key))]
    rows = fetch(venue, sym, interval, start, end)
    if end < time.time() - 2 * IV[interval]:  # only cache closed history
        json.dump(rows, open(key, "w"))
    return rows


def simulate(sig, candles, a):
    side, stop, tps = sig["side"], sig["stop"], sig["tps"]
    sgn = 1 if side == "long" else -1
    t0 = int(sig["time"].timestamp())
    cs = [c for c in candles if c[0] + IV[a.interval] > t0]  # candle containing t0 onward
    res = {"status": "", "fill_time": "", "entry": None, "exit_time": "", "hits": 0, "R": None, "pct": None}
    if not cs:
        res["status"] = "no data"; return res
    # entry
    i = 0
    if sig["entry"] is None:
        entry = cs[0][1]
    else:
        entry = sig["entry"]
        limit = t0 + a.expiry_h * 3600
        while i < len(cs) and cs[i][0] <= limit:
            # a long limit fills once price trades at or below it (a short: at
            # or above), including a gap through it; scored at the signal price
            if (cs[i][3] <= entry) if sgn > 0 else (cs[i][2] >= entry):
                break
            i += 1
        else:
            res["status"] = "not filled"; return res
        if i >= len(cs):
            res["status"] = "not filled"; return res
    res["entry"] = entry
    res["fill_time"] = datetime.fromtimestamp(cs[i][0], KST).strftime("%m-%d %H:%M")
    risk = abs(entry - stop)
    if risk == 0 or sgn * (entry - stop) <= 0:
        res["status"] = "bad stop"; return res
    tps = [t for t in tps if sgn * (t - entry) > 0]
    if not tps:
        res["status"] = "bad targets"; return res
    part = 1.0 / len(tps)
    left, realized, cur_stop, hits = 1.0, 0.0, stop, 0
    deadline = cs[i][0] + a.max_h * 3600
    status, exit_ts = "timeout", None
    for j in range(i, len(cs)):
        ts, o, h, l, c = cs[j]
        if ts > deadline:
            break
        # stop first when both are inside the candle (conservative);
        # on the fill candle only count moves after entry is plausible: still check
        stop_hit = (l <= cur_stop) if sgn > 0 else (h >= cur_stop)
        if stop_hit:
            realized += left * sgn * (cur_stop - entry) / risk
            left = 0
            status = "stop" if hits == 0 else (f"TP{hits}+BE" if cur_stop == entry else f"TP{hits}+stop")
            exit_ts = ts; break
        while hits < len(tps):
            tp = tps[hits]
            if (h >= tp) if sgn > 0 else (l <= tp):
                realized += part * sgn * (tp - entry) / risk
                left -= part; hits += 1
                if hits == 1 and a.be_after_tp1:
                    cur_stop = entry
            else:
                break
        if hits == len(tps):
            status, exit_ts = f"TP{hits} (all)", ts; left = 0; break
        exit_ts = ts
    if left > 1e-9:  # timeout / still open: close the rest at last close
        last_c = [x for x in cs if x[0] <= deadline][-1][4]
        realized += left * sgn * (last_c - entry) / risk
        if status == "timeout" and deadline > time.time():
            status = "open"
        if hits:
            status = f"TP{hits}+{status}"
    res["status"], res["hits"] = status, hits
    res["exit_time"] = datetime.fromtimestamp(exit_ts, KST).strftime("%m-%d %H:%M") if exit_ts else ""
    risk_pct = risk / entry * 100
    fee = 2 * a.fee * sig["lev"]
    res["R"] = round(realized - fee / (risk_pct * sig["lev"]) if risk_pct else realized, 3)
    res["pct"] = round(realized * risk_pct * sig["lev"] - fee, 3)
    return res


def main():
    ap = argparse.ArgumentParser(description="Score trading signals against candles.")
    ap.add_argument("signals")
    ap.add_argument("--interval", default="1h", choices=list(IV))
    ap.add_argument("--expiry-h", type=float, default=24, help="hours a limit entry may wait (24)")
    ap.add_argument("--max-h", type=float, default=168, help="hours before a trade is closed (168)")
    ap.add_argument("--fee", type=float, default=0.05, help="fee %% per side (0.05)")
    ap.add_argument("--be-after-tp1", action="store_true")
    ap.add_argument("--candles", help="offline candle CSV dir (SYMBOL.csv)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="write per-signal CSV here")
    a = ap.parse_args()

    sigs = []
    for n, r in enumerate(csv.DictReader(open(a.signals, encoding="utf-8-sig")), 2):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        side = r.get("side", "").lower()
        side = {"buy": "long", "롱": "long", "매수": "long", "sell": "short", "숏": "short", "매도": "short"}.get(side, side)
        if side not in ("long", "short"):
            die(f"line {n}: side must be long/short")
        e = r.get("entry", "")
        if not e or e.lower() == "market":
            entry = None
        elif "-" in e.strip("-"):
            lo, hi = (float(x.replace(",", "")) for x in e.split("-", 1))
            entry = (lo + hi) / 2
        else:
            entry = num(e)
        tps = [num(r[k]) for k in ("tp1", "tp2", "tp3", "tp4", "tp5") if num(r.get(k))]
        if num(r.get("stop")) is None or not tps:
            die(f"line {n}: need stop and at least tp1")
        venue, sym = norm_symbol(r["symbol"])
        sigs.append({"line": n, "time": parse_time(r["time"]), "venue": venue, "sym": sym, "side": side,
                     "entry": entry, "stop": num(r["stop"]), "tps": tps, "lev": num(r.get("leverage")) or 1})
    if not sigs:
        die("no signals")

    rows = []
    groups = {}
    for s in sigs:
        groups.setdefault((s["venue"], s["sym"]), []).append(s)
    for (venue, sym), ss in groups.items():
        st = int(min(s["time"] for s in ss).timestamp()) - IV[a.interval]
        en = int(max(s["time"] for s in ss).timestamp() + (a.expiry_h + a.max_h) * 3600)
        en = min(en, int(time.time()))
        try:
            cs = candles_for(venue, sym, a.interval, st, en, a.candles)
        except Exception as e:
            for s in ss:
                rows.append((s, {"status": f"fetch error: {e}"[:60], "R": None, "pct": None, "hits": 0,
                                 "entry": None, "fill_time": "", "exit_time": ""}))
            continue
        for s in ss:
            rows.append((s, simulate(s, cs, a)))
    rows.sort(key=lambda x: x[0]["time"])

    done = [r for s, r in rows if r["R"] is not None and r["status"] != "open"]
    wins = [r for r in done if r["R"] > 0]
    eq, peak, mdd = 0.0, 0.0, 0.0
    for r in done:
        eq += r["R"]; peak = max(peak, eq); mdd = min(mdd, eq - peak)
    gross_w = sum(r["R"] for r in wins); gross_l = -sum(r["R"] for r in done if r["R"] <= 0)
    summary = {
        "signals": len(rows), "closed": len(done),
        "not_filled": sum(r["status"] == "not filled" for _, r in rows),
        "open": sum(r["status"].endswith("open") for _, r in rows),
        "win_rate_%": round(100 * len(wins) / len(done), 1) if done else None,
        "avg_R": round(sum(r["R"] for r in done) / len(done), 3) if done else None,
        "total_R": round(eq, 2), "max_drawdown_R": round(mdd, 2),
        "profit_factor": round(gross_w / gross_l, 2) if gross_l else None,
        "avg_%": round(sum(r["pct"] for r in done) / len(done), 2) if done else None,
        "tp1_hit_%": round(100 * sum(r["hits"] >= 1 for r in done) / len(done), 1) if done else None,
        "rules": f"interval {a.interval}, limit expiry {a.expiry_h:g}h, max hold {a.max_h:g}h, fee {a.fee}%/side, "
                 f"stop-first on ambiguous candles{', BE after TP1' if a.be_after_tp1 else ''}",
    }
    by = {}
    for s, r in rows:
        if r["R"] is not None and r["status"] != "open":
            b = by.setdefault(s["sym"], [0, 0, 0.0]); b[0] += 1; b[1] += r["R"] > 0; b[2] += r["R"]

    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["line", "time_kst", "symbol", "side", "entry", "stop", "tps", "status", "fill", "exit", "R", "pct"])
            for s, r in rows:
                w.writerow([s["line"], s["time"].astimezone(KST).strftime("%Y-%m-%d %H:%M"), s["sym"], s["side"],
                            r["entry"], s["stop"], "/".join(str(t) for t in s["tps"]), r["status"],
                            r["fill_time"], r["exit_time"], r["R"], r["pct"]])
    if a.json:
        print(json.dumps({"summary": summary, "by_symbol": {k: {"n": v[0], "wins": v[1], "R": round(v[2], 2)} for k, v in by.items()},
                          "signals": [{"line": s["line"], "symbol": s["sym"], "side": s["side"], **r} for s, r in rows]},
                         ensure_ascii=False, default=str))
        return
    print("time(KST)    symbol        side   entry        status          R       %")
    for s, r in rows[:60]:
        e = fmt(r["entry"])
        R = f"{r['R']:+.2f}" if r["R"] is not None else "   -"
        P = f"{r['pct']:+.2f}" if r["pct"] is not None else "   -"
        print(f"{s['time'].astimezone(KST):%m-%d %H:%M}  {s['sym']:<12}  {s['side']:<5}  {e:<12}  {r['status']:<14}  {R:>6}  {P:>6}")
    if len(rows) > 60:
        print(f"... {len(rows) - 60} more (use --out FILE)")
    print("\nSUMMARY " + json.dumps(summary, ensure_ascii=False))
    if len(by) > 1:
        srt = sorted(by.items(), key=lambda x: -x[1][2])
        f = lambda xs: ", ".join(f"{k} {v[0]}T {v[1]}W {v[2]:+.2f}R" for k, v in xs)
        print("BEST " + f(srt[:5]) + ("\nWORST " + f(srt[-5:][::-1]) if len(srt) > 5 else ""))
        sides = {}
        for s, r in rows:
            if r["R"] is not None and r["status"] != "open":
                b = sides.setdefault(s["side"], [0, 0, 0.0]); b[0] += 1; b[1] += r["R"] > 0; b[2] += r["R"]
        print("BY SIDE " + f(sorted(sides.items())))


if __name__ == "__main__":
    main()
