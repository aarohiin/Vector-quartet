output "table_arns" {
  value = {
    users               = aws_dynamodb_table.users.arn
    schemes             = aws_dynamodb_table.schemes.arn
    sessions            = aws_dynamodb_table.sessions.arn
    eligibility_checks  = aws_dynamodb_table.eligibility_checks.arn
    audit_logs          = aws_dynamodb_table.audit_logs.arn
  }
}

output "table_names" {
  value = {
    users               = aws_dynamodb_table.users.name
    schemes             = aws_dynamodb_table.schemes.name
    sessions            = aws_dynamodb_table.sessions.name
    eligibility_checks  = aws_dynamodb_table.eligibility_checks.name
    audit_logs          = aws_dynamodb_table.audit_logs.name
  }
}
