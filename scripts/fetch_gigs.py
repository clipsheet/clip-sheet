#!/usr/bin/env python3
"""Pull all public Content Rewards campaign pages, keep live ones with budget left,
write gigs.json. Polite: 4 parallel requests, short pauses."""
import re, json, sys, time, urllib.request, concurrent.futures as cf, datetime

UA = {"User-Agent": "ClipSheet-gig-digest/0.1"}
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            time.sleep(2 + i * 3)
    return None

def money(s):
    m = re.search(r"\$([\d,]+(?:\.\d+)?)", s or "")
    return float(m.group(1).replace(",", "")) if m else None

def parse(url, md):
    f = dict(re.findall(r"^- ([A-Za-z ()]+): (.+)$", md, re.M))
    rates = re.findall(r"^- (\w[\w ]*): \$([\d.]+)(?:–\$([\d.]+))? per 1,000 views; min payout \$([\d.,]+); max payout \$([\d.,]+)", md, re.M)
    hi = [float(r[2] or r[1]) for r in rates]
    lo = [float(r[1]) for r in rates]
    rate_txt = f.get("Rate", "")
    nums = [float(x) for x in re.findall(r"\$([\d.]+)", rate_txt)]
    title = md.splitlines()[0].lstrip("# ").strip()
    return {
        "url": url,
        "name": f.get("Campaign", title),
        "brand": f.get("Brand", ""),
        "status": f.get("Status", ""),
        "model": f.get("Payout model", ""),
        "rate_text": rate_txt,
        "rate_max": max(hi + nums) if (hi or nums) else None,
        "rate_min": min(lo + nums) if (lo or nums) else None,
        "platforms": f.get("Platforms", ""),
        "budget": money(f.get("Budget")),
        "left": money(f.get("Budget left (estimate)")),
        "launched": f.get("Launched", ""),
        "categories": f.get("Categories", ""),
        "max_payout": max([float(r[4].replace(",", "")) for r in rates], default=None),
        "min_payout": min([float(r[3].replace(",", "")) for r in rates], default=None),
        "updated": (re.search(r"^Updated: (.+)$", md, re.M) or [None, ""])[1],
    }

def main(out):
    sm = get("https://contentrewards.com/sitemap-campaigns.xml") or ""
    urls = re.findall(r"<loc>(https://contentrewards.com/c/campaigns/[^<]+)</loc>", sm)
    print(len(urls), "campaign pages", file=sys.stderr)
    rows = []
    def one(u):
        md = get(u + ".md"); time.sleep(0.3)
        return parse(u, md) if md and md.startswith("#") else None
    with cf.ThreadPoolExecutor(4) as ex:
        for r in ex.map(one, urls):
            if r: rows.append(r)
    json.dump({"fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(), "all": rows}, open(out, "w"), indent=1)
    print(len(rows), "parsed", file=sys.stderr)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "gigs.json")
