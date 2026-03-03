output "audio_bucket_arn" {
  value = aws_s3_bucket.audio.arn
}

output "audio_bucket_name" {
  value = aws_s3_bucket.audio.id
}

output "raw_data_bucket_arn" {
  value = aws_s3_bucket.raw_data.arn
}

output "raw_data_bucket_name" {
  value = aws_s3_bucket.raw_data.id
}

output "frontend_bucket_arn" {
  value = aws_s3_bucket.frontend.arn
}

output "frontend_bucket_name" {
  value = aws_s3_bucket.frontend.id
}

output "bucket_names" {
  value = {
    audio     = aws_s3_bucket.audio.id
    raw_data  = aws_s3_bucket.raw_data.id
    frontend  = aws_s3_bucket.frontend.id
  }
}
