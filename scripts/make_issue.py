#!/usr/bin/env python3
"""gigs.json -> issue.json {subject, preview, html} with today's top 10 gigs.
Email-safe HTML: tables + inline styles."""
import json, sys, re, html, datetime
from zoneinfo import ZoneInfo

src, out = sys.argv[1], sys.argv[2]
BOARD = sys.argv[3] if len(sys.argv) > 3 else ""
d = json.load(open(src))["all"]
def clean(s): return re.sub(r"\\([|&\[\]_*#()<>-])", r"\1", s or "").strip()
def e(s): return html.escape(clean(s))

live = [r for r in d if r["status"] == "Accepting clips" and r["model"] == "Pay per 1,000 views"
        and r["rate_max"] and r["left"] and r["budget"] and r["left"] >= 150]
# rank: pay first, prefer gigs with real budget left
live.sort(key=lambda r: (-r["rate_max"], -r["left"]))
top, seen = [], set()
for r in live:
    k = clean(r["brand"]).lower()
    if k in seen: continue          # one gig per brand keeps the list varied
    seen.add(k); top.append(r)
    if len(top) == 10: break

rates = sorted(r["rate_max"] for r in d if r.get("rate_max"))
median = rates[len(rates)//2] if rates else 0
n_live = len([r for r in d if r["status"] == "Accepting clips"])
n2 = len([x for x in rates if x >= 2])
today = datetime.datetime.now(ZoneInfo("America/New_York"))
dstr = today.strftime("%A, %B %-d")

def rate_txt(r):
    up = "Up to " if r["rate_min"] and r["rate_min"] < r["rate_max"] else ""
    return f"{up}${r['rate_max']:.2f}"

rows = []
for i, r in enumerate(top, 1):
    pct = max(0, min(100, round(r["left"] / r["budget"] * 100)))
    cat = clean(r["categories"]).split(",")[0] if r["categories"] else "Clipping"
    extra = f" · up to ${r['max_payout']:,.0f} per clip" if r.get("max_payout") else ""
    rows.append(f"""
<tr><td style="padding:14px 0;border-top:1px solid #eeeeee;vertical-align:top;width:40px">
<div style="width:30px;height:30px;line-height:30px;border-radius:15px;background:#ffe14d;text-align:center;font-weight:bold;font-size:14px;color:#111">{i}</div></td>
<td style="padding:14px 10px;border-top:1px solid #eeeeee;vertical-align:top">
<div style="font-size:17px;font-weight:bold;color:#111;line-height:1.3">{e(r['name'])}</div>
<div style="font-size:14px;color:#666;margin:2px 0 6px">{e(cat)} · {e(r['platforms'])}{extra}</div>
<div style="font-size:14px;color:#444">${r['left']:,.0f} of ${r['budget']:,.0f} budget left ({pct}%)</div>
<a href="{html.escape(r['url'])}" style="color:#ff3d7f;font-weight:bold;font-size:15px">See the campaign &rarr;</a></td>
<td style="padding:14px 0;border-top:1px solid #eeeeee;vertical-align:top;text-align:right;white-space:nowrap">
<div style="font-size:20px;font-weight:bold;color:#111">{rate_txt(r)}</div><div style="font-size:13px;color:#777">per 1K views</div></td></tr>""")

# Optional: Vues brands (env VUES_JSON); exact rates live in Vues' app, so a short box, not ranked rows
import os
vues_box, n_vues = "", 0
vp = os.environ.get("VUES_JSON", "")
if vp and os.path.exists(vp):
    vb = json.load(open(vp)).get("brands", [])
    n_vues = sum(v["live"] for v in vb)
    ok = sorted([v for v in vb if not v.get("gambling")], key=lambda v: -v["live"])[:5]
    n_bet = len([v for v in vb if v.get("gambling")])
    ref = os.environ.get("VUES_REF", "").strip()
    if ok or n_bet:
        items = "".join(f'<li style="margin:4px 0"><a href="{html.escape(ref or v["url"])}" style="color:#111;font-weight:bold">{html.escape(v["brand"])}</a>'
                        f' · {v["live"]} live{(" · " + html.escape(v["category"])) if v.get("category") else ""}</li>' for v in ok)
        more = f'<p style="margin:6px 0 0;font-size:14px;color:#555">Plus {n_bet} betting and casino brands on the board (18+, check your local rules).</p>' if n_bet else ""
        vues_box = f"""<div style="border:2px solid #111;border-radius:10px;padding:14px 16px;margin-top:22px">
<b>Also hiring on Vues ({n_vues} live campaigns)</b>
<p style="margin:4px 0 6px;font-size:14px;color:#555">Vues shows exact rates after you join free.</p>
<ul style="margin:0;padding-left:18px;font-size:15px">{items}</ul>{more}</div>"""

best = top[0] if top else None
subject = f"Top gig today: {rate_txt(best)} per 1K views" if best else "Today's clipping gigs"
preview = f"{n_live + n_vues} live gigs today, {n2} pay $2+. Here are the 10 best."
board_link = f'<p style="margin:18px 0 0"><a href="{html.escape(BOARD)}" style="color:#ff3d7f;font-weight:bold">See all {n_live + n_vues} live gigs on the board &rarr;</a></p>' if BOARD else ""

body = f"""<div style="font-family:Arial,Helvetica,sans-serif;color:#111;font-size:16px;line-height:1.55;max-width:600px">
<p style="font-size:14px;color:#666;margin:0 0 6px">Clip Sheet · {dstr}</p>
<h1 style="font-size:26px;line-height:1.2;margin:0 0 10px">{n_live} gigs are open today. These 10 pay best.</h1>
<p style="margin:0 0 14px">Morning! The typical gig pays about ${median:.2f} per 1,000 views today. Every gig below pays more, and each one still has budget left.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{''.join(rows)}</table>
{vues_box}
{board_link}
<div style="background:#fff3c2;border-radius:10px;padding:14px 16px;margin-top:22px;font-size:15px">
<b>Quick question:</b> would you pay $7 a month for one place that tracks every clipping payout and tells you how much to set aside for taxes? Hit reply with yes, maybe or no.</div>
<p style="margin:18px 0 0;font-size:15px"><b>Know someone who clips?</b> Forward them this email, or send them <a href="https://clip-sheet.netlify.app" style="color:#ff3d7f;font-weight:bold">clip-sheet.netlify.app</a> to get it free every morning.</p>
<p style="font-size:13px;color:#888;margin-top:22px">Rates are advertised pay per 1,000 views before platform fees. Budget left is the platform's own estimate and changes fast. Some links may be referral links, which can earn Clip Sheet a small fee at no cost to you. Clip Sheet is independent and not affiliated with any platform.</p>
</div>"""
json.dump({"subject": subject, "preview": preview, "html": body, "count": len(top)}, open(out, "w"))
print(subject, "|", len(top), "gigs")
