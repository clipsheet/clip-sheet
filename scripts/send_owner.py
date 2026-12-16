#!/usr/bin/env python3
"""Email the owner today's social post kit (image + caption) through Kit,
to subscribers tagged clip-sheet-owner only. Env: KIT_API_KEY, OWNER_EMAIL."""
import json, os, sys, html, datetime, urllib.request
KEY = os.environ.get("KIT_API_KEY"); OWNER = os.environ.get("OWNER_EMAIL") or "clipsheet.daily@gmail.com"
if not KEY: print("No KIT_API_KEY; skipping owner email."); sys.exit(0)
def kit(path, body=None, method="GET"):
    req = urllib.request.Request("https://api.kit.com/v4" + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"X-Kit-Api-Key": KEY, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"Kit API error {e.code} on {path}: {e.read().decode()[:300]}")
tags = kit("/tags?per_page=1000").get("tags", [])
tag = next((t for t in tags if t["name"] == "clip-sheet-owner"), None) or kit("/tags", {"name": "clip-sheet-owner"}, "POST")["tag"]
kit("/subscribers", {"email_address": OWNER}, "POST")
kit(f"/tags/{tag['id']}/subscribers", {"email_address": OWNER}, "POST")
s = json.load(open(sys.argv[1]))
cap = html.escape(s["caption"]).replace("\n", "<br>")
gigs = "".join(f'<li><a href="{html.escape(g["url"])}">{html.escape(g["name"])}</a>: ${g["rate"]:.2f} per 1K</li>' for g in s["gigs"])
content = f"""<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#111">
<p><b>Today's post is ready.</b> Save the image, post it on TikTok/Instagram (photo post) and X, and paste the caption.</p>
<p><a href="{html.escape(s['image'])}"><img src="{html.escape(s['image'])}" alt="Top 5 clipping gigs today" width="420" style="max-width:100%;border-radius:12px;border:2px solid #111"></a></p>
<p><a href="{html.escape(s['image'])}" style="color:#ff3d7f;font-weight:bold">Open the full-size image</a></p>
<p style="background:#fff3c2;padding:12px 14px;border-radius:10px">{cap}</p>
<p>The gigs in it:</p><ul>{gigs}</ul>
<p style="color:#888;font-size:13px">Only you get this email (tag: clip-sheet-owner).</p></div>"""
send_at = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=int(os.environ.get("OWNER_DELAY_MIN", "10")))).replace(microsecond=0).isoformat()
res = kit("/broadcasts", {"subject": f"Post kit for {s['date']}: today's top 5 gigs", "preview_text": "Image + caption, ready to post",
    "content": content, "description": "Owner post kit " + s["date"], "public": False, "send_at": send_at,
    "subscriber_filter": [{"all": [{"type": "tag", "ids": [tag["id"]]}], "any": None, "none": None}]}, "POST")
print("Owner post kit scheduled", res.get("broadcast", {}).get("id"), send_at)
