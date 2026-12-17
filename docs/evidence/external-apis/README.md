# External API evidence

| Provider | Used for | Live run | Deterministic tests |
|---|---|---|---|
| OpenStreetMap Nominatim | geocoding a listing address | succeeded 2026-12-13, see `osm-live.txt` | `backend/tests/test_geo.py`, `test_resilience.py` |
| OpenStreetMap Overpass | places near a listing | failed 2026-12-13: the public server answered 502 and the app degraded to "unavailable" | same |
| Telegram Bot API | price alerts, webhook, phone requests | [Account linking confirmed](../../PROJECT-CHECKPOINT.md), price-drop delivery pending. [Phone run](../../agents/ORCHESTRATOR.md#real-runs) recorded separately | `test_api.py`, `test_worker.py`, `orchestrator/tests/test_telegram_bot.py` |
| Google OAuth 2.0 | sign-in | not run: no client id and secret | `backend/tests/test_google_oauth.py` |

Nominatim and Overpass share one data ecosystem and are counted here as one provider, which
gives three: OpenStreetMap, Telegram and Google. OpenStreetMap and Telegram have live evidence.
