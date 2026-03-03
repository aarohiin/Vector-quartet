"""
Voice Handler Lambda for Bharat Sewa Assistant
Handles STT and TTS operations
"""

import os
import json
import base64
import time
from datetime import datetime
from typing import Dict, Any

import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.event_handler import APIGatewayRestResolver
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.metrics import MetricUnit

from bharat_sewa_common import DynamoDBClient, validate_request

# Initialize utilities
logger = Logger()
tracer = Tracer()
metrics = Metrics()
app = APIGatewayRestResolver()

# AWS Clients
transcribe = boto3.client('transcribe')
polly = boto3.client('polly')
s3 = boto3.client('s3')
dynamodb = DynamoDBClient()

# Environment variables
AUDIO_BUCKET = os.environ.get('AUDIO_BUCKET', 'bharat-sewa-dev-audio')
SESSIONS_TABLE = os.environ.get('DYNAMODB_TABLE', 'bharat-sewa-dev-sessions')


@app.post("/v1/sessions")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def create_session():
    """Create a new voice session."""
    try:
        body = app.current_event.json_body or {}
        user_id = body.get('user_id', 'anonymous')
        language = body.get('language', 'hi-IN')
        channel = body.get('channel', 'voice')
        
        session_id = f"sess_{int(time.time())}_{user_id[:8]}"
        timestamp = datetime.utcnow().isoformat()
        
        session_item = {
            'PK': f'SESSION#{session_id}',
            'SK': f'EVENT#{timestamp}',
            'session_id': session_id,
            'user_id': user_id,
            'channel': channel,
            'language': language,
            'conversation_context': {
                'turn_count': 0,
                'last_intent': None,
                'entities_extracted': {},
                'pending_action': None,
                'conversation_history': []
            },
            'started_at': timestamp,
            'last_activity_at': timestamp,
            'status': 'ACTIVE',
            'TTL': int(time.time()) + (7 * 24 * 60 * 60)  # 7 days
        }
        
        dynamodb.put_item(session_item)
        
        metrics.add_metric(name="SessionCreated", unit=MetricUnit.Count, value=1)
        
        return {
            'statusCode': 201,
            'body': json.dumps({
                'session_id': session_id,
                'language': language,
                'status': 'ACTIVE',
                'created_at': timestamp
            })
        }
        
    except Exception as e:
        logger.error(f"Error creating session: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to create session'})
        }


@app.post("/v1/voice/transcribe")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def transcribe_audio():
    """Handle audio transcription from user."""
    try:
        body = app.current_event.json_body or {}
        
        # Validate request
        validate_request(body, ['session_id', 'audio_data'])
        
        session_id = body['session_id']
        audio_base64 = body['audio_data']
        language = body.get('language', 'hi-IN')
        audio_format = body.get('format', 'ogg')
        
        # Decode audio
        audio_bytes = base64.b64decode(audio_base64)
        
        # Upload to S3 for Transcribe
        s3_key = f"audio-input/{session_id}/{int(time.time())}.{audio_format}"
        s3.put_object(
            Bucket=AUDIO_BUCKET,
            Key=s3_key,
            Body=audio_bytes,
            ContentType=f'audio/{audio_format}'
        )
        
        # Start transcription job
        job_name = f"transcribe-{session_id}-{int(time.time())}"
        transcribe.start_transcription_job(
            TranscriptionJobName=job_name,
            LanguageCode=language,
            Media={'MediaFileUri': f"s3://{AUDIO_BUCKET}/{s3_key}"},
            MediaFormat=audio_format,
            Settings={
                'ShowSpeakerLabels': False,
                'MaxSpeakerLabels': 1,
                'ChannelIdentification': False
            }
        )
        
        # Wait for transcription (with timeout)
        transcript = wait_for_transcription(job_name, timeout=25)
        
        if transcript:
            # Update session
            timestamp = datetime.utcnow().isoformat()
            dynamodb.update_item(
                pk=f'SESSION#{session_id}',
                sk=f'EVENT#{timestamp}',
                updates={
                    'last_user_input': transcript,
                    'last_activity_at': timestamp
                }
            )
            
            metrics.add_metric(name="TranscriptionSuccess", unit=MetricUnit.Count, value=1)
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'transcript': transcript,
                    'confidence': 0.95,
                    'language': language,
                    'session_id': session_id
                })
            }
        else:
            return {
                'statusCode': 408,
                'body': json.dumps({'error': 'Transcription timeout'})
            }
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }
    except Exception as e:
        logger.error(f"Transcription error: {str(e)}")
        metrics.add_metric(name="TranscriptionError", unit=MetricUnit.Count, value=1)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Transcription failed'})
        }


@app.post("/v1/voice/synthesize")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def synthesize_speech():
    """Convert text response to speech."""
    try:
        body = app.current_event.json_body or {}
        
        validate_request(body, ['text'])
        
        text = body['text']
        language = body.get('language', 'hi-IN')
        session_id = body.get('session_id', 'default')
        
        # Select voice based on language
        voice_map = {
            'hi-IN': 'Kajal',
            'en-IN': 'Raveena',
            'en-US': 'Joanna'
        }
        voice_id = voice_map.get(language, 'Kajal')
        
        # Generate speech
        response = polly.synthesize_speech(
            Text=text,
            OutputFormat='ogg_vorbis',
            VoiceId=voice_id,
            Engine='neural',
            LanguageCode=language
        )
        
        # Read and encode audio
        audio_stream = response['AudioStream'].read()
        audio_base64 = base64.b64encode(audio_stream).decode('utf-8')
        
        # Cache in S3 for reuse
        cache_key = f"audio-cache/{language}/{hash(text)}.ogg"
        s3.put_object(
            Bucket=AUDIO_BUCKET,
            Key=cache_key,
            Body=audio_stream,
            ContentType='audio/ogg'
        )
        
        metrics.add_metric(name="SynthesisSuccess", unit=MetricUnit.Count, value=1)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'audio_data': audio_base64,
                'format': 'ogg_vorbis',
                'voice': voice_id,
                'language': language,
                'session_id': session_id
            })
        }
        
    except ValueError as e:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }
    except Exception as e:
        logger.error(f"Synthesis error: {str(e)}")
        metrics.add_metric(name="SynthesisError", unit=MetricUnit.Count, value=1)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Speech synthesis failed'})
        }


@app.get("/v1/sessions/<session_id>")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def get_session(session_id: str):
    """Get session state."""
    try:
        # Query session items
        items = dynamodb.query_by_pk(f'SESSION#{session_id}')
        
        if not items:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Session not found'})
            }
        
        # Get latest session state
        session = items[-1]
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'session_id': session.get('session_id'),
                'status': session.get('status'),
                'language': session.get('language'),
                'conversation_context': session.get('conversation_context'),
                'started_at': session.get('started_at'),
                'last_activity_at': session.get('last_activity_at')
            })
        }
        
    except Exception as e:
        logger.error(f"Error getting session: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to get session'})
        }


@app.delete("/v1/sessions/<session_id>")
@tracer.capture_method
@logger.inject_lambda_context(log_event=True)
def end_session(session_id: str):
    """End a session."""
    try:
        timestamp = datetime.utcnow().isoformat()
        
        # Update session status
        items = dynamodb.query_by_pk(f'SESSION#{session_id}')
        if items:
            latest = items[-1]
            dynamodb.update_item(
                pk=f'SESSION#{session_id}',
                sk=latest['SK'],
                updates={
                    'status': 'COMPLETED',
                    'ended_at': timestamp
                }
            )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'session_id': session_id,
                'status': 'COMPLETED',
                'ended_at': timestamp
            })
        }
        
    except Exception as e:
        logger.error(f"Error ending session: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to end session'})
        }


def wait_for_transcription(job_name: str, timeout: int = 30) -> str:
    """Wait for transcription job to complete."""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        response = transcribe.get_transcription_job(
            TranscriptionJobName=job_name
        )
        
        status = response['TranscriptionJob']['TranscriptionJobStatus']
        
        if status == 'COMPLETED':
            transcript_uri = response['TranscriptionJob']['Transcript']['TranscriptFileUri']
            # Fetch transcript from S3
            import urllib.request
            with urllib.request.urlopen(transcript_uri) as response:
                data = json.loads(response.read().decode())
                return data['results']['transcripts'][0]['transcript']
        
        elif status == 'FAILED':
            raise Exception(f"Transcription failed: {response['TranscriptionJob'].get('FailureReason')}")
        
        time.sleep(1)
    
    return None


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event, context):
    """Main Lambda handler."""
    return app.resolve(event, context)
