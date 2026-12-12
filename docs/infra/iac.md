# Infrastructure as Code

Issue #48. **Code only. Nothing has been applied, and no cloud account exists.** Cost estimate:
[finops.md](finops.md).

| Path | Describes |
|---|---|
| `infra/terraform/aws` | VPC (2 public, 2 private subnets, one NAT), EKS with KMS-encrypted Secrets, on-demand and spot node groups, ECR (immutable tags, scan on push), private RDS PostgreSQL 17 with 7-day backups and a managed password, GitHub Actions OIDC role, budget alerts |
| `infra/terraform/local` | the kind add-ons (namespaces, metrics-server, ingress-nginx) as Terraform resources |
| `infra/k8s` | workloads (Kustomize) |

## Checked

`terraform fmt -check` and `terraform validate` pass for both directories:
[evidence/terraform-validate.txt](evidence/terraform-validate.txt). `validate` checks syntax, types
and provider schemas. It does not prove that an apply would succeed: no `plan` has been run,
because that needs cloud credentials. CI repeats the two checks on every pull request.

## Before anyone applies the AWS code

1. Get the budget approved ([finops.md](finops.md)).
2. Create the state bucket (versioned, encrypted, private) once, by hand or with a small bootstrap
   configuration, and write `backend.hcl` with `bucket`, `key` and `region`.
3. Set `admin_cidrs` and `budget_email` in a `terraform.tfvars` that stays untracked.
4. `terraform plan`, read it, then apply.
5. Not yet written: DNS zone, ACM or cert-manager issuer, WAF, External Secrets, the overlay that
   points PgBouncer at RDS, the deploy workflow, `plan` previews on pull requests.
