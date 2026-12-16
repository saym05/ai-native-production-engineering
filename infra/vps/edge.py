"""Traefik resources for the existing Kustomize routes."""

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def resource(ns, api, kind, name, spec):
    return {
        "apiVersion": api,
        "kind": kind,
        "metadata": {"namespace": ns, "name": name},
        "spec": spec,
    }


def edge(ns, routes, hosts, issuer, monitoring=False):
    def middleware(name, spec):
        return resource(ns, "traefik.io/v1alpha1", "Middleware", name, spec)

    yield resource(
        ns, "traefik.io/v1alpha1", "TLSOption", "modern", {"minVersion": "VersionTLS12"}
    )
    yield resource(
        ns,
        "cert-manager.io/v1",
        "Certificate",
        "turaq",
        {
            "secretName": "turaq-tls",
            "dnsNames": hosts,
            "issuerRef": {"kind": "ClusterIssuer", "name": issuer},
            "privateKey": {"rotationPolicy": "Always"},
        },
    )
    yield middleware(
        "redirect", {"redirectScheme": {"scheme": "https", "permanent": True}}
    )
    headers = yaml.safe_load((ROOT / "kind/ingress-nginx-values.yaml").read_text())[
        "controller"
    ]["addHeaders"]
    if monitoring:
        # Grafana supplies its own script policy.
        headers.pop("Content-Security-Policy")
        yield middleware(
            "login", {"basicAuth": {"secret": "grafana-edge", "removeHeader": True}}
        )
    yield middleware(
        "headers",
        {
            "headers": {
                "stsSeconds": 31536000,
                "stsIncludeSubdomains": True,
                "customResponseHeaders": {**headers, "Server": "", "X-Powered-By": ""},
            }
        },
    )
    yield middleware("gzip", {"compress": {"minResponseBodyBytes": 1024}})
    yield middleware(
        "concurrent",
        {
            "inFlightReq": {
                "amount": 20,
                "sourceCriterion": {"ipStrategy": {"ipv6Subnet": 64}},
            }
        },
    )

    def ingress(name, rules, chain, secure=True):
        spec = {"ingressClassName": "traefik", "rules": rules}
        if secure:
            spec["tls"] = [{"hosts": hosts, "secretName": "turaq-tls"}]
        item = resource(ns, "networking.k8s.io/v1", "Ingress", name, spec)
        ann = item["metadata"]["annotations"] = {
            "traefik.ingress.kubernetes.io/router.entrypoints": "websecure"
            if secure
            else "web",
            "traefik.ingress.kubernetes.io/router.middlewares": ",".join(
                f"{ns}-{key}@kubernetescrd" for key in chain
            ),
        }
        if secure:
            ann["traefik.ingress.kubernetes.io/router.tls.options"] = (
                f"{ns}-modern@kubernetescrd"
            )
            ann["traefik.ingress.kubernetes.io/router.tls"] = "true"
        else:
            # ACME solver routes must take precedence.
            ann["traefik.ingress.kubernetes.io/router.priority"] = "1"
        return item

    for name, rules in routes.items():
        rate, body = {
            "web": (20, 1048576),
            "api-auth": (2, 16384),
            "api-telegram": (5, 65536),
            "grafana": (20, 1048576),
        }[name]
        yield middleware(
            name + "-rate",
            {"rateLimit": {"average": rate, "burst": rate * 3, "period": "1s"}},
        )
        yield middleware(name + "-body", {"buffering": {"maxRequestBodyBytes": body}})
        chain = ["headers", "concurrent", name + "-rate", name + "-body", "gzip"]
        if monitoring:
            chain.append("login")
        yield ingress(name, rules, chain)
        if name in {"web", "grafana"}:
            yield ingress("redirect", rules, ["redirect"], False)
