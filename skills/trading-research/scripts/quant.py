#!/usr/bin/env python3
"""quant.py: exact indicators and risk numbers from a price CSV (stdlib only).

  quant.py prices.csv [--bench bench.csv] [--crypto] [--json]

--crypto: 365 bars a year (24/7 markets) instead of 252.

CSV needs a header with `date` and `close` (case-insensitive; `adj close`
preferred when present); `high`, `low`, `volume` are used when present.
Rows may be in any date order. Prints only the computed results, never the
raw rows, so a year of bars costs a few hundred tokens.
"""
import csv
import json
import math
import sys


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"{path}: no rows")
    keys = {k.lower().strip(): k for k in rows[0]}
    def col(*names):
        for n in names:
            if n in keys:
                return keys[n]
    cd, cc = col("date", "time", "timestamp"), col("adj close", "adj_close", "close", "price")
    if not cd or not cc:
        sys.exit(f"{path}: needs date and close columns, got {list(rows[0])}")
    ch, cl, cv = col("high"), col("low"), col("volume")
    out = []
    for r in rows:
        try:
            c = float(str(r[cc]).replace(",", ""))
        except ValueError:
            continue
        f = lambda k: float(str(r[k]).replace(",", "")) if k and r.get(k) not in (None, "") else None
        out.append((r[cd], c, f(ch), f(cl), f(cv)))
    out.sort(key=lambda x: x[0])
    return out


def sma(xs, n):
    return [None if i + 1 < n else sum(xs[i + 1 - n:i + 1]) / n for i in range(len(xs))]


def ema(xs, n):
    k, out, e = 2 / (n + 1), [], None
    for i, x in enumerate(xs):
        e = (sum(xs[:n]) / n if i == n - 1 else None) if e is None else x * k + e * (1 - k)
        out.append(e)
    return out


def rsi(xs, n=14):
    out = [None] * len(xs)
    if len(xs) <= n:
        return out
    g = [max(xs[i] - xs[i - 1], 0) for i in range(1, len(xs))]
    l = [max(xs[i - 1] - xs[i], 0) for i in range(1, len(xs))]
    ag, al = sum(g[:n]) / n, sum(l[:n]) / n
    for i in range(n, len(xs)):
        if i > n:
            ag = (ag * (n - 1) + g[i - 1]) / n
            al = (al * (n - 1) + l[i - 1]) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def stdev(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0


def rets(xs):
    return [xs[i] / xs[i - 1] - 1 for i in range(1, len(xs))]


def max_dd(dates, xs):
    peak, pd, best = xs[0], dates[0], (0.0, dates[0], dates[0])
    for d, x in zip(dates, xs):
        if x > peak:
            peak, pd = x, d
        dd = x / peak - 1
        if dd < best[0]:
            best = (dd, pd, d)
    return best


def crossings(dates, a, b, label):
    ev = []
    for i in range(1, len(a)):
        if None in (a[i], b[i], a[i - 1], b[i - 1]):
            continue
        if (a[i - 1] - b[i - 1]) * (a[i] - b[i]) < 0:
            ev.append(f"{dates[i]} {label} {'up' if a[i] > b[i] else 'down'}")
    return ev


def analyze(bars, bench=None, year=252):
    d = [b[0] for b in bars]
    c = [b[1] for b in bars]
    r = rets(c)
    res = {"span": f"{d[0]} .. {d[-1]} ({len(c)} bars)", "last_close": c[-1]}
    for name, n in (("1m", year // 12), ("3m", year // 4), ("6m", year // 2), ("1y", year)):
        if len(c) > n:
            res[f"ret_{name}_%"] = round((c[-1] / c[-1 - n] - 1) * 100, 2)
    res["ann_vol_%"] = round(stdev(r) * math.sqrt(year) * 100, 2) if len(r) > 2 else None
    dd = max_dd(d, c)
    res["max_drawdown_%"] = f"{dd[0] * 100:.2f} (peak {dd[1]} -> trough {dd[2]})"
    s50, s200 = sma(c, 50), sma(c, 200)
    res["sma50"] = s50[-1] and round(s50[-1], 4)
    res["sma200"] = s200[-1] and round(s200[-1], 4)
    rs = rsi(c)
    res["rsi14"] = rs[-1] and round(rs[-1], 2)
    e12, e26 = ema(c, 12), ema(c, 26)
    macd = [None if None in (x, y) else x - y for x, y in zip(e12, e26)]
    valid = [m for m in macd if m is not None]
    sig_v = ema(valid, 9) if len(valid) >= 9 else []
    sig = [None] * (len(macd) - len(sig_v)) + sig_v
    res["macd"] = macd[-1] and round(macd[-1], 4)
    res["macd_signal"] = sig[-1] and round(sig[-1], 4)
    if len(c) >= 20:
        m, sd = sum(c[-20:]) / 20, stdev(c[-20:])
        res["bollinger20"] = {"lower": round(m - 2 * sd, 4), "mid": round(m, 4), "upper": round(m + 2 * sd, 4)}
    if all(b[2] is not None and b[3] is not None for b in bars[-15:]) and len(bars) > 15:
        tr = [max(bars[i][2] - bars[i][3], abs(bars[i][2] - c[i - 1]), abs(bars[i][3] - c[i - 1]))
              for i in range(len(bars) - 14, len(bars))]
        res["atr14"] = round(sum(tr) / 14, 4)
    res["1y_high"], res["1y_low"] = max(c[-year:]), min(c[-year:])
    ev = crossings(d, c, s50, "close x sma50")[-3:] + crossings(d, s50, s200, "sma50 x sma200")[-3:]
    ev += crossings(d, macd, sig, "macd x signal")[-3:]
    ev += [f"{d[i]} rsi {'>70' if rs[i] > 70 else '<30'}" for i in range(1, len(rs))
           if rs[i] is not None and rs[i - 1] is not None and
           ((rs[i] > 70 >= rs[i - 1]) or (rs[i] < 30 <= rs[i - 1]))][-3:]
    res["recent_events"] = sorted(ev)
    if bench:
        bm = {b[0]: b[1] for b in bench}
        common = [(x, bm[x[0]]) for x in bars if x[0] in bm]
        if len(common) > 30:
            a = rets([x[0][1] for x in common])
            b = rets([x[1] for x in common])
            ma, mb = sum(a) / len(a), sum(b) / len(b)
            cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (len(a) - 1)
            vb = stdev(b) ** 2
            res["beta"] = round(cov / vb, 3) if vb else None
            res["correlation"] = round(cov / (stdev(a) * stdev(b)), 3) if stdev(a) and stdev(b) else None
            res["bench_overlap_bars"] = len(common)
    return res


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    bench = None
    if "--bench" in args:
        i = args.index("--bench")
        bench = load(args[i + 1])
        del args[i:i + 2]
    as_json = "--json" in args
    year = 365 if "--crypto" in args else 252
    args = [a for a in args if a not in ("--json", "--crypto")]
    res = analyze(load(args[0]), bench, year)
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for k, v in res.items():
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
