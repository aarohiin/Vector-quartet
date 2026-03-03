variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
}

variable "s3_bucket_arn" {
  description = "S3 bucket ARN for Lambda access"
  type        = string
}

variable "dynamodb_table_arns" {
  description = "DynamoDB table ARNs for Lambda access"
  type        = map(string)
}
