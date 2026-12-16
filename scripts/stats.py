"""Print subscriber stats from Kit: totals, sign-ups by day, $7 answers."""
import json, os, urllib.request, collections

KEY = os.environ["KIT_API_KEY"]
H = {"X-Kit-Api-Key": KEY, "Accept": "application/json"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H)) as r:
        return json.load(r)

def all_pages(url, key):
    out, after = [], None
    while True:
        u = url + ("&" if "?" in url else "?") + "per_page=1000" + (f"&after={after}" if after else "")
        d = get(u)
        out += d.get(key, [])
        p = d.get("pagination", {})
        if not p.get("has_next_page"):
            return out
        after = p.get("end_cursor")

def mask(e):
    u, _, d = e.partition("@")
    return (u[:2] + "***@" + d) if d else "***"

subs = all_pages("https://api.kit.com/v4/subscribers?status=active", "subscribers")
lines = [f"Active subscribers: {len(subs)}"]
by_day = collections.Counter(s.get("created_at", "")[:10] for s in subs)
for day in sorted(by_day):
    lines.append(f"  {day}: {by_day[day]}")
lines.append("Newest 15 (masked):")
for s in sorted(subs, key=lambda s: s.get("created_at", ""), reverse=True)[:15]:
    lines.append(f"  {s.get('created_at','')[:16]}  {mask(s.get('email_address',''))}")

tags = all_pages("https://api.kit.com/v4/tags", "tags")
for t in tags:
    if t["name"].startswith(("clip-sheet", "would-pay")):
        n = len(all_pages(f"https://api.kit.com/v4/tags/{t['id']}/subscribers", "subscribers"))
        lines.append(f"Tag {t['name']}: {n}")

text = "\n".join(lines)
print(text)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        f.write("```\n" + text + "\n```\n")
