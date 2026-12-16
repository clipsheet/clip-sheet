#!/usr/bin/env python3
"""gigs.json (from fetch_gigs.py) -> board-data.json for the gig board page."""
import json, sys, re
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
def clean(s): return re.sub(r"\\([|&\[\]_*#()<>-])", r"\1", s or "").strip()
rows = []
for r in d["all"]:
    if r["status"] != "Accepting clips": continue
    left = r["left"]
    if left is not None and left < 25: continue
    name = clean(r["name"]); cats = clean(r["categories"])
    kind = "Per post" if r["model"] == "Pay per post" else "Pool" if r["model"] == "Pool" else ("UGC" if re.search(r"\bUGC\b", name + " " + cats, re.I) else "Clipping")
    rows.append({
        "n": name, "b": clean(r["brand"]),
        "r": r["rate_max"], "rl": r["rate_min"], "t": kind,
        "p": [x.strip() for x in clean(r["platforms"]).split(",") if x.strip()],
        "c": cats, "l": left, "bu": r["budget"], "mx": r["max_payout"],
        "la": r["launched"], "u": r["url"].rsplit("/", 1)[-1],
    })
json.dump({"fetched": d["fetched"], "rows": rows}, open(out, "w"), separators=(",", ":"))
print(len(rows), "rows ->", out)
