# Terraform (code only)

Nothing here has been applied. `aws/` describes the cloud target; `local/` describes the kind
add-ons that `infra/kind/up.sh` installs today. See [docs/infra/iac.md](../../docs/infra/iac.md).

```bash
terraform -chdir=infra/terraform/aws init -backend=false && terraform -chdir=infra/terraform/aws validate
terraform -chdir=infra/terraform/local init -backend=false && terraform -chdir=infra/terraform/local validate
```

Do not run `apply` on `aws/`: it creates billable resources.
