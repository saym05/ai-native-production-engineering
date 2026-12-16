# Phone-to-dev pipeline (Telegram)

Issue #23. Code: `orchestrator/telegram_bot.py`. Tests: `orchestrator/tests/test_telegram_bot.py`
(fake Telegram transport, fake driver).

Historical status on 2026-12-13: the code and tests are done. No bot token exists yet, so nothing has run
against Telegram, there are no chat screenshots, and `presentation/dev-info.md` has no phone run
to show. No Claude credential is configured for headless runs, so a real run would stop at intake.

## Codex through ChatGPT (Issue #23)

Use a dedicated bot. Stop any earlier polling window first. Start in the repository root
with a Python environment for the orchestrator, git author configured, GitHub CLI logged in,
Gitleaks, Docker Desktop and Codex CLI on PATH. Check `codex login status` for ChatGPT.
Build the QA image once with `python -m orchestrator sandbox-build`.
Neither a Claude key nor a separate OpenAI API key is used by this driver.

```powershell
$env:TURAQ_ORCH_DRIVER = 'codex'
$env:TURAQ_ORCH_DEPLOY = 'compose'
$env:TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS = Read-Host 'Your private Telegram chat ID'
$secret = Read-Host 'Bot token' -AsSecureString
try {
    $env:TURAQ_ORCH_TELEGRAM_TOKEN = [Net.NetworkCredential]::new('', $secret).Password
    python -m orchestrator.telegram_bot
} finally {
    Remove-Item Env:TURAQ_ORCH_TELEGRAM_TOKEN -ErrorAction SilentlyContinue
    $secret.Dispose()
}
```

This example publishes real issues and PRs. Use only non-sensitive requests.
Compose creates a separate Docker Desktop project per tag, with temporary PostgreSQL
storage and a loopback-only web port. Open the reported URL on the host computer.
The preview starts with an empty catalogue and cannot be promoted to production.
To remove one preview and discard its data, substitute the reported tag below.

```powershell
python -c "from orchestrator.compose_preview import ComposePreview; p=ComposePreview('TAG'); p.docker(*p.compose, 'down')"
```

Set the deploy flag to `none` to skip DEV. The default `kind` requires the kind-turaq cluster.
After a transient GitHub CLI publication failure the runner checks the exact branch and base.
It reuses an open PR or makes one REST creation attempt if the lookup confirms no PR.
If GitHub cannot confirm the result, inspect the branch before submitting another request.

On 2026-12-16 a Telegram request created #151. Publication timed out and PR #152
was recovered manually. The new lookup subsequently found #152. A separate local
Docker Desktop preview of a0b78e4 returned HTTP 422 for min_total=200001 and
max_total=200000, and HTTP 200 for equal bounds of 200000 on GET /api/v1/listings.
This run did not exercise automatic recovery or automatic deployment end to end.
Set the driver to `fake` for simulations or `real` for the original Claude path.

If the CLI reports an exhausted quota, keep the same checkout and saved run.
Send `/resume <run_id>` from the originating private chat after the allowance resets.
The bot checks the allow-list, owner fingerprint, provider and paused status.
The same Issue and worktree are reused. The interrupted step starts a fresh turn.
Completed nodes keep their results. Repeated resume commands for a finished run are refused.
The command does not retry ordinary failures or override review or approval gates.

## What happens to a message

1. The bot long-polls `getUpdates`. Messages from chats outside the allow-list get a refusal,
   and no Issue is created and no tokens are spent.
2. Voice: when `TURAQ_ORCH_STT_PROVIDER=openai` and `TURAQ_ORCH_STT_API_KEY` are set, the bot
   downloads the voice note, transcribes it (Whisper API), and echoes "Heard: ..." back.
   Without them it replies that voice needs configuration and does nothing else.
3. The first line becomes the title and the whole message the body. The orchestrator creates
   an Issue labelled `feature`, `ai-agent`, `phone-triggered` and runs intake first.
   - reject: the bot sends the reason to the chat and comments it on the Issue.
   - clarify: the bot sends the questions. Your next message in that chat is taken as the
     answer, and intake runs again with it.
4. The bot sends one line as each stage starts.
5. Approved requests go through PM, eng review, dev and QA, then a deploy to the `turaq-dev`
   namespace of the local cluster and a pull request. The reply has the Issue and PR links, the
   test summary, the secret scan, cost and tokens, and the DEV address. That address is on the
   local cluster, so it does not open from the phone.
6. `/approve <run_id>` promotes the same images to `turaq-prod`. Only an allow-listed private chat
   can send it. Nothing is merged: you merge the pull request on GitHub.

The bot handles one message at a time. A full run blocks polling until it finishes, which is
fine for one owner and keeps runs from competing for the same budget.

## Setup (owner)

1. In Telegram, open @BotFather, send `/newbot`, and copy the token. Use a **separate bot** from
   the product's notification bot: that one uses a webhook (`backend/app/routers/telegram.py`),
   and Telegram refuses `getUpdates` on a bot that has a webhook set.
2. Send any message to the new bot. In PowerShell, set the token for this window only and read
   your chat id from the answer:

   ```powershell
   $env:TURAQ_ORCH_TELEGRAM_TOKEN = Read-Host "Bot token"
   (Invoke-RestMethod "https://api.telegram.org/bot$env:TURAQ_ORCH_TELEGRAM_TOKEN/getUpdates").result.message.chat.id
   ```

3. Give the agents a Claude credential. They run in a container that cannot see your own login.
   `claude setup-token` prints a long-lived token; an API key works too. Runs cost money, capped
   at 3 USD per run and 10 USD per day by default.

   ```powershell
   claude setup-token
   $env:CLAUDE_CODE_OAUTH_TOKEN = Read-Host "Token printed above"
   ```

4. In the same window, from the repository root (needs Docker, `git`, a logged-in `gh`, `uv`,
   `gitleaks` and the `turaq` kind cluster):

   ```powershell
   $env:TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS = "<chat id from step 2>"
   uv run --project orchestrator python -m orchestrator sandbox-build
   uv run --project orchestrator python -m orchestrator.telegram_bot
   ```

   Optional voice: `TURAQ_ORCH_STT_PROVIDER=openai` and `TURAQ_ORCH_STT_API_KEY`.
5. Dry run without spending tokens or touching GitHub: set `$env:TURAQ_ORCH_DRIVER = "fake"`.

Never put these values in a file in the repository.

## Evidence to collect for grading

The run JSON is in `docs/agents/runs/<run_id>.json`. The `phone-triggered` Issue and the PR
links come from the bot's final reply. Take chat screenshots (request, intake reply, final
reply) and add them to `presentation/dev-info.md`.

## Bug requests and interrupted conversations

Use `/bug <description>`, `Bug: ...` or `Ошибка: ...` for a backend bug. The bot applies the bug label and the runner requires a failing regression before implementation. For clarification after a restart, use `/resume <run_id>` from the original private chat with the original driver, then answer the restored question. The development result includes the defensive suite count and local browser evidence reference. Install the browser prerequisites in ORCHESTRATOR.md first. A local preview link is reachable only on the host unless separately routed.
