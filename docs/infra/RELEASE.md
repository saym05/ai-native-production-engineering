# Gated GHCR and VPS releases

Prepared for #161. No publication or deployment occurs on push, PR or merge. The release requires the reviewed VPS profile from #160, a separately authorized server setup, and explicit GitHub configuration. Do not enable before the following checks.

## Install the receiver after approval

1. Complete docs/infra/VPS.md including trusted HTTPS for both environments. Install a root-owned reviewed checkout under /opt/turaq. Keep the full checkout for offline Kustomize references. Update this pinned checkout through operator review when platform definitions change. Match the platform revision to the rollout and retain previous ConfigMaps. The CI job cannot edit it.
2. On Ubuntu install python3-yaml, python3-jwt with RSA support (python3-cryptography), curl and kubectl. Verify the GitHub issuer and JWKS are reachable over TLS. Synchronize time. Create distinct non-sudo users turaq-dev and turaq-prod. No Docker group, interactive login, port forwarding or shared home. For each, create its own mode 0700 state directory /var/lib/turaq-release/dev or /var/lib/turaq-release/prod. Grant read-only access only to its own /etc/turaq/dev.kubeconfig or /etc/turaq/prod.kubeconfig. Keep cluster-admin credentials off runners.
3. Issue a different short-lived Kubernetes client identity for each namespace using the operator's certificate service. Configure local API URL, trusted cluster CA and automated renewal. Apply the following with operator access, then use each limited kubeconfig to confirm allowed verbs, denied Secrets reads and denied cross-namespace operations. Workload creation is powerful even without direct Secret access. Keep the service user restricted to the receiver and use admission policy for allowed images.

```bash
for ns in turaq-dev turaq-prod; do
  kubectl -n "$ns" apply -f scripts/release/role.yaml
  kubectl -n "$ns" create rolebinding turaq-release --role=turaq-release --user="$ns"
done
```

4. Bind a different Ed25519 public key to each account. Use a root-owned AuthorizedKeysFile, key-only SSH and a forced command. Check the fingerprint via provider console. For example, prepend this option string to the dev public key, substituting the approved domain and profile. Use --env prod only for the production identity. Omit --private only for public images.

```text
restrict,command="/usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/var/lib/turaq-release/dev /usr/bin/python3 -I -B /opt/turaq/scripts/release/receive.py --env dev --profile recommended --domain example.kz --private"
```

5. The SSH key alone cannot authorize deployment. The receiver checks a short-lived [GitHub OIDC identity](https://docs.github.com/en/actions/reference/security/oidc), including issuer, signing key, time, repository ID, manual main workflow, environment, revision and audience bound to the exact manifest. Keep SSH limited to trusted runner egress. Use an approved static-egress runner or tunnel if standard hosted runners cannot reach the firewall. Never allow open SSH or dynamic unverified host keys.

## GitHub activation checklist

- Confirm reviewed main, required CI checks green, approved images, capacity and restore drill. Configure GHCR packages turaq-api, turaq-web and turaq-pgbouncer under the repository owner. Allow Actions publication via GITHUB_TOKEN only, remove unrelated writers and configure read-only pulls as documented in VPS.md. Confirm the tag absence check works with actual registry permissions. Any ambiguous lookup, existing tag or critical finding blocks publication. Do not delete or reuse release tags. Digests are authoritative.
- Create [GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) turaq-dev and turaq-prod, restricted to main. Require an independent production reviewer, prevent self-review and disable bypass. In each environment set VPS_HOST (DNS or IPv4, port 22) and secrets VPS_KEY and VPS_KNOWN_HOSTS (complete pinned known_hosts line). Keep private keys out of the repository and rotate regularly. Do not configure shared repository deployment keys.
- Keep repository variables TURAQ_RELEASE_ENABLED and TURAQ_PROD_ENABLED unset until separately authorized. First enable only the release switch with value true. Dispatch **Gated VPS release** on current main with confirmation RELEASE and promotion off. Verify all three scan reports, local and remote readiness and environment isolation before authorizing any production release.
- For a new reviewed revision, with both switches explicitly approved and true, request promotion in the initial dispatch. The workflow builds each image once for linux/amd64. After dev succeeds, inspect the scan reports, digests, dev logs and rollback plan, then have another reviewer approve the pending production job. It checks the [run review history](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run) and rejects missing or self approval and stale main. Both environments receive identical digests. The API runtime also contains Alembic and runs the outbox worker.
- Evidence artifacts retain Trivy JSON reports, release.json and sanitized rollout milestones for 14 days. Record the run URL, revision, digests, timestamps, reviewer, verification and recovery outcome in the linked Issue. Never upload credentials, response bodies or raw cluster logs. Reset switches after the approved release window. A running job must be handled by an operator if access is revoked mid-rollout.

## Recovery

The receiver serializes each environment, checks a server dry run, waits for PostgreSQL and runs a forward-only migration Job. It then applies the four workloads, waits for each rollout and checks the public UI and real paginated listings over HTTPS, including the separate API and /readyz in production. Only a verified workload set replaces last-good.yaml atomically.

Migration failure stops the rollout before application changes. Review DB compatibility and Job state. Never reverse a migration automatically. A rollout or smoke failure reapplies the previous manifest and rechecks readiness and HTTPS. CI stays red after a successful recovery. On first install, failed rollback, host loss, interrupted SSH or a stuck migration, stop promotions, isolate traffic and use the manual recovery procedure in VPS.md. Inspect restricted operator logs. Confirm the actual cluster state before retrying. Do not rerun an already published build. After resolving a failed deployment, rerun only the failed deployment job when its inputs are still valid and the migration Job has been reviewed and expired, or cut a new revision. Preserve digests and state across host maintenance.

This checks readiness and immediate smoke. Continuous error-rate rollback, GitOps reconciliation, multi-node availability and successful live drills are still outstanding.

## Reproduce offline

Run from the repository root with Python 3.12, ShellCheck, actionlint and kubeconform. Test doubles replace SSH-independent rollout, Kubernetes and HTTP calls. No release secrets are required.

```bash
python3 -B -m unittest discover -s scripts/ci -v
shellcheck scripts/release/*.sh
actionlint .github/workflows/release.yml
kubeconform -strict -summary -kubernetes-version 1.32.0 scripts/release/role.yaml
```
