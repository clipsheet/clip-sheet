#!/usr/bin/env python3
"""Pull the public brand list from vues.app/campaigns (brands with live campaigns,
all-time views / payouts) -> vues.json. Vues keeps exact rates inside its app,
so rows carry no CPM. Never fails the daily job: on any error it writes an empty list."""
import re, json, sys, time, html, urllib.request, datetime

UA = {"User-Agent": "ClipSheet-gig-digest/0.1"}
BASE = "https://vues.app"

def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            time.sleep(2 + i * 3)
    return None

def text(frag):
    t = re.sub(r"<[^>]+>", " ", frag)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()

NUM = {"k": 1e3, "m": 1e6, "b": 1e9}
def num(s):
    m = re.match(r"([\d.,]+)\s*([kmb]?)", (s or "").lower())
    if not m: return None
    return float(m.group(1).replace(",", "")) * NUM.get(m.group(2), 1)

ROW = re.compile(r"^(?P<name>.+?)\s+(?:(?P<live>\d+)\s+live\s+)?(?P<views>[\d.,]+\s*[KMB]?)\s+views\s+"
                 r"\$(?P<paid>[\d.,]+\s*[kKmM]?)\+?\s+paid out\s+(?P<clips>[\d.,]+\s*[KMB]?)\s+clips", re.I)
# Brands we have checked as casino / sports betting / sweepstakes / prediction markets.
GAMBLING_SLUGS = {"roobet", "duel", "crowncoins", "polymarket", "betpanda", "cashy", "betonline", "legendz",
                  "novig", "thrill", "yeet", "chexx", "rebet", "moozi", "bitfortune", "degencity", "duelbits",
                  "packdraw", "underdog", "stake", "shuffle", "rollbit", "kalshi"}
GAMBLING = re.compile(r"casino|\bbet(s|ting)?\b|sportsbook|sweepstake|gambl|wager|slots|prediction market|degen", re.I)

def main(out):
    rows = []
    try:
        page = get(BASE + "/campaigns") or ""
        seen = set()
        for href, inner in re.findall(r'<a[^>]+href="(/campaigns/[a-z0-9-]+)"[^>]*>(.*?)</a>', page, re.S):
            if href in seen: continue
            m = ROW.match(text(inner))
            if not m: continue
            seen.add(href)
            live = int(m["live"] or 0)
            if live <= 0: continue
            rows.append({"slug": href.rsplit("/", 1)[-1], "url": BASE + href, "brand": m["name"].strip(),
                         "live": live, "views": num(m["views"]), "paid": num(m["paid"]), "clips": num(m["clips"])})
        for r in rows:   # one light request per brand for its one-line description
            p = get(r["url"]) or ""; time.sleep(0.4)
            md = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', p) or \
                 re.search(r'<meta[^>]+content="([^"]*)"[^>]+name="description"', p)
            desc = html.unescape(md.group(1)) if md else ""
            cat = re.match(r"^(.+?) clips with", desc)
            r["desc"] = desc
            r["category"] = cat.group(1).strip() if cat else ""
            r["gambling"] = r["slug"] in GAMBLING_SLUGS or bool(GAMBLING.search(desc + " " + text(p)[:3000]))
    except Exception as ex:
        print("vues fetch failed:", ex, file=sys.stderr)
    json.dump({"fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(), "brands": rows},
              open(out, "w"), indent=1)
    print(len(rows), "Vues brands with live campaigns,", sum(r["live"] for r in rows), "campaigns", file=sys.stderr)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "vues.json")
