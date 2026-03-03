"""
DynamoDB Client for Bharat Sewa Assistant
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import boto3
from botocore.exceptions import ClientError


class DynamoDBClient:
    def __init__(self, table_name: Optional[str] = None):
        self.dynamodb = boto3.resource('dynamodb')
        self.table_name = table_name or os.environ.get('DYNAMODB_TABLE')
        self.table = self.dynamodb.Table(self.table_name) if self.table_name else None
    
    def get_item(self, pk: str, sk: str) -> Optional[Dict]:
        """Get a single item by PK and SK."""
        try:
            response = self.table.get_item(
                Key={'PK': pk, 'SK': sk}
            )
            return response.get('Item')
        except ClientError as e:
            print(f"Error getting item: {e}")
            return None
    
    def put_item(self, item: Dict) -> bool:
        """Put an item into the table."""
        try:
            self.table.put_item(Item=item)
            return True
        except ClientError as e:
            print(f"Error putting item: {e}")
            return False
    
    def update_item(
        self, 
        pk: str, 
        sk: str, 
        updates: Dict[str, Any],
        condition_expression: Optional[str] = None
    ) -> bool:
        """Update specific attributes of an item."""
        try:
            update_expression = "SET " + ", ".join(
                [f"#{k} = :{k}" for k in updates.keys()]
            )
            expression_attribute_names = {f"#{k}": k for k in updates.keys()}
            expression_attribute_values = {f":{k}": v for k, v in updates.items()}
            
            # Add updated_at timestamp
            update_expression += ", #updated_at = :updated_at"
            expression_attribute_names["#updated_at"] = "updated_at"
            expression_attribute_values[":updated_at"] = datetime.utcnow().isoformat()
            
            kwargs = {
                'Key': {'PK': pk, 'SK': sk},
                'UpdateExpression': update_expression,
                'ExpressionAttributeNames': expression_attribute_names,
                'ExpressionAttributeValues': expression_attribute_values
            }
            
            if condition_expression:
                kwargs['ConditionExpression'] = condition_expression
            
            self.table.update_item(**kwargs)
            return True
        except ClientError as e:
            print(f"Error updating item: {e}")
            return False
    
    def query_by_pk(self, pk: str, limit: int = 100) -> List[Dict]:
        """Query items by partition key."""
        try:
            response = self.table.query(
                KeyConditionExpression='PK = :pk',
                ExpressionAttributeValues={':pk': pk},
                Limit=limit
            )
            return response.get('Items', [])
        except ClientError as e:
            print(f"Error querying items: {e}")
            return []
    
    def query_gsi(
        self, 
        index_name: str, 
        key_condition: str, 
        expression_values: Dict,
        limit: int = 100
    ) -> List[Dict]:
        """Query using a Global Secondary Index."""
        try:
            response = self.table.query(
                IndexName=index_name,
                KeyConditionExpression=key_condition,
                ExpressionAttributeValues=expression_values,
                Limit=limit
            )
            return response.get('Items', [])
        except ClientError as e:
            print(f"Error querying GSI: {e}")
            return []
    
    def delete_item(self, pk: str, sk: str) -> bool:
        """Delete an item by PK and SK."""
        try:
            self.table.delete_item(Key={'PK': pk, 'SK': sk})
            return True
        except ClientError as e:
            print(f"Error deleting item: {e}")
            return False
    
    def batch_write(self, items: List[Dict]) -> bool:
        """Batch write items to the table."""
        try:
            with self.table.batch_writer() as batch:
                for item in items:
                    batch.put_item(Item=item)
            return True
        except ClientError as e:
            print(f"Error batch writing: {e}")
            return False
    
    def increment_counter(self, pk: str, sk: str, attribute: str, increment: int = 1) -> bool:
        """Atomically increment a numeric attribute."""
        try:
            self.table.update_item(
                Key={'PK': pk, 'SK': sk},
                UpdateExpression=f"SET #{attribute} = if_not_exists(#{attribute}, :zero) + :inc",
                ExpressionAttributeNames={f"#{attribute}": attribute},
                ExpressionAttributeValues={
                    ':inc': increment,
                    ':zero': 0
                }
            )
            return True
        except ClientError as e:
            print(f"Error incrementing counter: {e}")
            return False
