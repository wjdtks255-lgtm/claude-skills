#!/usr/bin/env python3
"""prices.py: download daily bars to CSV for quant.py (stdlib only).

  prices.py TICKER [--days N] [--out FILE]

Source is picked from the ticker:
  005930, 035720      6-digit KRX code  -> Naver (KRW, adjusted per Naver)
  KRW-BTC, KRW-ETH    Upbit market      -> Upbit (KRW, 24/7: use quant.py --crypto)
  anything else       Yahoo Finance     -> AAPL, 005930.KS, 247540.KQ, ^KS11, ^GSPC, BTC-USD
Prints only the file path, row count and date span (never the rows).
"""
import csv
import datetime as dt
import json
import os
import re
import ssl
import sys
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}


def ctx():
    for k in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
        if os.environ.get(k) and os.path.exists(os.environ[k]):
            return ssl.create_default_context(cafile=os.environ[k])
    return ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30, context=ctx()) as r:
        return r.read()


def naver(code, days):
    raw = get(f"https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count={days}&requestType=0")
    text = raw.decode("euc-kr", "replace")
    rows = []
    for item in re.findall(r'data="([^"]+)"', text):
        d, o, h, l, c, v = item.split("|")
        rows.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", o, h, l, c, v))
    return rows


def upbit(market, days):
    rows, to = {}, None
    while len(rows) < days:
        n = min(200, days - len(rows))
        url = f"https://api.upbit.com/v1/candles/days?market={market}&count={n}"
        if to:
            url += "&to=" + urllib.request.quote(to)
        batch = json.loads(get(url))
        if not batch:
            break
        for b in batch:
            d = b["candle_date_time_kst"][:10]
            rows[d] = (d, b["opening_price"], b["high_price"], b["low_price"],
                       b["trade_price"], b["candle_acc_trade_volume"])
        to = batch[-1]["candle_date_time_utc"].replace("T", " ")
        if len(batch) < n:
            break
        time.sleep(0.15)
    return sorted(rows.values())


def yahoo(sym, days):
    rng = "1y" if days <= 260 else "2y" if days <= 520 else "5y" if days <= 1300 else "max"
    q = urllib.request.quote(sym, safe="")
    data = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?range={rng}&interval=1d"))
    res = data["chart"]["result"][0]
    ts, quote = res["timestamp"], res["indicators"]["quote"][0]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose")
    tz = dt.timedelta(seconds=res["meta"].get("gmtoffset", 0))
    rows = []
    for i, t in enumerate(ts):
        c = adj[i] if adj and adj[i] is not None else quote["close"][i]
        if c is None:
            continue
        d = (dt.datetime.fromtimestamp(t, dt.timezone.utc) + tz).date().isoformat()
        r4 = lambda x: None if x is None else round(x, 4)
        rows.append((d, r4(quote["open"][i]), r4(quote["high"][i]), r4(quote["low"][i]), r4(c), quote["volume"][i]))
    return rows[-days:]


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    days = int(a[a.index("--days") + 1]) if "--days" in a else 400
    tick = a[0]
    out = a[a.index("--out") + 1] if "--out" in a else re.sub(r"[^\w.-]", "_", tick) + ".csv"
    if re.fullmatch(r"\d{6}", tick):
        src, rows = "naver", naver(tick, days)
    elif re.fullmatch(r"KRW-[A-Z0-9]+", tick.upper()):
        src, rows = "upbit", upbit(tick.upper(), days)
    else:
        src, rows = "yahoo", yahoo(tick, days)
    if not rows:
        sys.exit(f"{tick}: no data from {src}")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume"])
        w.writerows(rows)
    print(f"{out}: {len(rows)} rows {rows[0][0]}..{rows[-1][0]} (source {src}, last close {rows[-1][4]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
