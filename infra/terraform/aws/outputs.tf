output "cluster_name" {
  value = aws_eks_cluster.this.name
}

output "ecr_repository_urls" {
  value = { for name, repo in aws_ecr_repository.this : name => repo.repository_url }
}

output "database_endpoint" {
  value = aws_db_instance.this.endpoint
}

output "database_secret_arn" {
  value = aws_db_instance.this.master_user_secret[0].secret_arn
}

output "ci_role_arn" {
  value = aws_iam_role.ci.arn
}
