# AI review of the local recovery drill

Issue #25. We replayed [the successful run](api-restart-fixed.txt) after recovery.
The external probe and restart counter supplement [the original log-only analysis](api-restart-triage.md).
The model received the first JSON line below plus a fixed request for a short assessment.
It had no raw logs, fault injection command, commit metadata or Telegram credentials.

The model correctly identified the interrupted route and a likely container restart.
Only the test harness recorded why the process exited. No remediation ran.
This was one ChatGPT-authenticated Codex CLI review. No live Alertmanager or phone delivery was tested.

## Recorded output

```text
{"route": "GET /api/v1/listings", "errors": {"ConnectionAbortedError": 6, "ConnectionResetError": 5}, "api_restart_delta": 1, "first_restored_seconds": 4.219, "third_success_seconds": 4.766}
# TuraqApiDownDev (dev)

- alert: TuraqApiDownDev
- alert started: ?
- suspected cause: API restart observed during outage. Exit cause unconfirmed.
- affected endpoint: GET /api/v1/listings (external probe)
- deployed commit: commit not recorded
- runbook: docs/infra/RUNBOOKS.md, section Local Docker recovery drill
- proposed step (a human runs it): Inspect API exit status and restart count, then verify /readyz and listing search.


## Codex assessment (advisory only)
**Затронутый маршрут:** `GET /api/v1/listings`.

**Симптомы:** 6 ошибок `ConnectionAbortedError`, 5 ошибок `ConnectionResetError`. Первый успешный ответ через 4,219 с, третий — через 4,766 с.

**Предполагаемая причина:** кратковременная недоступность API из-за перезапуска контейнера. Уверенность средняя. Счётчик перезапусков увеличился на один, причинная связь не подтверждена.

**Неизвестно:** причина завершения процесса, точная хронология перезапуска, влияние на другие маршруты.

**Следующие проверки только для чтения:**
- Сопоставить временные метки ошибок и событий Docker.
- Проверить код завершения, признаки OOM и журналы API.
- Изучить историю проверок работоспособности и метрики ресурсов.
```
