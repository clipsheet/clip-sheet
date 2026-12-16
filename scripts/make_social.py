#!/usr/bin/env python3
"""gigs.json -> site/social/<date>.png (1080x1350 Top 5 post), site/social/today.png,
site/social/today.json {caption, image, date}. Same ranking as the email."""
import json, sys, re, os, datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

src, outdir = sys.argv[1], sys.argv[2]
SITE = os.environ.get("SITE_URL", "https://clip-sheet.netlify.app")
here = os.path.dirname(os.path.abspath(__file__))
FB = os.path.join(here, "..", "assets", "fonts", "ArchivoBlack-Regular.ttf")
FR = os.path.join(here, "..", "assets", "fonts", "Archivo.ttf")
def black(sz): return ImageFont.truetype(FB, sz)
def body(sz, w="Bold"):
    f = ImageFont.truetype(FR, sz); f.set_variation_by_name(w); return f
def clean(s): return re.sub(r"\\([|&\[\]_*#()<>-])", r"\1", s or "").strip()

d = json.load(open(src))["all"]
live = [r for r in d if r["status"] == "Accepting clips" and r["model"] == "Pay per 1,000 views"
        and r["rate_max"] and r["left"] and r["budget"] and r["left"] >= 150]
live.sort(key=lambda r: (-r["rate_max"], -r["left"]))
top, seen = [], set()
for r in live:
    k = clean(r["brand"]).lower()
    if k in seen: continue
    seen.add(k); top.append(r)
    if len(top) == 5: break
n_live = len([r for r in d if r["status"] == "Accepting clips"])
rates = sorted(r["rate_max"] for r in d if r.get("rate_max"))
n2 = len([x for x in rates if x >= 2])
now = datetime.datetime.now(ZoneInfo("America/New_York"))

Y, P, K, W = (255, 225, 77), (255, 61, 127), (17, 17, 17), (255, 255, 255)
img = Image.new("RGB", (1080, 1350), Y)
g = ImageDraw.Draw(img)
# dots texture
for yy in range(0, 1350, 30):
    for xx in range(0, 1080, 30):
        g.ellipse((xx, yy, xx + 4, yy + 4), fill=(240, 208, 60))
g.text((70, 70), "CLIP SHEET", font=black(34), fill=K)
g.text((70, 118), now.strftime("%A, %B %-d"), font=body(32, "SemiBold"), fill=(70, 60, 20))
g.text((70, 190), "Top 5 clipping gigs", font=black(76), fill=K)
g.text((70, 278), "paying the most today", font=black(76), fill=K)

def fit(text, font, maxw):
    t = text
    while g.textlength(t, font=font) > maxw and len(t) > 4:
        t = t[:-2].rstrip() + "…" if not t.endswith("…") else t[:-2].rstrip() + "…"
    return t

y = 400
for i, r in enumerate(top, 1):
    box = (60, y, 1020, y + 150)
    g.rounded_rectangle((box[0] + 10, box[1] + 10, box[2] + 10, box[3] + 10), 28, fill=K)
    g.rounded_rectangle(box, 28, fill=W, outline=K, width=5)
    g.ellipse((90, y + 43, 154, y + 107), fill=P if i == 1 else Y, outline=K, width=4)
    nf = black(34); tw = g.textlength(str(i), font=nf)
    g.text((122 - tw / 2, y + 52), str(i), font=nf, fill=W if i == 1 else K)
    name = re.split(r"\s+[|—–]\s+|\s+-\s+", clean(r["name"]))[0]
    name = fit(name, body(38, "ExtraBold"), 560)
    g.text((180, y + 30), name, font=body(38, "ExtraBold"), fill=K)
    cat = clean(r["categories"]).split(",")[0] or "Clipping"
    pct = round(r["left"] / r["budget"] * 100)
    g.text((180, y + 84), fit(f"{cat} · {pct}% budget left", body(30, "Medium"), 560), font=body(30, "Medium"), fill=(90, 90, 90))
    up = "up to " if r["rate_min"] and r["rate_min"] < r["rate_max"] else ""
    pay = f"${r['rate_max']:.0f}" if r["rate_max"] >= 10 or r["rate_max"] == int(r["rate_max"]) else f"${r['rate_max']:.2f}"
    pf = black(58); pw = g.textlength(pay, font=pf)
    g.text((990 - pw, y + 22), pay, font=pf, fill=K)
    lab = ("max per 1K views" if up else "per 1K views"); lf = body(26, "SemiBold"); lw = g.textlength(lab, font=lf)
    g.text((990 - lw, y + 96), lab, font=lf, fill=(90, 90, 90))
    y += 172

g.rounded_rectangle((60, 1258, 1020, 1320), 24, fill=K)
foot = f"{n_live} live gigs today · full list free, link in bio"
ff = body(30, "Bold"); fw = g.textlength(foot, font=ff)
g.text((540 - fw / 2, 1270), foot, font=ff, fill=Y)

os.makedirs(outdir, exist_ok=True)
fn = now.strftime("%Y-%m-%d") + ".png"
img.save(os.path.join(outdir, fn), optimize=True)
img.save(os.path.join(outdir, "today.png"), optimize=True)
best = top[0]
caption = (f"The 5 best-paying clipping gigs today. Top one pays ${best['rate_max']:.2f} per 1,000 views. "
           f"{n_live} gigs are live right now and {n2} pay $2+. Full ranked list is free, link in bio. "
           "Rates are before platform fees and budgets run out fast.\n\n"
           "#clipping #sidehustle #makemoneyonline #contentcreator #tiktokclips #clippingjobs")
json.dump({"date": now.strftime("%Y-%m-%d"), "image": f"{SITE}/social/{fn}", "caption": caption,
           "gigs": [{"name": clean(r["name"]), "rate": r["rate_max"], "url": r["url"]} for r in top]},
          open(os.path.join(outdir, "today.json"), "w"), indent=1)
print("social image", fn)
