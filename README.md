# Clip Sheet

Free daily email of the best-paying clipping gigs.

- `site/` – sign-up page (`index.html`) and the full gig board (`board/`). Hosted by Netlify.
- `scripts/fetch_gigs.py` – pulls every live campaign from Content Rewards' public pages.
- `scripts/build_board.py` – rebuilds the board's data.
- `scripts/make_issue.py` – writes today's top-10 email.
- `scripts/send_kit.py` – schedules the email in Kit.
- `.github/workflows/daily.yml` – runs all of it every morning at 6 AM New York time.

Settings (repo → Settings → Secrets and variables → Actions):
- Secret `KIT_API_KEY` – Kit → Settings → Developer → API Key (V4).
- Variable `BOARD_URL` – public link to the gig board.
- Variable `KIT_TEST_TAG_ID` – a Kit tag with only your own email, for test sends.
