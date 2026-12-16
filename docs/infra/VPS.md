# Turaq on one Kazakhtelecom VPS

Preparation only. No server, DNS, registry publication or recovery result is implied. Keep kind and AWS as separate targets. Use a reviewed checkout and explicit operator approval before any commands that change a host. Never point this profile at the kind cluster.

## 1. Size and secure the machine

| Profile | Linux amd64 on Ubuntu 24.04 LTS | Free SSD under /var/lib | Behavior |
| --- | --- | --- | --- |
| reduced | 4 vCPU, 8 GiB RAM (7500 MiB usable) | 65 GiB | One starting replica, API/web HPA 1–2, 10 GiB per DB, 5 GiB per dump volume, 8 GiB LGTM |
| recommended | 8 vCPU, 16 GiB RAM (15000 MiB usable) | 105 GiB | Original HPA/PDBs, 20 GiB per DB, 10 GiB per dump volume, 20 GiB LGTM |

These are admission estimates for a pilot. Verify actual usage, disk IOPS and rollout surge capacity. Local-path volumes share the disk and may exceed requested capacity. Alert on space, failed Jobs, backup age and certificate expiry. Limit telemetry retention. The two databases, cluster state and monitoring share a failure domain. HPA cannot add nodes. Avoid availability and 100K capacity claims. Use separate load generators, approved targets and a measured stop threshold. Add independent nodes, replicated storage, off-host telemetry and tested off-site recovery for HA/DR.

1. Confirm region, provider recovery console, static IP, disk encryption, snapshot policy and an exclusive fresh host. Patch first. Use a sudo operator with an Ed25519 key, verify the host fingerprint out of band, test a second session, then disable root/password login. Keep an emergency console. Use separate forced-command identities for release access.
2. At the provider firewall allow TCP 80/443 publicly and SSH only from approved administrator and runner egress addresses or a private tunnel. Deny other inbound traffic including 6443, 10250, UDP 8472, NodePorts, databases and telemetry. Apply the same IPv6 policy. Preserve internal pod/service forwarding. Permit DNS, time sync, HTTPS for package, image, ACME, API and backup endpoints, plus the selected mail relay. Verify externally after K3s installation.
3. Confirm .kz hosting and DNS rules with registrar and instructor. Point A records for app, api, dev and obs under the chosen domain to the VPS. Use AAAA only if reachable. Check CAA permits Let's Encrypt, HTTP-01 reaches port 80 directly, and SPF, DKIM and DMARC match the mail provider. Keep admin surfaces protected.
4. Install curl, ca-certificates, python3-yaml, iproute2 and a synchronized time service. Disable swap. Check the [K3s configuration](https://docs.k3s.io/installation/configuration) and [HTTP-01 solver](https://cert-manager.io/docs/configuration/acme/http01/). Run these commands from the repository root in a trusted operator session after approval. Set PROFILE, DOMAIN and ACME_EMAIL in the shell first.

```bash
set -euo pipefail
bash infra/vps/preflight.sh "$PROFILE"
sudo env TURAQ_BOOTSTRAP=install-fresh-k3s bash infra/vps/bootstrap.sh "$PROFILE" "$ACME_EMAIL"
```

Bootstrap verifies downloads before installation. It enables K3s Secret encryption, configures Traefik, installs cert-manager and CloudNativePG, creates both restricted application namespaces, observability and two cluster issuers. On partial failure inspect systemd and the operator deployments before resuming the remaining steps manually. Never reinstall over existing data. Use the local root-only kubeconfig for the following operator steps. Confirm node readiness, Traefik chart reconciliation, metrics-server, default local-path storage, NetworkPolicy enforcement and operator webhook readiness. Run server-side dry runs before applying each non-secret render.

## 2. Initialize each namespace

Keep secret material in an approved vault. Do not paste values into shell arguments, Git, tickets, logs or CI artifacts. Use a root-only tmpfs directory, mode 0600 files without trailing newlines, and disable command tracing. Never log Secret YAML. Use a trusted root console for the commands below.

```bash
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
for e in dev prod; do
  python3 -B infra/vps/initialize.py --initialize-local-k3s "$e"
  kubectl -n "turaq-$e" create secret generic backup-remote --from-file=rclone.conf="/run/turaq/$e/rclone.conf"
done
kubectl -n observability create secret generic grafana-admin --from-file=password=/run/turaq/obs/password
kubectl -n observability create secret generic grafana-edge --from-file=users=/run/turaq/obs/users
kubectl -n observability create secret generic oncall-telegram --from-file=TELEGRAM_TOKEN=/run/turaq/obs/bot --from-file=TELEGRAM_CHAT_ID=/run/turaq/obs/chat
```

- Initialization generates distinct database passwords, direct DSNs and JWT secrets. It refuses to replace existing Secrets. If interrupted, reconcile db-owner and turaq-secrets securely with the actual database role. Escrow credentials and K3s recovery material separately. Rotate database credentials in PostgreSQL and both Secrets together, then restart clients. Use a vault controller for ongoing rotation.
- Upload a different rclone config for each namespace. Configure a crypt remote named `encrypted` over private off-site storage with a separate scoped identity and prefix. Enable versioning, object retention and independent key escrow. Test permissions including listing, writing and reading through a separate recovery identity. Do not grant deletion. Confirm location policy.
- Use bcrypt htpasswd format for the Traefik users file. Require separate Grafana login. Verify anonymous access is disabled before allowing observation traffic. The bundled otel-lgtm runs as root and shares resources. Replace or isolate it before handling sensitive production telemetry. On-call uses a real Telegram Secret and the existing read-only responder. Model analysis requires separate configuration.
- For private GHCR packages give the cluster read-only packages access and create `ghcr-pull` in both namespaces with `kubectl -n "$NS" create secret generic ghcr-pull --type=kubernetes.io/dockerconfigjson --from-file=.dockerconfigjson=/run/turaq/docker-config.json`. Use --private for rendering. Leave it off for public images. Rotate and remove temporary files after provisioning.
- Populate optional Google, Telegram, SMTP and sender keys in turaq-secrets through the vault using the exact keys in infra/k8s/base/api.yaml. Keep dev credentials separate. Configure the public callback URLs. The generated public URL defaults to HTTPS. External integrations default off, opt in with --external after consent and configuration.

## 3. Stage, verify and release

```bash
render() { python3 -B infra/vps/render.py --profile "$PROFILE" --domain "$DOMAIN" "$@"; }
for e in obs dev prod; do
  render --env "$e" | kubectl apply --dry-run=server -f -
  render --env "$e" | kubectl apply -f -
done
for ns in turaq-dev turaq-prod; do
  kubectl -n "$ns" wait --for=condition=Ready cluster.postgresql.cnpg.io/db --timeout=600s
done
```

A single PostgreSQL 17 Cluster per app namespace creates database turaq and owner turaq. Verify cross-namespace DB and pool connections are denied. Clients use PgBouncer on 6432. The migration Job and backups use db-rw on 5432. Confirm PVC bindings and the CronJob. Test staging certificates first. Inspect Certificates, Orders and Challenges. Repeat platform renders with --issuer acme-production only after staging succeeds. Wait for the correct issuer, trusted chain, hostnames and renewal time in each namespace. Reapply platform changes separately before matching application changes. Keep previous configuration and image digests.

Release through the gated workflow in #161 after the reviewed renderer is installed on the server. For manual recovery use a verified release JSON with revision (40 hex commit), api, web and pgbouncer (each sha256 plus colon and 64 hex digits). Set RELEASE to its path, use --registry ghcr.io/OWNER in lowercase, and use identical profile, registry and privacy flags throughout. First use dev, then seek explicit production approval. For each environment:

```bash
e=dev
ns="turaq-$e"
revision=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["revision"][:12])' "$RELEASE")
render --env "$e" --private --release "$RELEASE" --part migration | kubectl create -f -
kubectl -n "$ns" wait --for=condition=complete "job/api-migrate-$revision" --timeout=360s
render --env "$e" --private --release "$RELEASE" --part workloads | kubectl apply -f -
for d in pgbouncer api worker web; do kubectl -n "$ns" rollout status "deployment/$d" --timeout=300s; done
```

Stop on any error. Investigate an existing migration Job before retrying. Migrations must be backward compatible. Check /, /api/v1/listings and the prod API /readyz with trusted HTTPS. Check HTTP redirects, TLS 1.2/1.3, HSTS, CSP, body and rate limits and actual client IP handling. Record renewal and SSL Labs A/A+ evidence at docs/infra/tls-proof.png only after measurement. Correlate a real API request through Traefik, API, PostgreSQL and outbox in Tempo, check Loki redaction, Prometheus rates, Grafana dashboards and a controlled dev alert through Alertmanager to Telegram. Save timestamps and redacted evidence.

If readiness or smoke fails, reapply only the previous known-good workloads render with the matching config, wait for all four rollouts and repeat smoke. Never reverse schema automatically. On first install, migration failure or failed rollback, block promotion, isolate traffic and escalate. Preserve the previous renderer and ConfigMaps.

## 4. Backup and recovery drill

Daily UTC schedules are 20:30 dev and 21:00 prod. Seven validated local dumps are copied without deletion to encrypted:turaq/dev or encrypted:turaq/prod. Budget space for eight dumps. Verify the latest remote object and Job completion every day. Target at most one day of loss under successful daily backups. No continuous WAL archive is configured.

1. Start a one-off job with `kubectl -n turaq-dev create job --from=cronjob/postgres-backup drill-$(date +%s)`. Check completion and remote listing. Record the encrypted object version, time and a checksum of the decrypted dump in secure storage.
2. On a disposable isolated PostgreSQL 17 host with no production credentials, retrieve that version through the crypt remote, verify the checksum, and run `pg_restore --list`. Use a fresh database owned by turaq. Run `pg_restore --exit-on-error --no-owner --no-privileges -d turaq_restore verified.dump` against the scratch socket only. Compare Alembic version, counts and integrity checks to the source snapshot. Perform a read-only application smoke and record elapsed recovery time in the drill log.
3. For node loss rebuild a clean host, restore escrowed keys, initialize empty replacement databases, restore verified backups and validate privately before an approved DNS cutover. Keep the old media for investigation. Never test against a live database.

## Course gaps

Confirm acceptance of Kazakhtelecom + K3s + GHCR as an equivalent. The profile retains the PostgreSQL outbox. It adds no Redis service. Host bootstrap alone does not provide Terraform management of DNS, VPS, registry and IAM, locked remote state or PR plans. External WAF/DDoS protection, billing alerts, managed secret rotation, keyless access, off-host recovery, live load, chaos, rollback and telemetry evidence still need independent verification or implementation. See presentation/source/final-project-requirements.md sections 3.1–3.6.
