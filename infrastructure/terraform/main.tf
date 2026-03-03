terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    bucket = "bharat-sewa-terraform-state"
    key    = "infrastructure/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "bharat-sewa-assistant"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# Local values
locals {
  project_name = "bharat-sewa"
  common_tags = {
    Project     = local.project_name
    Environment = var.environment
  }
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# DynamoDB Tables
module "dynamodb" {
  source = "./modules/dynamodb"
  
  environment = var.environment
  project_name = local.project_name
}

# S3 Buckets
module "s3" {
  source = "./modules/s3"
  
  environment = var.environment
  project_name = local.project_name
}

# IAM Roles
module "iam" {
  source = "./modules/iam"
  
  environment = var.environment
  project_name = local.project_name
  s3_bucket_arn = module.s3.audio_bucket_arn
  dynamodb_table_arns = module.dynamodb.table_arns
}

# Lambda Functions
module "lambda" {
  source = "./modules/lambda"
  
  environment = var.environment
  project_name = local.project_name
  lambda_execution_role_arn = module.iam.lambda_execution_role_arn
  lambda_bedrock_role_arn = module.iam.lambda_bedrock_role_arn
}

# API Gateway
module "api_gateway" {
  source = "./modules/api_gateway"
  
  environment = var.environment
  project_name = local.project_name
  lambda_functions = module.lambda.function_arns
}

# ElastiCache (Redis)
resource "aws_elasticache_subnet_group" "main" {
  name       = "${local.project_name}-${var.environment}-cache-subnet"
  subnet_ids = var.private_subnet_ids
}

resource "aws_security_group" "elasticache" {
  name_prefix = "${local.project_name}-${var.environment}-cache-sg"
  vpc_id      = var.vpc_id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.lambda.id]
  }
}

resource "aws_elasticache_cluster" "main" {
  cluster_id           = "${local.project_name}-${var.environment}"
  engine               = "redis"
  node_type            = var.cache_node_type
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
  subnet_group_name    = aws_elasticache_subnet_group.main.name
  security_group_ids   = [aws_security_group.elasticache.id]
}

# Security Group for Lambda
resource "aws_security_group" "lambda" {
  name_prefix = "${local.project_name}-${var.environment}-lambda-sg"
  vpc_id      = var.vpc_id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# CloudWatch Log Groups
resource "aws_cloudwatch_log_group" "lambda_logs" {
  for_each = toset([
    "voice-handler",
    "eligibility-engine",
    "user-service",
    "data-processor",
    "notification-service"
  ])
  
  name              = "/aws/lambda/${local.project_name}-${var.environment}-${each.value}"
  retention_in_days = var.log_retention_days
}

# Outputs
output "api_gateway_endpoint" {
  value = module.api_gateway.endpoint_url
}

output "dynamodb_table_names" {
  value = module.dynamodb.table_names
}

output "s3_bucket_names" {
  value = module.s3.bucket_names
}
