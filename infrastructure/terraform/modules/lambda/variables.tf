variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
}

variable "lambda_execution_role_arn" {
  description = "IAM role ARN for Lambda execution"
  type        = string
}

variable "lambda_bedrock_role_arn" {
  description = "IAM role ARN for Lambda with Bedrock access"
  type        = string
}
