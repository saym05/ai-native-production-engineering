# Localisation: RU, KK, EN

## Status of the translations

| Language | Status |
|---|---|
| English | source text |
| Russian (ru) | machine-drafted, **needs native-speaker review** |
| Kazakh (kk) | machine-drafted, **needs native-speaker review** |

No native speaker has checked the Russian or Kazakh strings. Do not present them as verified.

This changes a cut in `design-review.md` (Kazakh was deferred for V1): issue #47 asks for it, so it
is in, with the review still owed.

## How it works

- All UI text is in `frontend/src/i18n/messages.ts`. TypeScript requires every key in every
  language; a unit test checks that placeholders match.
- Language order: the visitor's saved choice, then the browser language, then Russian.
- The switcher in the header saves the choice in `localStorage` (`turaq.lang`) and sets
  `<html lang>`.
- Counts use `Intl.PluralRules`; dates use `Intl` with `ru-RU`, `kk-KZ` or `en-GB`. Money is always
  written `250 000 KZT`.
- Text written by listers (titles, descriptions, districts) is shown as written, not translated.
- The API answers in English. The UI maps the answers it knows to translated messages
  (`frontend/src/i18n/errors.ts`) and shows a general message otherwise.
- Telegram price-drop messages are sent by the backend and are still English only.

## For the reviewer

Please check terms in particular: "monthly total", "move-in cost", "deposit" (`кепілақы`),
"listing" (`хабарландыру`), "slot", and the Kazakh word order in `search.page`, `slots.range` and
the sentences split around links (`detail.loginToBook`, `bookings.empty.link`).
