# TLS

## What runs today (local)

- `infra/kind/up.sh` creates a self-signed certificate for `*.turaq.local`, valid 30 days, and
  stores it as the `turaq-tls` Secret in both namespaces. The key is never written to the repository.
- ingress-nginx terminates TLS, redirects HTTP to HTTPS with 308 and sends HSTS
  (`max-age=31536000; includeSubDomains`). Evidence: [evidence/ingress-curl.txt](evidence/ingress-curl.txt).
- Traffic inside the cluster (ingress to API, API to PgBouncer, PgBouncer to PostgreSQL, telemetry)
  is plain TCP.

## Public VPS · 17 December 2026

[Qualys SSL Labs](https://www.ssllabs.com/ssltest/analyze.html?d=turaq.com.kz&hideResults=on) assessed `turaq.com.kz` at 13:44:36 UTC and gave it **A**. The endpoint supported TLS 1.2 and 1.3. SSL Labs reported HSTS absent on the public host. The local ingress policy above applies only to kind.

- [Captured SSL Labs report](tls-proof.png) and [selected API fields](evidence/ssl-labs-2026-12-17.json). The live link can change on retest.
- [Independent HTTP and certificate checks](evidence/public-site-2026-12-17.txt) show a 308 redirect, HTTPS 200 and a Let's Encrypt certificate. Automated renewal still needs separate verification.

## If migrating to a managed cluster

1. Prepare DNS cutover from the VPS and verify the target load balancer.
2. Install cert-manager with a Let's Encrypt `ClusterIssuer` (HTTP-01 or DNS-01), and replace
   `turaq-tls` with a `cert-manager.io/cluster-issuer` annotation on each Ingress. Test against the
   staging issuer first to stay inside rate limits.
3. Set `ssl-protocols: "TLSv1.2 TLSv1.3"` explicitly in the ingress-nginx values.
4. Turn on HSTS preload only after every subdomain serves HTTPS.
5. Require TLS to the managed database (`sslmode=verify-full` with the RDS CA) from PgBouncer
   (`server_tls_sslmode`).
6. Scan with SSL Labs and save the result as `docs/infra/tls-proof.png`.
7. Alert when a certificate has less than 14 days left.
