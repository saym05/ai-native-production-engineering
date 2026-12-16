#!/usr/bin/env python3
"""Render only. The caller decides when and where to apply these manifests."""

import argparse
import json
import re
import subprocess
from pathlib import Path

import yaml

from edge import ROOT, edge, resource

IMAGES = {"api": "api", "web": "web", "worker": "api", "pgbouncer": "pgbouncer"}


def release_images(registry, release):
    if not re.fullmatch(
        r"ghcr\.io/[a-z0-9][a-z0-9_-]*(?:/[a-z0-9][a-z0-9_-]*)*", registry
    ):
        raise ValueError("invalid GHCR prefix")
    rev = release["revision"]
    if not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError("expected a full Git SHA")
    images = {}
    for key in set(IMAGES.values()):
        digest = release[key]
        if not re.fullmatch("sha256:[a-f0-9]{64}", digest):
            raise ValueError("digest required")
        images[key] = f"{registry}/turaq-{key}:sha-{rev}@{digest}"
    return images


def overlay(name):
    output = subprocess.check_output(
        ["kubectl", "kustomize", str(ROOT / "k8s" / name)], text=True
    )
    return list(yaml.safe_load_all(output))


def database(ns, small, storage):
    return resource(
        ns,
        "postgresql.cnpg.io/v1",
        "Cluster",
        "db",
        {
            "instances": 1,
            "imageName": "ghcr.io/cloudnative-pg/postgresql:17@sha256:70664ebcfa1100361b5bdc28bbf06fdbe08db2dc4ad7bd14de33c5e05fe8ea8e",
            "bootstrap": {
                "initdb": {
                    "database": "turaq",
                    "owner": "turaq",
                    "secret": {"name": "db-owner"},
                }
            },
            "storage": {"size": "10Gi" if small else "20Gi", "storageClass": storage},
            "resources": {
                "requests": {"cpu": "250m", "memory": "512Mi"},
                "limits": {
                    "cpu": "1" if small else "2",
                    "memory": "1Gi" if small else "2Gi",
                },
            },
        },
    )


def backup(job, env):
    spec = job["spec"]["jobTemplate"]["spec"]["template"]["spec"]
    job["spec"]["timeZone"] = "Etc/UTC"
    job["spec"]["schedule"] = "30 20 * * *" if env == "dev" else "0 21 * * *"
    spec["automountServiceAccountToken"] = False
    dump = spec.pop("containers")[0]
    next(v for v in dump["env"] if v["name"] == "PGHOST")["value"] = "db-rw"
    spec["initContainers"] = [dump]
    # Mount remote credentials only in the uploader. Never propagate local retention deletions.
    spec["volumes"].append(
        {
            "name": "remote",
            "secret": {"secretName": "backup-remote", "defaultMode": 0o440},
        }
    )
    spec["containers"] = [
        {
            "name": "upload",
            "image": "rclone/rclone:1.76.1@sha256:62dae32d3bf7a5d665b6bdb184ae8a154f94a4ef3481de0172d9f25768166134",
            "command": ["rclone"],
            "args": [
                "copy",
                "/backup",
                f"encrypted:turaq/{env}",
                "--config=/config/rclone.conf",
                "--include=*.dump",
                "--immutable",
                "--retries=3",
            ],
            "volumeMounts": [
                {"name": "remote", "mountPath": "/config", "readOnly": True},
                {"name": "backups", "mountPath": "/backup", "readOnly": True},
            ],
            "resources": dump["resources"],
            "securityContext": dump["securityContext"],
        }
    ]


def restrict_database(ns):
    return resource(
        ns,
        "networking.k8s.io/v1",
        "NetworkPolicy",
        "private-data",
        {
            "podSelector": {
                "matchExpressions": [
                    {"key": "cnpg.io/cluster", "operator": "In", "values": ["db"]}
                ]
            },
            "policyTypes": ["Ingress"],
            "ingress": [
                {
                    "from": [
                        {"podSelector": {}},
                        {
                            "namespaceSelector": {
                                "matchLabels": {
                                    "kubernetes.io/metadata.name": "cnpg-system"
                                }
                            }
                        },
                    ]
                }
            ],
        },
    )


def app(args, release):
    ns = "turaq-" + args.env
    small = args.profile == "reduced"
    domain = args.domain
    hosts = (
        [f"dev.{domain}"] if args.env == "dev" else [f"app.{domain}", f"api.{domain}"]
    )
    images = release_images(args.registry, release) if release else {}
    routes = {}
    for item in overlay("overlays/" + args.env):
        kind = item["kind"]
        meta = item["metadata"]
        name = meta["name"]
        spec = item.get("spec", {})
        if (
            kind == "Namespace"
            or name in {"postgres", "postgres-backend"}
            or kind == "StatefulSet"
        ):
            continue
        if kind == "Ingress":
            for rule in spec["rules"]:
                rule["host"] = rule["host"].replace("turaq.local", domain)
            routes[name] = spec["rules"]
            continue
        if kind == "ConfigMap":
            data = item["data"]
            if "TURAQ_ENV" in data:
                data.update(
                    TURAQ_CORS_ORIGINS="https://" + hosts[0],
                    TURAQ_PUBLIC_URL="https://" + hosts[0],
                    TURAQ_DEMO_CATALOGUE="false",
                    TURAQ_EXTERNAL_APIS_ENABLED=str(args.external).lower(),
                )
            if "pgbouncer.ini" in data:
                data["pgbouncer.ini"] = data["pgbouncer.ini"].replace(
                    "host=postgres-backend", "host=db-rw"
                )
        if kind == "PersistentVolumeClaim":
            spec["storageClassName"] = args.storage
            spec["resources"]["requests"]["storage"] = "5Gi" if small else "10Gi"
        if kind == "CronJob":
            backup(item, args.env)
        if kind == "HorizontalPodAutoscaler" and small:
            spec.update(minReplicas=1, maxReplicas=2)
        if kind == "PodDisruptionBudget" and small:
            spec.pop("minAvailable", None)
            spec["maxUnavailable"] = 1
        if kind in ("Job", "Deployment"):
            if not release:
                continue
            pod = spec["template"]["spec"]
            pod["automountServiceAccountToken"] = False
            if args.private:
                pod["imagePullSecrets"] = [{"name": "ghcr-pull"}]
            spec["template"]["metadata"].setdefault("annotations", {})[
                "turaq.kz/revision"
            ] = release["revision"]
            if kind == "Job":
                meta["name"] = "api-migrate-" + release["revision"][:12]
                spec["ttlSecondsAfterFinished"] = 86400
                for container in pod["containers"] + pod["initContainers"]:
                    container["image"] = images["api"]
                yield "migration", item
                continue
            container = pod["containers"][0]
            container["image"] = images[IMAGES[name]]
            if small:
                spec["replicas"] = 1
            if name == "worker":
                for probe in ("startupProbe", "readinessProbe"):
                    container[probe] = {
                        "exec": {"command": ["python", "-m", "app.heartbeat"]},
                        "periodSeconds": 5,
                        "timeoutSeconds": 4,
                        "failureThreshold": 18,
                    }
            yield "workloads", item
            continue
        yield "platform", item
    yield "platform", database(ns, small, args.storage)
    yield "platform", restrict_database(ns)
    yield (
        "platform",
        resource(
            ns,
            "networking.k8s.io/v1",
            "NetworkPolicy",
            "private-pool",
            {
                "podSelector": {
                    "matchLabels": {"app.kubernetes.io/name": "turaq-pgbouncer"}
                },
                "policyTypes": ["Ingress"],
                "ingress": [{"from": [{"podSelector": {}}]}],
            },
        ),
    )
    for item in edge(ns, routes, hosts, args.issuer):
        yield "platform", item


def monitoring(args):
    ns = "observability"
    host = "obs." + args.domain
    for name in ("lgtm", "alertmanager"):
        rules = [{"from": [{"podSelector": {}}]}]
        if name == "lgtm":
            for namespaces, ports in [
                (["kube-system"], [3000]),
                (["turaq-dev", "turaq-prod", "kube-system"], [4317, 4318]),
            ]:
                rules.append(
                    {
                        "from": [
                            {
                                "namespaceSelector": {
                                    "matchLabels": {"kubernetes.io/metadata.name": src}
                                }
                            }
                            for src in namespaces
                        ],
                        "ports": [{"port": port, "protocol": "TCP"} for port in ports],
                    }
                )
        yield resource(
            ns,
            "networking.k8s.io/v1",
            "NetworkPolicy",
            "private-" + name,
            {
                "podSelector": {"matchLabels": {"app.kubernetes.io/name": name}},
                "policyTypes": ["Ingress"],
                "ingress": rules,
            },
        )
    for item in overlay("observability"):
        name = item["metadata"]["name"]
        if (
            name in {"oncall-phone-mock", "mock-telegram"}
            or item["kind"] == "Namespace"
        ):
            continue
        if item["kind"] == "Deployment":
            pod = item["spec"]["template"]["spec"]
            c = pod["containers"][0]
            if name == "oncall":
                c["envFrom"] = [{"secretRef": {"name": "oncall-telegram"}}]
            if name in {"lgtm", "alertmanager"}:
                if name == "alertmanager":
                    pod["securityContext"]["fsGroup"] = 65534
                size = (
                    "1Gi"
                    if name == "alertmanager"
                    else ("8Gi" if args.profile == "reduced" else "20Gi")
                )
                item["spec"]["strategy"] = {"type": "Recreate"}
                data = next(v for v in pod["volumes"] if v["name"] == "data")
                data.pop("emptyDir")
                data["persistentVolumeClaim"] = {"claimName": name}
                yield resource(
                    ns,
                    "v1",
                    "PersistentVolumeClaim",
                    name,
                    {
                        "storageClassName": args.storage,
                        "accessModes": ["ReadWriteOnce"],
                        "resources": {"requests": {"storage": size}},
                    },
                )
            if name == "lgtm":
                item["metadata"]["labels"].pop("turaq.kz/local-only", None)
                c["env"] = [
                    {"name": "GF_AUTH_ANONYMOUS_ENABLED", "value": "false"},
                    {"name": "GF_AUTH_DISABLE_LOGIN_FORM", "value": "false"},
                    {
                        "name": "GF_SECURITY_ADMIN_PASSWORD",
                        "valueFrom": {
                            "secretKeyRef": {"name": "grafana-admin", "key": "password"}
                        },
                    },
                ]
        yield item
    routes = {
        "grafana": [
            {
                "host": host,
                "http": {
                    "paths": [
                        {
                            "path": "/",
                            "pathType": "Prefix",
                            "backend": {
                                "service": {"name": "lgtm", "port": {"number": 3000}}
                            },
                        }
                    ]
                },
            }
        ]
    }
    yield from edge(ns, routes, [host], args.issuer, True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", required=True)
    parser.add_argument("--profile", choices=["reduced", "recommended"], required=True)
    parser.add_argument("--env", choices=["dev", "prod", "obs"], required=True)
    parser.add_argument(
        "--part", choices=["platform", "migration", "workloads"], default="platform"
    )
    parser.add_argument("--storage", default="local-path")
    parser.add_argument("--external", action="store_true")
    parser.add_argument("--private", action="store_true")
    parser.add_argument(
        "--issuer", choices=["acme-staging", "acme-production"], default="acme-staging"
    )
    parser.add_argument("--registry", default="ghcr.io/saym05")
    parser.add_argument("--release", type=Path)
    args = parser.parse_args()
    if (
        not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+kz", args.domain)
        or len(args.domain) > 248
    ):
        parser.error("expected a .kz domain")
    if args.part != "platform" and (args.env == "obs" or not args.release):
        parser.error("deployment requires an app environment and digest file")
    release = json.loads(args.release.read_text()) if args.release else None
    docs = (
        monitoring(args)
        if args.env == "obs"
        else (d for part, d in app(args, release) if part == args.part)
    )
    print(yaml.safe_dump_all(list(docs), sort_keys=False))


if __name__ == "__main__":
    main()
