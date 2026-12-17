#!/usr/bin/env python3
"""Add live promote.fun campaigns to gigs.json (same row shape as fetch_gigs.py).
promote.fun renders in the browser, so this uses Playwright (headless Chromium).
Never fails the daily job: on any error it leaves gigs.json as it was."""
import re, json, sys, datetime

BASE = "https://www.promote.fun"
PLAT = {"instagram": "Instagram", "tiktok": "TikTok", "youtube": "YouTube", "x": "X", "twitter": "X", "facebook": "Facebook"}

def money(s):
    return float(s.replace(",", "")) if s else None

def scrape():
    from playwright.sync_api import sync_playwright
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(user_agent="Mozilla/5.0 ClipSheet-gig-digest/0.1")
        pg.goto(BASE + "/campaigns", wait_until="networkidle", timeout=60000)
        pg.wait_for_selector("text=Active", timeout=30000)
        links, seen_pages = [], 0
        while seen_pages < 10:
            seen_pages += 1
            got = pg.evaluate("""() => {
              const h = [...document.querySelectorAll('h2')].find(e => e.textContent.trim() === 'Active');
              if (!h) return [];
              let sec = h.parentElement; while (sec && !sec.querySelector('a[href^="/campaigns/"]')) sec = sec.parentElement;
              return sec ? [...sec.querySelectorAll('a[href^="/campaigns/"]')].map(a => a.getAttribute('href')) : [];
            }""")
            new = [g for g in got if g not in links]
            links += new
            nxt = pg.evaluate("""() => {
              const h = [...document.querySelectorAll('h2')].find(e => e.textContent.trim() === 'Active');
              let sec = h && h.parentElement; while (sec && !sec.querySelector('button[aria-label="Go to next page"], button')) sec = sec.parentElement;
              const btn = sec && [...sec.parentElement.querySelectorAll('button')].find(x => /next page/i.test(x.textContent + (x.getAttribute('aria-label')||'') + (x.querySelector('.sr-only')?.textContent||'')));
              if (btn && !btn.disabled) { btn.click(); return true } return false;
            }""")
            if not nxt or not new: break
            pg.wait_for_timeout(1500)
        print(len(links), "active promote.fun campaigns", file=sys.stderr)
        for href in links:
            try:
                pg.goto(BASE + href, wait_until="networkidle", timeout=45000)
                pg.wait_for_selector("text=Rate per 1k views", timeout=20000)
                info = pg.evaluate("""() => {
                  const t = document.querySelector('main').innerText;
                  const bc = document.querySelectorAll('nav[aria-label="breadcrumb"] li');
                  const name = bc.length ? bc[bc.length-1].innerText.trim() : document.title;
                  const ap = [...document.querySelectorAll('p')].find(e => e.textContent.trim() === 'Accepted Platforms');
                  const plats = ap ? [...ap.parentElement.querySelectorAll('button')].map(x => (x.getAttribute('aria-label') || x.textContent || '').trim()) : [];
                  return {t, name, plats};
                }""")
                t = info["t"]
                rate = re.search(r"Rate per 1k views\s*\$([\d.,]+)", t)
                bud = re.search(r"Budget\s*\$([\d,]+(?:\.\d+)?)", t)
                left = re.search(r"\$([\d,]+(?:\.\d+)?)\s*(?:left|Remaining)", t)
                launch = re.search(r"Launch Date:\s*([A-Z][a-z]{2} \d{1,2}, \d{4})", t)
                creator = re.search(r"Created by:\s*\n?\s*([^\n]+)", t)
                r = money(rate.group(1)) if rate else None
                plats = sorted({PLAT[x.lower()] for x in info["plats"] if x.lower() in PLAT})
                rows.append({
                    "url": BASE + href, "name": info["name"], "brand": (creator.group(1).strip() if creator else "promote.fun"),
                    "status": "Accepting clips", "model": "Pay per 1,000 views",
                    "rate_text": f"${r:.2f} per 1,000 views" if r else "", "rate_max": r, "rate_min": r,
                    "platforms": ", ".join(plats), "budget": money(bud.group(1)) if bud else None,
                    "left": money(left.group(1)) if left else None,
                    "launched": launch.group(1) if launch else "", "categories": "",
                    "max_payout": None, "min_payout": None, "updated": "", "source": "promote",
                })
            except Exception as ex:
                print("skip", href, ex, file=sys.stderr)
        b.close()
    return rows

def main(path):
    d = json.load(open(path))
    try:
        rows = scrape()
    except Exception as ex:
        print("promote.fun fetch failed:", ex, file=sys.stderr); return
    d["all"] = [x for x in d["all"] if x.get("source") != "promote"] + rows
    json.dump(d, open(path, "w"), indent=1)
    print(len(rows), "promote.fun gigs added", file=sys.stderr)
    for r in rows: print(" ", r["name"], r["rate_max"], r["budget"], r["left"], r["platforms"], file=sys.stderr)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "gigs.json")
