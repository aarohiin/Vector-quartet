output "endpoint_url" {
  value = "${aws_api_gateway_stage.main.invoke_url}"
}

output "rest_api_id" {
  value = aws_api_gateway_rest_api.main.id
}

output "rest_api_execution_arn" {
  value = aws_api_gateway_rest_api.main.execution_arn
}
