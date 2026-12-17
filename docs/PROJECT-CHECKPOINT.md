# Turaq on 17 December 2026

[Public site](https://turaq.com.kz/) · [Course brief](../presentation/source/final-project-requirements.md) · [Submission checklist](submission/CHECKLIST.md)

The review used [main at 2f9010c](https://github.com/saym05/ai-native-production-engineering/commit/2f9010c37197687a782ba2a34c4f0d58779507ee). The public VPS runs a separately assembled release. The links below preserve the evidence available during review even if a pull request changes later.

## What the launch showed

| Question | Finding | Source |
|---|---|---|
| Who did we interview? | 10 renters and 5 listers. All renters and one lister matched the original two-city criteria. The expanded seven-city review counts 15. Six renters reported late costs. | [Interview log](product/cusdev-log.md), [synthesis](product/cusdev-synthesis.md), [screening review, #176](https://github.com/saym05/ai-native-production-engineering/blob/38cb184eb090785e88667f4fe2cefdbdf3c0e378/docs/product/cusdev-log.md) |
| What did other users complain about? | Of 158 archived Krisha.kz complaints, 3 fall in the team's two-year window. The course asks for volume. The additional recency rule came from the team. | [Archive, #159](https://github.com/saym05/ai-native-production-engineering/blob/18a25636db6865c42926334e5e31242fe6ce1336/docs/product/validation/krisha-findings.md) |
| Will people keep testing? | Three reviewers agreed in writing to weekly feedback. Two requested maps. A second round and willingness to pay remain unverified. | [Commitments](product/validation/design-partners.md), [#195](https://github.com/saym05/ai-native-production-engineering/blob/ad598f2ec43180e5b34bfbd1a3ecc89e3a4d0f13/docs/product/validation/design-partners.md), [pricing assumptions](product/unit-economics.md) |
| Who used the product? | At 18:43 Almaty time, 19 of 20 external participants were confirmed. Three had a booking or an active alert. Nobody had completed the D7 window. | [Production measurement and definitions](product/pilot-2026-12-17.md) |
| Did feedback change the product? | The public map lets renters pick a point and a radius from 0.5 to 10 km. The records do not establish three complete feedback cycles within 24 hours each. | [Changelog](../CHANGELOG.md), [map PR](https://github.com/saym05/ai-native-production-engineering/pull/189) |

The [product argument](product/anti-wrapper.md), complaint archive and weekly commitments address different tests of demand. None measures paid conversion.

## What ran where

- **Public VPS.** Docker Compose runs the web app, API, worker and PostgreSQL. Caddy redirects HTTP to HTTPS. The [public checks](infra/evidence/public-site-2026-12-17.txt) cover both the web app and a listing API response. The public `/readyz` serves HTML. [SSL Labs awarded A](infra/tls.md). A pre-migration backup was restored to an isolated PostgreSQL instance and a copy verified off-host by the operator. Scheduled off-host production recovery remains unverified.
- **Product Telegram bot.** Account linking returned a confirmation in Telegram. The read-only check at 18:43 found zero sent price-drop notifications. A real price reduction and delivery remain to be demonstrated.
- **Phone workflow.** [#152](https://github.com/saym05/ai-native-production-engineering/pull/152) reached QA and push via Telegram and Codex. An operator opened the PR after a CLI timeout. [#154](https://github.com/saym05/ai-native-production-engineering/pull/154) records a QA retry and a successful DEV smoke check. Voice input and automatic VPS promotion remain unverified.
- **Local kind cluster.** [Infrastructure drills](infra/README.md) cover ingress, scaling, backup, failure recovery and telemetry. [Terraform](infra/iac.md) was validated. There is no evidence here of an applied plan or a managed Kubernetes cluster.
- **Local load test.** On 17 December the protocol run met both course limits through 10K, then missed the 2 s p95 limit from 25K. Mixed browser runs met the course limits at 1K and 5K. These tiers model traffic on a laptop. [Results, test setup and limitations](load-testing/REPORT.md).

## Pull requests at review time

Twelve PRs were open before this documentation update. Check [live PR status](https://github.com/saym05/ai-native-production-engineering/pulls) before grading.

| Area | PRs and scope |
|---|---|
| Product research | [#159](https://github.com/saym05/ai-native-production-engineering/pull/159) archive, [#176](https://github.com/saym05/ai-native-production-engineering/pull/176) screening, [#195](https://github.com/saym05/ai-native-production-engineering/pull/195) weekly commitments |
| Public features | [#174](https://github.com/saym05/ai-native-production-engineering/pull/174) analytics, [#175](https://github.com/saym05/ai-native-production-engineering/pull/175) Telegram connection UI, [#189](https://github.com/saym05/ai-native-production-engineering/pull/189) map. The VPS includes analytics and map search. Linking the bot is separate from the proposed UI. |
| Operations and automation | [#155](https://github.com/saym05/ai-native-production-engineering/pull/155) recovery, [#169](https://github.com/saym05/ai-native-production-engineering/pull/169) Compose, [#170](https://github.com/saym05/ai-native-production-engineering/pull/170) costs, [#171](https://github.com/saym05/ai-native-production-engineering/pull/171) on-call, [#172](https://github.com/saym05/ai-native-production-engineering/pull/172) telemetry, [#173](https://github.com/saym05/ai-native-production-engineering/pull/173) DEV gates |

At review, #176 had a merge conflict and #195 failed the issue-reference check. Resolve conflicts while preserving the dated pilot count and both interview criteria. Put `Closes #148` on its own line in the PR description. Recheck CI after any update.
