# Product Artifacts

Status as of 2026-12-11 (competitor and pain-mining rows updated 2026-12-12). Product: Turaq (working name), long-term rentals for students and newcomers in Almaty and Astana (Track B, row 12). Direction comes from `docs/adr/0001-rentscout-reuse.md`.

Status values:

- **Done**: the document is complete for its purpose. A review or plan can be Done while its market claims are still hypotheses.
- **Template**: structure only, waiting for real data.
- **Missing evidence**: the file exists but the evidence it must hold has not been collected.
- **Missing**: the file does not exist on this branch yet.

| Artifact | Requirement | Status | Notes |
|---|---|---|---|
| [office-hours.md](office-hours.md) | 1.2 | Done | gstack office-hours applied by agent; demand evidence: none yet |
| [ceo-review.md](ceo-review.md) | 1.2 | Done | Scope reduction; headline moved from alerts to total monthly cost |
| [design-review.md](design-review.md) | 1.2 | Done | Text review only, no mockups |
| [eng-review.md](eng-review.md) | 1.2 | Done | Architecture input for specs (#11) |
| [kill-criteria.md](kill-criteria.md) | 1.5 | Done | Set before any interview |
| [competitors.md](competitors.md) | 1.5 | Missing evidence | Public facts with sources, including company-level unit economics; several fields still Unknown (onboarding steps, OLX fees, krisha.kz listing pages) |
| [anti-wrapper.md](anti-wrapper.md) | 1.4 method 1 | Done | Argument only; does not prove demand |
| [cusdev-script.md](cusdev-script.md) | 1.3 | Done | English and Russian, two personas, screener |
| [cusdev-log.md](cusdev-log.md) | 1.3 | Template | 0 of 15 interviews recorded |
| [cusdev-synthesis.md](cusdev-synthesis.md) | 1.3 | Template | Filled after interviews |
| [validation/fake-door.md](validation/fake-door.md) | 1.4 method 2 | Template | Page not launched |
| [validation/concierge-pilot.md](validation/concierge-pilot.md) | 1.4 method 3 | Template | 0 of 5 pilot users |
| [validation/pain-mining.md](validation/pain-mining.md) | 1.4 method 4 | Missing evidence | 0 of 100 complaints coded; automated collection from the App Store feeds was stopped (robots.txt, agent permission refusal). Offline coding script: `scripts/pain_mining/` |
| [validation/loi-template.md](validation/loi-template.md) | 1.4 method 6 | Template | 0 of 3 LOIs signed |
| [Weekly design partners](validation/design-partners.md) | 1.4 method 6 | Follow-up pending | Three initial reviews and three weekly commitments |
| [unit-economics.md](unit-economics.md) | 1.5 | Done (model) | Cost at 1K, 10K, 100K with sensitivity; price, conversion and CAC are assumptions |
| [product-testing.md](product-testing.md) | 1.5 | Template | 0 of 20 testers, 0 of 3 iteration cycles |
| [validation/feedback-form.gs](validation/feedback-form.gs) | 1.3, 1.5 | Template | Script that creates the feedback form; not run |
| [GROWTH.md](GROWTH.md) | 1.5 | Done | Share loop and first-party funnel built; no real traffic yet, so no funnel figure |
| [localisation.md](localisation.md) | n/a | Missing evidence | RU and KK strings need native-speaker review |
| [ui-skills-used.md](ui-skills-used.md) | 2.2 | Done | Design, accessibility and UX writing skills used for the UI (#47) |
| [CHANGELOG.md](../../CHANGELOG.md) (repo root, public) | 1.5 | Template | 0 of 3 feedback-to-ship cycles |

Rule for every file here: no invented interviews, quotes, users or metrics. Market claims carry a source URL and access date, or the label "Hypothesis, not validated".
