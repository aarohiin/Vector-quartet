output "function_arns" {
  value = {
    voice_handler         = aws_lambda_function.voice_handler.arn
    eligibility_engine    = aws_lambda_function.eligibility_engine.arn
    user_service          = aws_lambda_function.user_service.arn
    data_processor        = aws_lambda_function.data_processor.arn
    notification_service  = aws_lambda_function.notification_service.arn
  }
}

output "function_names" {
  value = {
    voice_handler         = aws_lambda_function.voice_handler.function_name
    eligibility_engine    = aws_lambda_function.eligibility_engine.function_name
    user_service          = aws_lambda_function.user_service.function_name
    data_processor        = aws_lambda_function.data_processor.function_name
    notification_service  = aws_lambda_function.notification_service.function_name
  }
}

output "opensearch_endpoint" {
  value = aws_opensearch_domain.main.endpoint
}
