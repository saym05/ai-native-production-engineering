# Agent usage by feature

Rebuild with `python3 scripts/ci/finops.py` from the repository root.
The reviewed extracts in usage.json come from the linked PR descriptions. Local real traces are deduplicated by run ID. Each shipped feature is counted once by Issue. Recorded stage times exclude unreported stages and pauses between invocations.

Shipped features **3**. Average billed USD per feature **n/a**.
Escalated or rejected runs **1/4**. Retries **4**.

| Issue | Source | Driver / model | Input | Cached | Output | Recorded s | Retries | Outcome | Failures | API estimate USD | Billed USD |
|---|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|
| 35 | [PR 150](https://github.com/saym05/ai-native-production-engineering/pull/150) | codex / n/a | 287253 | 168269 | 3801 | 842.547 | 2 | merged | 2 driver errors, 2 QA retries, exhausted then recovered | n/a | n/a |
| 151 | [PR 152](https://github.com/saym05/ai-native-production-engineering/pull/152) | codex / n/a | 143219 | 48640 | 2141 | n/a | 1 | merged | QA retry and PR creation timeout, recovered | n/a | n/a |
| 153 | [PR 154](https://github.com/saym05/ai-native-production-engineering/pull/154) | codex / n/a | 145428 | 48640 | 1791 | 547.143 | 1 | merged | QA retry, deployment timing missing | n/a | n/a |
| 35 | [trace](runs/20261211T160848Z-show-price-history-on-a-listin.json) | real / n/a | 0 | 0 | 0 | 9.781 | 0 | escalated | driver_error | n/a | n/a |

## Shipped totals

- Input tokens 575900 (3/3 records)
- Cached tokens 265549 (3/3 records)
- Output tokens 7733 (3/3 records)

## Attributable billed USD by feature

- Issue #35 — n/a
- Issue #151 — n/a
- Issue #153 — n/a

Cached input is included in Codex input. ChatGPT subscription runs have no attributable dollar cost in these records. Model identifiers were not reported in the historical PRs. Only enter actual_usd from a reconciled per-run charge. An incomplete feature or portfolio has no billed average. API estimates never enter that calculation.
