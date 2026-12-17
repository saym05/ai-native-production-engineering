# Start Turaq

[Open the public site](https://turaq.com.kz/). For a local demo, follow the steps below. See the [checkpoint](../PROJECT-CHECKPOINT.md) for differences between the deployed version and main.

Needs Docker Desktop, [uv](https://docs.astral.sh/uv/) and Node.js 22 or newer. Run in PowerShell from the repository folder.

| Step | Command | Result |
|---|---|---|
| Start | `.\start-turaq.ps1` | App on http://localhost:5173, API on http://localhost:8000, API reference on http://localhost:8000/docs; 70 demo listings are added if missing |
| Check | `.\check-turaq.ps1` | One OK line per part |
| Run all tests | `.\run-tests.ps1 -E2E` | The same gates as CI, app must be running |
| Stop | `.\stop-turaq.ps1` | Data is kept |

If PowerShell refuses to run a script, start it as `powershell -ExecutionPolicy Bypass -File .\start-turaq.ps1`. This affects that one run only.

The demo listings are invented and each description says so. A second run adds nothing and leaves your own listings alone. `-NoSeed` skips them.

## AI rental advisor (optional, paid)

The advisor on a listing page is off by default. To turn it on, set your own OpenAI key in the same PowerShell window before starting (stop the app first if it is running): `$env:TURAQ_OPENAI_API_KEY = "your-key"`. Each question is then a paid call. Never write the key into a file in the repository. It has not been run against the real API yet.

## Whole app in Docker

```powershell
docker compose --profile web up -d --build
```

App and API on http://localhost:8080.

## Local Kubernetes (optional, needs kind, kubectl, helm, openssl)

```bash
infra/kind/up.sh
```

Hosts `dev.turaq.local`, `app.turaq.local`, `api.turaq.local` with a self-signed certificate. Grafana: `kubectl --context kind-turaq -n observability port-forward svc/lgtm 13000:3000`, then http://localhost:13000 (local only, admin/admin). Details in [docs/infra/README.md](../infra/README.md).
