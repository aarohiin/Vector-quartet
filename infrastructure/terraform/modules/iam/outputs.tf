output "lambda_execution_role_arn" {
  value = aws_iam_role.lambda_execution.arn
}

output "lambda_bedrock_role_arn" {
  value = aws_iam_role.lambda_bedrock.arn
}

output "api_gateway_cloudwatch_role_arn" {
  value = aws_iam_role.api_gateway_cloudwatch.arn
}

output "step_functions_role_arn" {
  value = aws_iam_role.step_functions.arn
}
