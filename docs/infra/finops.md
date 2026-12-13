# FinOps: estimated cloud cost

Issue #48. **Everything below is an estimate from published list prices. Nothing has been bought or
run in a cloud; the money spent on this project's infrastructure is 0.** Prices were read on
2026-12-12, exclude VAT and any free tier or discount, and use 730 hours per month.

The sizing is the Terraform target in `infra/terraform/aws` (eu-central-1). It has not been load
tested; the load results in [../load-testing/REPORT.md](../load-testing/REPORT.md) come from a
laptop and do not transfer to these machines.

## Unit prices

| Item | Price used | Region of that price | Source |
|---|---|---|---|
| EKS control plane, standard support | $0.10 per hour | all | [aws.amazon.com/eks/pricing](https://aws.amazon.com/eks/pricing/) |
| EC2 t3.medium on demand (2 vCPU, 4 GiB) | $0.048 per hour | Frankfurt | [AWS EC2 price list](https://aws.amazon.com/ec2/pricing/on-demand/), published 2026-12-11 |
| EC2 t3.medium spot | about $0.0186 per hour, varies | Frankfurt | [doit.com](https://www.doit.com/compute/compute/aws/eu-central-1/t3.medium) (third party) |
| NAT gateway | $0.052 per hour + $0.052 per GB | Frankfurt | [outboundgateway.com](https://outboundgateway.com/blogs/aws-nat-gateway-pricing/) (third party; [AWS page](https://aws.amazon.com/vpc/pricing/) shows $0.045 for its example region) |
| Public IPv4 address | $0.005 per hour | all | [aws.amazon.com/vpc/pricing](https://aws.amazon.com/vpc/pricing/) |
| Application Load Balancer | $0.0225 per hour + LCU | AWS example region | [aws.amazon.com/elasticloadbalancing/pricing](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| RDS PostgreSQL db.t4g.micro / small | $0.016 / $0.032 per hour | page default region | [aws.amazon.com/rds/postgresql/pricing](https://aws.amazon.com/rds/postgresql/pricing/) |
| RDS gp3 storage | $0.115 per GB-month | us-east-1 | [selfhost.dev](https://selfhost.dev/blog/aws-rds-cost-breakdown-2026/) (third party) |
| ECR storage | $0.10 per GB-month | all | [aws.amazon.com/ecr/pricing](https://aws.amazon.com/ecr/pricing/) |

Rows marked as another region or third party are the weakest numbers; check them in the AWS Pricing
Calculator before approving a budget.

## Monthly baseline (idle, always on)

| Item | Quantity | USD per month |
|---|---|---|
| EKS control plane | 1 | 73.00 |
| Worker nodes, on demand | 2 x t3.medium | 70.08 |
| NAT gateway, hours only | 1 | 37.96 |
| Public IPv4 | 3 (NAT, load balancer in 2 zones) | 10.95 |
| Load balancer, hours only | 1 | 16.43 |
| RDS db.t4g.micro, single zone | 1 | 11.68 |
| RDS storage | 20 GB | 2.30 |
| ECR storage | 5 GB | 0.50 |
| **Total** | | **about 223** (0.31 per hour) |

Not priced: node disks, KMS key, Secrets Manager, CloudWatch log ingestion, data transfer out,
load balancer capacity units, RDS backup storage above the free allowance, the `.kz` domain. Expect
the real bill to be somewhat higher.

## Peak during a load test

| Addition | USD per hour |
|---|---|
| 4 spot t3.medium (burst node group at maximum) | 0.074 |
| RDS scaled up from micro to small | 0.016 |
| **Total while testing** | **about 0.40 per hour, plus traffic** |

20 hours of load testing in a month would add about $1.80. Leaving the peak shape on for a whole
month would add about $66. NAT data processing is charged per GB and grows with traffic.

## Ways to lower it

| Change | Saves per month | Cost of doing it |
|---|---|---|
| Spot for the burst group (in the Terraform) | about 60% of on-demand burst price | pods can be interrupted; the API is stateless and has a PodDisruptionBudget |
| Keep the burst group at 0 when idle (in the Terraform) | up to 140 compared with 4 on-demand nodes always on | scale-up takes minutes |
| Nodes in public subnets, no NAT gateway | about 42 | nodes get public addresses; rejected for production |
| Delete the dev environment outside working hours | depends on hours | needs a schedule |
| Stay in EKS standard support | avoids +$365 ($0.50 per hour) | upgrade about once a year |
| 1-year Savings Plan for the two base nodes | not priced here | commitment |

A single small VM with k3s would be far cheaper than EKS and is an approved equivalent in the brief,
but it gives up the managed control plane and database. It was not priced here.

## Guard rails

The Terraform defines a monthly budget ($250 by default) with alerts at 80% actual and 100%
forecast. It has not been created.

## Public hosting under a `.kz` name (checked 2026-12-13)

The AWS estimate above cannot serve a `.kz` domain. The registry requires a `.kz` name to point at
server hardware located in Kazakhstan ([KazNIC FAQ](https://nic.kz/en/domains/faq)); DNS servers
may be elsewhere and no local company is needed. AWS Frankfurt does not meet this.

The option that does is **Yandex Cloud, Kazakhstan region** (Managed Kubernetes and Container
Registry, the approved equivalent of EKS and ECR). From its published prices
([Managed Kubernetes pricing](https://yandex.cloud/ru-kz/docs/managed-kubernetes/pricing), VAT
included): one master plus two 2 vCPU / 8 GB workers and a database VM of the same size is about
**125,600 ₸ a month (about 268 USD)**. The arithmetic is in
[../product/unit_economics.py](../product/unit_economics.py). Load balancer, traffic and registry
storage are not in that figure. The Terraform in this repository targets AWS and has **not** been
ported to Yandex Cloud.

A `.kz` registration is bought from an [accredited registrar](https://nic.kz/en/registrars/list).
A third-party listing showed about 6,600 ₸ a year; confirm it with the registrar.

### Three states of this project

| State | What exists |
|---|---|
| Local | kind cluster with dev and prod namespaces; this is what has been run and verified |
| Deployment-ready | container images, Kubernetes manifests, AWS Terraform (validated, never applied) |
| Public | nothing: no domain, no certificate, no cloud account, no spend |

### Activation checklist (each step needs the owner's approval to spend)

1. Create a Yandex Cloud Kazakhstan account with billing and a monthly budget alert.
2. Register the `.kz` name; point an A record at the cluster's load balancer address.
3. Create the registry, the Managed Kubernetes cluster and the database; push the images.
4. Install ingress-nginx and cert-manager, and use a Let's Encrypt issuer in place of the local one
   ([tls.md](tls.md)).
5. Create the Kubernetes secrets from the shell, apply the prod overlay, run the migration job.
6. Set the Google OAuth redirect URL and the Telegram webhook to the public address.
7. Run the TLS grade check and one smoke load test against the public address, and record both.
