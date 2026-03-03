"""
Eligibility Engine Lambda for Bharat Sewa Assistant
Handles scheme eligibility checking and matching
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.event_handler import APIGatewayRestResolver
from aws_lambda_powertools.metrics import MetricUnit

from bharat_sewa_common import (
    DynamoDBClient, 
    BedrockClient, 
    OpenSearchClient,
    validate_request
)
from rule_engine import RuleEngine, EligibilityResult

# Initialize utilities
logger = Logger()
tracer = Tracer()
metrics = Metrics()
app = APIGatewayRestResolver()

# Initialize clients
dynamodb = DynamoDBClient()
bedrock = BedrockClient()
opensearch = OpenSearchClient()
rule_engine = RuleEngine()

# Environment variables
ELIGIBILITY_TABLE = os.environ.get('DYNAMODB_TABLE', 'bharat-sewa-dev-eligibility-checks')
SCHEMES_TABLE = os.environ.get('SCHEMES_TABLE', 'bharat-sewa-dev-schemes')


@app.post("/v1/eligibility/check")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def check_eligibility():
    """Check eligibility for schemes based on user profile."""
    start_time = time.time()
    
    try:
        body = app.current_event.json_body or {}
        
        # Validate request
        validate_request(body, ['profile'])
        
        user_id = body.get('user_id', 'anonymous')
        user_profile = body['profile']
        top_k = body.get('top_k', 10)
        language = body.get('language', 'hi')
        
        logger.info(f"Eligibility check for user: {user_id}")
        
        # 1. Generate user embedding from profile
        user_text = profile_to_text(user_profile)
        user_embedding = bedrock.generate_embedding(user_text)
        
        # 2. Semantic search for candidate schemes
        filters = build_filters(user_profile)
        candidates = opensearch.knn_search(
            vector=user_embedding,
            k=20,
            filters=filters
        )
        
        logger.info(f"Found {len(candidates)} candidate schemes")
        
        # 3. Rule-based filtering
        results = []
        for scheme_summary in candidates:
            # Fetch full scheme details from DynamoDB
            scheme = dynamodb.get_item(
                pk=f"SCHEME#{scheme_summary['scheme_id']}",
                sk="METADATA#latest"
            )
            
            if not scheme:
                continue
            
            # Evaluate eligibility rules
            result = rule_engine.evaluate(scheme, user_profile)
            
            if result.score > 0.6:
                # Generate AI explanation
                try:
                    explanation = bedrock.generate_eligibility_explanation(
                        scheme=scheme,
                        user_profile=user_profile,
                        eligibility_result=asdict(result),
                        language=language
                    )
                except Exception as e:
                    logger.warning(f"Failed to generate explanation: {e}")
                    explanation = {
                        'summary': f"You may be eligible for {scheme.get('scheme_name')}",
                        'explanation': 'Please check detailed criteria.',
                        'benefits': [],
                        'documents': [],
                        'next_steps': []
                    }
                
                result.explanation = explanation
                results.append(result)
        
        # 4. Sort by relevance score
        results.sort(key=lambda x: x.score, reverse=True)
        top_results = results[:top_k]
        
        # 5. Store eligibility check
        check_id = f"chk_{int(time.time())}_{user_id[:8]}"
        check_duration_ms = int((time.time() - start_time) * 1000)
        
        check_record = {
            'PK': f'CHECK#{check_id}',
            'SK': f'RESULT#{datetime.utcnow().isoformat()}',
            'check_id': check_id,
            'user_id': user_id,
            'profile_snapshot': user_profile,
            'matched_schemes': [
                {
                    'scheme_id': r.scheme_id,
                    'scheme_name': r.scheme_name,
                    'eligibility_score': r.score,
                    'is_eligible': r.is_eligible,
                    'confidence': r.confidence,
                    'matching_criteria': r.matching_criteria,
                    'missing_criteria': r.missing_criteria,
                    'explanation': r.explanation
                }
                for r in top_results
            ],
            'check_duration_ms': check_duration_ms,
            'ai_model_used': 'claude-3-haiku',
            'created_at': datetime.utcnow().isoformat()
        }
        
        dynamodb.put_item(check_record)
        
        # Metrics
        metrics.add_metric(name="EligibilityCheckSuccess", unit=MetricUnit.Count, value=1)
        metrics.add_metric(name="EligibilityCheckDuration", unit=MetricUnit.Milliseconds, value=check_duration_ms)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'check_id': check_id,
                'matches': [
                    {
                        'scheme_id': r.scheme_id,
                        'scheme_name': r.scheme_name,
                        'eligibility_score': round(r.score, 2),
                        'is_eligible': r.is_eligible,
                        'confidence': round(r.confidence, 2),
                        'matching_criteria': r.matching_criteria,
                        'missing_criteria': r.missing_criteria,
                        'explanation': r.explanation
                    }
                    for r in top_results
                ],
                'total_checked': len(candidates),
                'check_duration_ms': check_duration_ms
            }, default=str)
        }
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }
    except Exception as e:
        logger.error(f"Eligibility check error: {str(e)}")
        metrics.add_metric(name="EligibilityCheckError", unit=MetricUnit.Count, value=1)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Eligibility check failed'})
        }


@app.get("/v1/schemes/search")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def search_schemes():
    """Search schemes by text query."""
    try:
        query_params = app.current_event.query_string_parameters or {}
        query = query_params.get('q', '')
        language = query_params.get('language', 'en')
        
        if not query:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Query parameter "q" is required'})
            }
        
        # Search in OpenSearch
        results = opensearch.search_by_text(query, size=20)
        
        # If Hindi query, also search by Hindi name
        if language == 'hi':
            # Could add Hindi-specific search here
            pass
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'query': query,
                'results': results,
                'total': len(results)
            }, default=str)
        }
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Search failed'})
        }


@app.get("/v1/schemes/<scheme_id>")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def get_scheme(scheme_id: str):
    """Get detailed scheme information."""
    try:
        scheme = dynamodb.get_item(
            pk=f'SCHEME#{scheme_id}',
            sk='METADATA#latest'
        )
        
        if not scheme:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Scheme not found'})
            }
        
        return {
            'statusCode': 200,
            'body': json.dumps(scheme, default=str)
        }
        
    except Exception as e:
        logger.error(f"Error getting scheme: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to get scheme'})
        }


def profile_to_text(profile: Dict) -> str:
    """Convert user profile to text for embedding generation."""
    parts = []
    
    if profile.get('age'):
        parts.append(f"Age: {profile['age']} years")
    
    if profile.get('gender'):
        parts.append(f"Gender: {profile['gender']}")
    
    if profile.get('occupation'):
        parts.append(f"Occupation: {profile['occupation']}")
    
    if profile.get('income_annual'):
        parts.append(f"Annual Income: {profile['income_annual']}")
    
    if profile.get('location', {}).get('state'):
        parts.append(f"State: {profile['location']['state']}")
    
    if profile.get('caste_category'):
        parts.append(f"Category: {profile['caste_category']}")
    
    if profile.get('disability'):
        parts.append("Has disability")
    
    if profile.get('marital_status'):
        parts.append(f"Marital Status: {profile['marital_status']}")
    
    return ". ".join(parts) if parts else "General citizen"


def build_filters(profile: Dict) -> Dict:
    """Build OpenSearch filters from user profile."""
    filters = {}
    
    # Filter by state if available
    if profile.get('location', {}).get('state'):
        filters['state_eligible'] = [
            profile['location']['state'],
            'ALL_STATES'
        ]
    
    return filters


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event, context):
    """Main Lambda handler."""
    return app.resolve(event, context)
