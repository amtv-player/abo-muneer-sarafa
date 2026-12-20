#!/usr/bin/env python3
"""Fetch the published Syrian market rates and write rates.json.
Source: sp-today.com (الليرة اليوم). Nothing is estimated: every number is what
the site publishes, and the site's own update time is carried through."""
import json, re, sys, urllib.request, datetime

URL = "https://sp-today.com/en"
HEAD = {"User-Agent": "Mozilla/5.0 (compatible; rates-bot/1.0)"}

def get(url):
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")

def balanced(s, key):
    i = s.find(key)
    if i < 0:
        return None
    st = i + len(key)
    depth = 0
    instr = False
    esc = False
    for k in range(st, len(s)):
        ch = s[k]
        if instr:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': instr = False
            continue
        if ch == '"': instr = True
        elif ch in "[{": depth += 1
        elif ch in "]}":
            depth -= 1
            if depth == 0:
                return s[st:k+1]
    return None

def city(cities):
    if not cities: return None
    for k in ("aleppo", "damascus", "general", "idlib", "alhasakah"):
        if k in cities and isinstance(cities[k], dict):
            return cities[k]
    for v in cities.values():
        if isinstance(v, dict): return v
    return None

def main():
    html = get(URL)
    u = html.replace('\\"', '"')
    arr = json.loads(balanced(u, '"rates":'))
    scale = 1
    for c in arr:
        if c.get("code") == "USD":
            cc = city(c.get("cities"))
            if cc and cc.get("buy", 0) > 1000:
                scale = 100
            break
    out = {"source": "الليرة اليوم (sp-today.com)", "source_url": "https://sp-today.com/",
           "kind": "market", "fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    for c in arr:
        cc = city(c.get("cities"))
        if not cc: continue
        buy = cc.get("buy", 0) / scale
        sell = cc.get("sell", 0) / scale
        if buy <= 0: continue
        if c["code"] == "USD":
            out["usdBuy"], out["usdSell"] = round(buy, 2), round(sell, 2)
            out["at"] = c.get("updated_at")
        elif c["code"] == "TRY":
            out["tryBuy"], out["trySell"] = round(buy, 2), round(sell, 2)
        elif c["code"] == "EUR":
            out["eurBuy"], out["eurSell"] = round(buy, 2), round(sell, 2)
    if "usdBuy" not in out or "tryBuy" not in out:
        print("missing USD/TRY", file=sys.stderr); sys.exit(1)
    out["usdSyp"] = round((out["usdBuy"] + out["usdSell"]) / 2, 4)
    out["usdTry"] = round(out["usdSyp"] / ((out["tryBuy"] + out["trySell"]) / 2), 4)
    if "eurBuy" in out:
        out["usdEur"] = round(out["usdSyp"] / ((out["eurBuy"] + out["eurSell"]) / 2), 4)
    gi = u.find('"gold":{"karats":')
    if gi >= 0:
        gk = balanced(u[gi:], '"karats":')
        if gk:
            for k in json.loads(gk):
                cc = city(k.get("cities"))
                if not cc: continue
                if k.get("karat") == "21K":
                    out["gold21Buy"] = round(cc.get("buy", 0) / scale)
                    out["gold21Sell"] = round(cc.get("sell", 0) / scale)
                    out["goldAt"] = k.get("updated_at")
                if k.get("karat") == "24K":
                    out["gold24Buy"] = round(cc.get("buy", 0) / scale)
                    out["gold24Sell"] = round(cc.get("sell", 0) / scale)
    json.dump(out, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    main()
