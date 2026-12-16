#!/usr/bin/env python3
"""issue.json -> Kit broadcast scheduled a few minutes from now.
Env: KIT_API_KEY (required). KIT_TEST_TAG_ID: send only to that tag (testing).
DRY_RUN=1: print, don't send."""
import json, os, sys, datetime, urllib.request
iss = json.load(open(sys.argv[1]))
if iss.get("count", 0) < 3:
    sys.exit("Fewer than 3 gigs found; not sending today.")
send_at = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=int(os.environ.get("SEND_DELAY_MIN", "5")))).replace(microsecond=0).isoformat()
body = {
    "subject": iss["subject"], "preview_text": iss["preview"], "content": iss["html"],
    "description": "Clip Sheet daily " + send_at[:10], "public": False, "send_at": send_at,
}
tag = os.environ.get("KIT_TEST_TAG_ID")
if tag:
    body["subscriber_filter"] = [{"all": [{"type": "tag", "ids": [int(tag)]}], "any": None, "none": None}]
if not os.environ.get("KIT_API_KEY") and os.environ.get("DRY_RUN") != "1":
    print("No KIT_API_KEY set yet; skipping send."); sys.exit(0)
if os.environ.get("DRY_RUN") == "1":
    print(json.dumps({k: v for k, v in body.items() if k != "content"}, indent=1)); sys.exit(0)
req = urllib.request.Request("https://api.kit.com/v4/broadcasts", data=json.dumps(body).encode(), method="POST",
    headers={"X-Kit-Api-Key": os.environ["KIT_API_KEY"], "Content-Type": "application/json", "Accept": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r); print("Scheduled broadcast", res.get("broadcast", {}).get("id"), "for", send_at)
except urllib.error.HTTPError as err:
    sys.exit(f"Kit API error {err.code}: {err.read().decode()[:500]}")
