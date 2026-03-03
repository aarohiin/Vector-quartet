# Lambda Functions for Bharat Sewa Assistant

# Lambda Layer for common Python code
resource "aws_lambda_layer_version" "common_python" {
  layer_name          = "${var.project_name}-${var.environment}-common-python"
  compatible_runtimes = ["python3.11"]
  filename            = "${path.module}/../../../../backend/layers/common-python/common-layer.zip"
  source_code_hash    = filebase64sha256("${path.module}/../../../../backend/layers/common-python/common-layer.zip")
}

# Voice Handler Lambda
resource "aws_lambda_function" "voice_handler" {
  function_name = "${var.project_name}-${var.environment}-voice-handler"
  role          = var.lambda_execution_role_arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = 30
  memory_size   = 1024

  filename         = "${path.module}/../../../../backend/lambdas/voice-handler/function.zip"
  source_code_hash = filebase64sha256("${path.module}/../../../../backend/lambdas/voice-handler/function.zip")

  layers = [aws_lambda_layer_version.common_python.arn]

  environment {
    variables = {
      ENVIRONMENT   = var.environment
      AUDIO_BUCKET  = "${var.project_name}-${var.environment}-audio"
      DYNAMODB_TABLE = "${var.project_name}-${var.environment}-sessions"
    }
  }

  tracing_config {
    mode = "Active"
  }
}

# Eligibility Engine Lambda
resource "aws_lambda_function" "eligibility_engine" {
  function_name = "${var.project_name}-${var.environment}-eligibility-engine"
  role          = var.lambda_bedrock_role_arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = 60
  memory_size   = 2048

  filename         = "${path.module}/../../../../backend/lambdas/eligibility-engine/function.zip"
  source_code_hash = filebase64sha256("${path.module}/../../../../backend/lambdas/eligibility-engine/function.zip")

  layers = [aws_lambda_layer_version.common_python.arn]

  environment {
    variables = {
      ENVIRONMENT     = var.environment
      DYNAMODB_TABLE  = "${var.project_name}-${var.environment}-eligibility-checks"
      SCHEMES_TABLE   = "${var.project_name}-${var.environment}-schemes"
      OPENSEARCH_HOST = aws_opensearch_domain.main.endpoint
    }
  }

  tracing_config {
    mode = "Active"
  }
}

# User Service Lambda
resource "aws_lambda_function" "user_service" {
  function_name = "${var.project_name}-${var.environment}-user-service"
  role          = var.lambda_execution_role_arn
  handler       = "handler.lambda_handler"
  runtime       = "nodejs20.x"
  timeout       = 10
  memory_size   = 512

  filename         = "${path.module}/../../../../backend/lambdas/user-service/function.zip"
  source_code_hash = filebase64sha256("${path.module}/../../../../backend/lambdas/user-service/function.zip")

  environment {
    variables = {
      ENVIRONMENT    = var.environment
      DYNAMODB_TABLE = "${var.project_name}-${var.environment}-users"
    }
  }

  tracing_config {
    mode = "Active"
  }
}

# Data Processor Lambda
resource "aws_lambda_function" "data_processor" {
  function_name = "${var.project_name}-${var.environment}-data-processor"
  role          = var.lambda_bedrock_role_arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = 900
  memory_size   = 3008

  filename         = "${path.module}/../../../../backend/lambdas/data-processor/function.zip"
  source_code_hash = filebase64sha256("${path.module}/../../../../backend/lambdas/data-processor/function.zip")

  layers = [aws_lambda_layer_version.common_python.arn]

  environment {
    variables = {
      ENVIRONMENT     = var.environment
      RAW_BUCKET      = "${var.project_name}-${var.environment}-raw-data"
      SCHEMES_TABLE   = "${var.project_name}-${var.environment}-schemes"
      OPENSEARCH_HOST = aws_opensearch_domain.main.endpoint
    }
  }

  tracing_config {
    mode = "Active"
  }
}

# Notification Service Lambda
resource "aws_lambda_function" "notification_service" {
  function_name = "${var.project_name}-${var.environment}-notification-service"
  role          = var.lambda_execution_role_arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = 30
  memory_size   = 512

  filename         = "${path.module}/../../../../backend/lambdas/notification-service/function.zip"
  source_code_hash = filebase64sha256("${path.module}/../../../../backend/lambdas/notification-service/function.zip")

  layers = [aws_lambda_layer_version.common_python.arn]

  environment {
    variables = {
      ENVIRONMENT = var.environment
    }
  }

  tracing_config {
    mode = "Active"
  }
}

# OpenSearch Domain for vector search
resource "aws_opensearch_domain" "main" {
  domain_name    = "${var.project_name}-${var.environment}"
  engine_version = "OpenSearch_2.11"

  cluster_config {
    instance_type          = "t3.small.search"
    instance_count         = 1
    zone_awareness_enabled = false
  }

  ebs_options {
    ebs_enabled = true
    volume_size = 20
    volume_type = "gp3"
  }

  encrypt_at_rest {
    enabled = true
  }

  node_to_node_encryption {
    enabled = true
  }

  domain_endpoint_options {
    enforce_https       = true
    tls_security_policy = "Policy-Min-TLS-1-2-2019-07"
  }

  access_policies = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = "*"
        }
        Action = "es:*"
        Resource = "arn:aws:es:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:domain/${var.project_name}-${var.environment}/*"
      }
    ]
  })
}

data "aws_region" "current" {}
data "aws_caller_identity" "current" {}
