# Cosmolytics: spec

A public catalog of cosmos holo Pokémon cards with PSA population data. Each user can also note how many raw copies, PSA 9s and PSA 10s they own of each card. Static site on GitHub Pages, phone-first, offline after the first visit.

Show a short plan and wait for the owner's OK before building. Make small changes, and test before each push.

## Status (2026-12-31)

- v1.1 is in this folder: catalog, Raw and PSA 10 counters, offline, backup. `tests/test_app.py` passes.
- Next is v1.2: PSA 9 counter, `extra.csv`, `links.csv`, catalog credit. Everything below describes v1.2.
- The catalog's maintainer agreed to its use on 2026-12-23. Exact credit wording still to be confirmed by the owner.

## Files

- `index.html`: the whole app (HTML, CSS, JavaScript). No framework, no build step, no external library or font.
- `sw.js`: offline copy.
- `catalog.csv`: the catalog. the maintainer's sheet exported as is. Replace the whole file to update it, never edit it. Use made-up cards for tests, never in the app.
- `extra.csv` (optional): our own dated pop checks. `Set, Number, Variant, Date, PSA 9, PSA 10, Total PSA`. One row per card per check; old rows stay, so it is the pop history. Dates are YYYY-MM-DD.
- `links.csv` (optional): `Set, Number, Variant, Spec ID, PSA link`, one row per card.
- `images.csv` (optional): `Set, Number, Variant, Image URL`, one row per card. `https://assets.tcgdex.net/` addresses only.
- `.gitignore`: allowlist. Ignore everything except the app files, tests and this spec. Always ignore `*.json`.

## Catalog

Read-only, the same for every user. CSV headers, matched by name:
`Card, Set, Number, Category, Variant, PSA 10, Total PSA, Gem rate, Snapshot date`

- Categories: Cosmos, Promos, Stamped. Show all three, with a filter.
- Card key: `set|number|variant`, lowercase. Skip duplicate keys and say how many were skipped.
- Compute gem rate as PSA 10 ÷ Total PSA. Total of 0 shows "–". Always show the total beside it.
- Snapshot dates are mixed (ISO, ranges, month only, "Unknown", with notes). Show them as written.
- Handle quoted fields, commas inside numbers, CRLF and a BOM.
- Search: card, set, number, variant.
- Sort: lowest gem rate, highest gem rate, rarest PSA 10 (lowest pop), fewest graded, name, set, binder order (SVP, then prize cards, then the other sets by release date, each by number).
- New sets must be added to the release-order list `REL` in `index.html`; unknown sets sort last.
- PSA 9 pop comes only from `extra.csv`; a missing value shows "–". Always show each pop with the date it was checked, and never mix numbers from two dates in one rate.
- If a card has two or more checks, show the change since the previous one.
- "See on PSA" button when a link exists: `https://www.psacard.com/` addresses only, new tab, `rel="noopener noreferrer"`.
- A missing or broken optional file never blocks the app.
- Show the credit to the maintainer, with a link to the sheet.
- State that rarity is based on graded cards, not print run.

## User counts

- Three counters per card: **My raw**, **My PSA 9** and **My PSA 10** (0 to 9999, + and − buttons).
- No condition field. Say once that raw cards are assumed NM.
- Filters: have it, have raw, have PSA 9, have PSA 10, no PSA 9 or 10, missing.
- Summary: cards owned out of total, raw copies, PSA 9s, PSA 10s.
- Counts and backups made with v1.1 (no PSA 9) must still load.
- If a counted card is no longer in the catalog, warn the user and keep its count in the backup.
- Backup: save to and restore from one JSON file. Restore replaces everything, so ask first and suggest saving a backup. Reject files that are not Cosmolytics backups.

## Privacy rules (never break)

- Counts never leave the device. No account, server, analytics, cookie or third-party request, except the optional card images below.
- The only other site allowed is `assets.tcgdex.net`, for card images, and only after the user turns images on (off by default). Always download the whole image list, never based on counts, search or filters, so it cannot reveal what someone owns. Turning images off deletes them.
- All other network requests are for this site's own files. Fetch the catalog whole, never per card.
- Add a Content-Security-Policy that blocks requests to any other site.
- No prices anywhere.
- Never commit user data, backups, personal names or emails.
- "Where is my data?" page: what is stored, where, what goes online, and that clearing site data erases the counts.

## Offline rules

- After one online visit, everything works in airplane mode.
- Open the saved copy at once, then update in the background when online.
- If the catalog has never been downloaded, show a clear error with a Retry button. Never show sample cards.
- The service worker may only delete caches whose name starts with `cosmolytics-`.

## Screen

Phone width first (390 px, one column), then a grid: 3 columns on tablets, 4 to 5 on computers. "Hide data" (only when images are on) leaves the image, name, set, number and variant. No sideways scrolling, buttons at least 44 px, dark theme, visible keyboard focus, labels on every control.

## Tests before each push

1. Counts survive a reload, and a backup restores them exactly.
2. Airplane mode: reload, search, sort, count and save a backup.
3. The network log shows only this site's own files (plus the image host when images are on), and no request contains a count.
4. A missing or broken `catalog.csv` shows the error, not an empty list.
5. No sideways scrolling at 390 px.

## Not now

Automatic pop updates (they need approved access to PSA's API; do not scrape PSA's pages), hosting copies of card images (rights unresolved; the owner may add own photos later), Mega and prize cards, prices, accounts, sync, photos, slab certs, condition grading.
