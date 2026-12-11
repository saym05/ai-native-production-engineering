# Phone-to-dev pipeline (Telegram)

Issue #23. Code: `orchestrator/telegram_bot.py`. Tests: `orchestrator/tests/test_telegram_bot.py`
(fake Telegram transport, fake driver).

Status on 2026-12-11: the code and tests are done. No bot token exists yet, so nothing has run
against Telegram, there are no chat screenshots, and `presentation/dev-info.md` has no phone run
to show. Headless `claude` on the build machine is not logged in either (see
`docs/agents/ORCHESTRATOR.md`, Real runs). A phone run would escalate at intake until that is
fixed.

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
4. Approved requests go through PM, eng review, dev and QA. The bot then replies with the Issue
   link, the PR link, the pytest summary line, the gitleaks result, the run cost and tokens.
   DEV preview is reported as "not deployed yet" until a dev cluster exists.
5. Nothing is merged. Approval stays with a human
   (`python -m orchestrator approve <run_id> --by <name>`, then merge on GitHub).

The bot handles one message at a time. A full run blocks polling until it finishes, which is
fine for one owner and keeps runs from competing for the same budget.

## Setup (owner)

1. In Telegram, open @BotFather, run `/newbot`, and copy the token. Use a **separate bot** from
   the product's notification bot: that one uses a webhook (`backend/app/routers/telegram.py`),
   and Telegram refuses `getUpdates` on a bot that has a webhook set.
2. Send any message to the new bot, then find your chat id:
   `curl -s "https://api.telegram.org/bot$TURAQ_ORCH_TELEGRAM_TOKEN/getUpdates"` and read
   `message.chat.id`.
3. On the machine that runs the orchestrator (it needs `git`, `gh` logged in, `uv`, `gitleaks`,
   Docker Postgres for the backend tests, and `claude` logged in), set the environment.
   Use the shell or a secret manager. Do not put these values in a file in this repo.

   ```bash
   export TURAQ_ORCH_TELEGRAM_TOKEN=...            # from BotFather
   export TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS=... # comma separated
   # optional voice support
   export TURAQ_ORCH_STT_PROVIDER=openai
   export TURAQ_ORCH_STT_API_KEY=...
   ```

4. Check headless Claude works: `claude auth status` must show `"loggedIn": true`.
5. Start the bot from the repository root:
   `uv run --project orchestrator python -m orchestrator.telegram_bot`
6. Dry run without spending tokens or touching GitHub: add `TURAQ_ORCH_DRIVER=fake`.

## Evidence to collect for grading

The run JSON is in `docs/agents/runs/<run_id>.json`. The `phone-triggered` Issue and the PR
links come from the bot's final reply. Take chat screenshots (request, intake reply, final
reply) and add them to `presentation/dev-info.md`.
