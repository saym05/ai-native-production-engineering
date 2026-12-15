# Production mode: genuine listings only

Issue #140.

The 70 demonstration listings are invented. Each row carries `is_demo = true` (migration 0009).
Whether they are shown depends on one setting:

| `TURAQ_DEMO_CATALOGUE` | Result |
|---|---|
| unset, `TURAQ_ENV` is `local` or `compose` | shown, with one short notice on the screens that list them |
| unset, any other `TURAQ_ENV` (`dev`, `prod`, ...) | hidden: search, listing pages, price insight and the advisor answer 404 or skip them, and `python -m app.demo_seed` refuses to run |
| `true` | shown, whatever the environment |
| `false` | hidden, whatever the environment |

Prices of demonstration listings are never used as the comparison for a genuine listing's price insight.

## Going live with real listings

1. Set `TURAQ_ENV=prod` (or leave `TURAQ_DEMO_CATALOGUE=false`). The demonstration listings disappear
   from the site at once; nothing is deleted.
2. To remove them from the database as well:
   `docker compose exec api python -m app.demo_seed --purge`
   It deletes the invented listings and their viewing times, and keeps any invented listing that someone
   has booked a viewing of. Genuine listings are never touched.
3. Do not run `infra/kind/seed-demo-data.sh` against a real environment: it creates its listings through
   the public API as ordinary listings, which this flag cannot tell apart.

## Photographs

Interior photographs are stock images under the Unsplash License and are not credited on the page. City
photographs are CC BY or CC BY-SA from Wikimedia Commons; the authors are named on `/credits`, linked from
the footer of every page. The photographs show typical interiors, not a particular flat; a real
listing should carry its owner's own photographs once uploads exist.
