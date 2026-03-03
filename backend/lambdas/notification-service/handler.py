"""
Notification Service Lambda for Bharat Sewa Assistant
Handles SMS, email, and push notifications
"""

import os
import json
from datetime import datetime
from typing import Dict, Any

import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit

logger = Logger()
tracer = Tracer()
metrics = Metrics()

# AWS Clients
sns = boto3.client('sns')


def send_sms(phone_number: str, message: str) -> Dict:
    """Send SMS notification."""
    try:
        response = sns.publish(
            PhoneNumber=phone_number,
            Message=message,
            MessageAttributes={
                'AWS.SNS.SMS.SenderID': {
                    'DataType': 'String',
                    'StringValue': 'BHARATSEWA'
                },
                'AWS.SNS.SMS.SMSType': {
                    'DataType': 'String',
                    'StringValue': 'Transactional'
                }
            }
        )
        
        metrics.add_metric(name="SMSSent", unit=MetricUnit.Count, value=1)
        
        return {
            'success': True,
            'message_id': response['MessageId']
        }
        
    except Exception as e:
        logger.error(f"Error sending SMS: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def format_eligibility_notification(schemes: list, language: str = 'hi') -> str:
    """Format eligibility results as SMS message."""
    if language == 'hi':
        message = "Bharat Sewa: आपके लिए योजनाएं:\n\n"
        for i, scheme in enumerate(schemes[:3], 1):
            message += f"{i}. {scheme['scheme_name']}\n"
            if scheme.get('is_eligible'):
                message += "   पात्र\n"
        message += "\nअधिक जानकारी के लिए ऐप देखें।"
    else:
        message = "Bharat Sewa: Schemes for you:\n\n"
        for i, scheme in enumerate(schemes[:3], 1):
            message += f"{i}. {scheme['scheme_name']}\n"
            if scheme.get('is_eligible'):
                message += "   Eligible\n"
        message += "\nSee app for more details."
    
    return message


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event, context):
    """Main Lambda handler."""
    
    try:
        # Parse event
        if isinstance(event, str):
            event = json.loads(event)
        
        notification_type = event.get('type')
        recipient = event.get('recipient')
        
        if notification_type == 'sms':
            message = event.get('message')
            if not message and event.get('schemes'):
                message = format_eligibility_notification(
                    event['schemes'],
                    event.get('language', 'hi')
                )
            
            result = send_sms(recipient, message)
            
            return {
                'statusCode': 200 if result['success'] else 500,
                'body': json.dumps(result)
            }
        
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': f'Unsupported notification type: {notification_type}'})
            }
            
    except Exception as e:
        logger.error(f"Error in notification service: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
