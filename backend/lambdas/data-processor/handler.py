"""
Data Processor Lambda for Bharat Sewa Assistant
Handles scheme data ingestion and embedding generation
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, List, Any

import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit

from bharat_sewa_common import DynamoDBClient, BedrockClient, OpenSearchClient

# Initialize utilities
logger = Logger()
tracer = Tracer()
metrics = Metrics()

# Initialize clients
dynamodb = DynamoDBClient()
bedrock = BedrockClient()
opensearch = OpenSearchClient()
s3 = boto3.client('s3')

# Environment variables
RAW_BUCKET = os.environ.get('RAW_BUCKET', 'bharat-sewa-dev-raw-data')
SCHEMES_TABLE = os.environ.get('SCHEMES_TABLE', 'bharat-sewa-dev-schemes')


def prepare_embedding_text(scheme: Dict) -> str:
    """Prepare text for embedding generation."""
    parts = [
        scheme.get('scheme_name', ''),
        scheme.get('description', ''),
    ]
    
    # Add benefits
    benefits = scheme.get('benefits', [])
    if benefits:
        benefits_text = "Benefits: " + ", ".join([
            b.get('description', '') for b in benefits
        ])
        parts.append(benefits_text)
    
    # Add target demographics
    demographics = scheme.get('target_demographics', [])
    if demographics:
        parts.append(f"Target: {', '.join(demographics)}")
    
    # Add ministry
    if scheme.get('ministry'):
        parts.append(f"Ministry: {scheme['ministry']}")
    
    # Add tags
    tags = scheme.get('tags', [])
    if tags:
        parts.append(f"Tags: {', '.join(tags)}")
    
    return " ".join(filter(None, parts))


def process_scheme(scheme_data: Dict) -> Dict:
    """Process a single scheme document."""
    scheme_id = scheme_data.get('scheme_id')
    
    if not scheme_id:
        raise ValueError("Scheme ID is required")
    
    # Generate embedding
    embedding_text = prepare_embedding_text(scheme_data)
    embedding = bedrock.generate_embedding(embedding_text)
    
    # Add metadata
    timestamp = datetime.utcnow().isoformat()
    scheme_item = {
        'PK': f'SCHEME#{scheme_id}',
        'SK': 'METADATA#latest',
        'scheme_id': scheme_id,
        'scheme_name': scheme_data.get('scheme_name'),
        'scheme_name_hi': scheme_data.get('scheme_name_hi'),
        'description': scheme_data.get('description'),
        'description_hi': scheme_data.get('description_hi'),
        'ministry': scheme_data.get('ministry'),
        'launch_date': scheme_data.get('launch_date'),
        'expiry_date': scheme_data.get('expiry_date'),
        'status': scheme_data.get('status', 'ACTIVE'),
        'eligibility_rules': scheme_data.get('eligibility_rules', []),
        'benefits': scheme_data.get('benefits', []),
        'application_process': scheme_data.get('application_process', {}),
        'tags': scheme_data.get('tags', []),
        'target_demographics': scheme_data.get('target_demographics', []),
        'geographic_coverage': scheme_data.get('geographic_coverage', ['ALL_STATES']),
        'embedding_id': f'emb_{scheme_id}',
        'created_at': timestamp,
        'updated_at': timestamp,
        'version': 1
    }
    
    return scheme_item, embedding


def batch_process_schemes(schemes: List[Dict]) -> Dict:
    """Process multiple schemes in batch."""
    results = {
        'successful': [],
        'failed': []
    }
    
    for scheme in schemes:
        try:
            scheme_item, embedding = process_scheme(scheme)
            
            # Store in DynamoDB
            dynamodb.put_item(scheme_item)
            
            # Index in OpenSearch
            opensearch.index_scheme(scheme_item, embedding)
            
            results['successful'].append(scheme_item['scheme_id'])
            
        except Exception as e:
            logger.error(f"Error processing scheme {scheme.get('scheme_id')}: {e}")
            results['failed'].append({
                'scheme_id': scheme.get('scheme_id'),
                'error': str(e)
            })
    
    return results


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event, context):
    """Main Lambda handler for data processing."""
    
    try:
        # Check if triggered by S3
        if 'Records' in event:
            for record in event['Records']:
                if record.get('eventSource') == 'aws:s3':
                    bucket = record['s3']['bucket']['name']
                    key = record['s3']['object']['key']
                    
                    logger.info(f"Processing S3 object: {bucket}/{key}")
                    
                    # Get object from S3
                    response = s3.get_object(Bucket=bucket, Key=key)
                    data = json.loads(response['Body'].read())
                    
                    # Process schemes
                    if isinstance(data, list):
                        results = batch_process_schemes(data)
                    else:
                        results = batch_process_schemes([data])
                    
                    metrics.add_metric(name="SchemesProcessed", unit=MetricUnit.Count, 
                                     value=len(results['successful']))
                    
                    return {
                        'statusCode': 200,
                        'body': json.dumps({
                            'message': 'Processing complete',
                            'successful': len(results['successful']),
                            'failed': len(results['failed']),
                            'failed_details': results['failed']
                        })
                    }
        
        # Direct invocation
        elif 'schemes' in event:
            schemes = event['schemes']
            results = batch_process_schemes(schemes)
            
            metrics.add_metric(name="SchemesProcessed", unit=MetricUnit.Count, 
                             value=len(results['successful']))
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'Processing complete',
                    'successful': len(results['successful']),
                    'failed': len(results['failed']),
                    'failed_details': results['failed']
                })
            }
        
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Invalid event format'})
            }
            
    except Exception as e:
        logger.error(f"Error in data processor: {e}")
        metrics.add_metric(name="ProcessingError", unit=MetricUnit.Count, value=1)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
