# Local API recovery drill for #25

On 2026-12-16 we ran an isolated Docker Desktop project on Windows using PostgreSQL 17
and the existing DEV image `turaq-dev-api:20261216t123130737744z` from the #153 run.
The harness uses a temporary database, a loopback port and a Docker restart policy
set to `always` for this experiment. There was no production traffic.

## Observations

The [first attempt](api-restart-first.txt) used a Docker-assigned port. It detected failure
but did not observe recovery on the original address within the 60-second polling window.
A changed port is a hypothesis. The first run did not record the post-restart mapping.

The [second attempt](api-restart-fixed.txt) fixed the host port for the lifetime of the project.
Both readiness and listing search returned HTTP 200 before the fault. Times below start
immediately before requesting SIGTERM for the isolated Uvicorn process.

| Elapsed | Evidence |
|---|---|
| 0.610 s | The connection to GET /api/v1/listings was aborted. |
| 0.860 s | A second failure triggered the local on-call handler. |
| 4.219 s | First successful listing response after 11 failed probes. |
| 4.766 s | Third consecutive HTTP 200. Readiness also passed and the Docker restart counter increased by one. |

The harness waits 250 ms between probes and allows 800 ms per request. These times
measure observed probe outcomes in one run. Both disposable projects were removed.

## Diagnosis and limits

The [read-only analysis](api-restart-triage.md) found four successful application requests.
The failed connections did not yield application access records. The fault is known from
the injection log. The helper could not independently infer its cause. Its Git section
describes the checkout used for diagnosis, not the image revision.

The local probe called the webhook handler directly. No Telegram delivery, model call,
Prometheus evaluation, Alertmanager routing or Kubernetes recovery was exercised.
The cluster rule requires a minute of missing metrics and a further 30 seconds pending.
This short interruption does not qualify as a test of that rule or the phone deadline.
For the next drill, correlate external probes with restart events and a sustained outage
in a disposable monitored namespace. Keep human approval for any remediation.

## Verification after adding probe evidence

The [verification run](api-restart-review.txt) reused the same API image.
The handler identified the route at detection and reported one restart after recovery.
Ten probes failed. The first successful listing response arrived after 4.203 seconds
and the third after 4.750 seconds. This run used no model or phone credentials.

## Repeat locally

From the repository root with Docker Compose and Python 3.12, build the API from the
current checkout. To use an existing local image instead, set `TURAQ_DRILL_IMAGE` to
its tag and skip the build. The recorded run used the older image identified above.

```sh
docker build --target runtime -t turaq-dev-api:drill backend
docker pull postgres:17-alpine
python scripts/ops/local_alert_drill.py
```

The script uses no bot credentials. It now prints a local assessment at detection and
again at recovery, including probe counts. A successful run ends with a PASS line
and a disposal record. The first two archived logs predate the added assessments.
