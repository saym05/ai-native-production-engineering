# Codex testing log · 15 December 2026

[Issue #144](https://github.com/saym05/ai-native-production-engineering/issues/144) · [PR #145](https://github.com/saym05/ai-native-production-engineering/pull/145) · `docs/144-e2e-report`

Codex ran the repository's Windows test script, checked the browser dependencies and recorded the results. This log summarizes actions from the terminal session. The [test report](../testing/TEST-REPORT.md) contains the commands and the [terminal evidence](../testing/test-output.txt) preserves the output.

## Execution and decisions

1. **Baseline at 1636eca.** Ran `.\run-tests.ps1` against `turaq_test` over IPv4 with external APIs disabled. All seven gates passed. Backend pytest passed 155 tests, orchestrator pytest passed 72 and Vitest passed 53. The command did not request Playwright. This run preceded issue #144.
2. **Revision choice.** Fetched the remote branch and found password recovery changes in PR #142. Opened issue #144 with the `docs` and `e2e-test` labels and branched from `a2c523a` to test the updated mail flow.
3. **Isolation.** Kept pytest on `turaq_test` because its fixtures clear tables. Created and migrated `turaq_e2e_144` for a separate API on port 8103. Started Mailpit on local ports 1125 and 8125 to keep password reset mail local. Verified PostgreSQL readiness, the SMTP connection, HTTP responses from Mailpit, API readiness and catalogue endpoints, and availability of port 4173 for Vite.
4. **Capture correction.** The first E2E launch stopped at lint. PowerShell resolved the relative log filename inside the backend directory after the script changed location. Resolved the output path from the repository root before launching the script again. The interrupted attempt contributes no test results.
5. **Full run at a2c523a.** Ran `.\run-tests.ps1 -E2E`. Ruff, mypy, ESLint and TypeScript passed. Backend pytest passed 170 tests, orchestrator pytest passed 72, Vitest passed 53 and Chromium passed 14. The screenshot generator retained its existing opt-in condition. All eight gates passed with exit code 0.
6. **Review and cleanup.** Checked 102 axe scans with zero blocking findings. Recorded the AnyIO deprecation, Node color warning and Vitest environment timing. Stopped the isolated API and Mailpit, removed the disposable browser database and verified the original API and PostgreSQL remained ready.

## Evidence verification

The [service checks](../testing/evidence/144-preflight.txt), [gate capture](../testing/evidence/144-gates.txt) and [axe counts](../testing/evidence/144-axe.txt) belong to the second run. Codex retained the baseline excerpts separately within the consolidated output and compared the second section with the saved capture. The two revisions differ in password recovery tests. The 15 additional backend passes belong to the newer revision.

No application test failed. The log path correction affected only the invocation. Codex changed no product code, tests, assertions or skip settings. This documentation update used existing results and did not execute a third test run.
