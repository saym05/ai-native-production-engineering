# Submission checklist

Deadline: **17 December, 23:59**. Commits after it do not count.

## Only the team can do these

Ordered by what blocks submission first.

| # | Action | How |
|---|---|---|
| 1 | Add the team | The course needs up to four people and forbids solo projects (three needs the instructor's approval). Every member needs their own commits through labelled Issues. Add them: GitHub, Settings, Collaborators. Fill the blank name and role fields in `presentation/team-speaking-plan.md`. |
| 2 | Decide on publication, then make the repository public | Old commits contain local Windows paths with the account name (pull request #44, commit d5e9ab8). No passwords or keys were found. If that is acceptable: GitHub, Settings, General, Danger Zone, Change visibility. Do not rewrite history. |
| 3 | Submit on Moodle | Upload `github-link.txt` as a file. Do not paste the link into the comments. Open the link in a private browser window first: it must load without signing in. |
| 4 | Rehearse the 7 minutes | `presentation/demo-script.md`, `team-speaking-plan.md`, then each person reads their block of `professor-questions.md`. |
| 5 | Interview 15 real renters and listers | `docs/product/USER-VALIDATION-START-HERE.md`. Have a native speaker check the Russian and Kazakh texts first. |
| 6 | Run 2 more demand tests (one written argument exists) | Kits in `docs/product/validation/`: fake door, concierge pilot, letters of intent. |
| 7 | Get 20 real users and ship 3 fixes from their feedback within 24 hours each | Needs a public address (rows 10 and 11). Record in `CHANGELOG.md`. |
| 8 | Log in to Claude for the orchestrator | In a terminal: `claude auth login`. Then decide a spending limit and say so before any paid run. The run for Issue #35 is in `docs/agents/ORCHESTRATOR.md`. |
| 9 | Create the Telegram bot | Telegram, @BotFather, `/newbot`. Follow `docs/agents/PHONE.md`, "Setup (owner)". Keep the token out of files and chats. Screenshot the conversation for `presentation/dev-info.md`. |
| 10 | Register a `.kz` domain | A registrar such as PS.kz or Hoster.kz. Costs money. |
| 11 | Rent public hosting | A managed Kubernetes or an equivalent listed in section 3.4 of the requirements. Costs money; set a budget alert. Terraform for AWS is in `infra/terraform/` and has never been applied. |

## Before the deadline

- [ ] Repository opens without signing in.
- [ ] `github-link.txt` uploaded to Moodle.
- [ ] CI is green on `main`.
- [ ] Every new change went through a labelled Issue and pull request.
- [ ] Deck rehearsed within 7 minutes.

## Not built, and said so in the presentation

`.kz` domain and public TLS, cloud cluster, managed database, secrets manager, deploy pipeline with automatic rollback, a phone run, real users and interviews, a cost-per-feature figure.
