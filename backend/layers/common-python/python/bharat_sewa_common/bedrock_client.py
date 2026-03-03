"""
Bedrock Client for Bharat Sewa Assistant
Handles LLM and Embedding interactions
"""

import json
import os
from typing import Dict, List, Any, Optional
import boto3


class BedrockClient:
    """Client for AWS Bedrock services."""
    
    def __init__(self, region: str = 'us-east-1'):
        self.client = boto3.client('bedrock-runtime', region_name=region)
        self.embedding_model = 'amazon.titan-embed-text-v2:0'
        self.text_model = 'anthropic.claude-3-haiku-20240307-v1:0'
        self.fast_model = 'amazon.titan-text-express-v1'
    
    def generate_embedding(self, text: str, dimensions: int = 1024) -> List[float]:
        """
        Generate embedding vector using Titan Embeddings.
        
        Args:
            text: Input text to embed
            dimensions: Embedding dimensions (default 1024)
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            response = self.client.invoke_model(
                modelId=self.embedding_model,
                body=json.dumps({
                    'inputText': text,
                    'dimensions': dimensions,
                    'normalize': True
                })
            )
            result = json.loads(response['body'].read())
            return result['embedding']
        except Exception as e:
            print(f"Embedding generation failed: {str(e)}")
            raise
    
    def generate_response(
        self, 
        prompt: str, 
        max_tokens: int = 1024,
        temperature: float = 0.5,
        system_prompt: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> str:
        """
        Generate text response using Claude 3.
        
        Args:
            prompt: User prompt
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            system_prompt: Optional system prompt
            model_id: Optional model override
            
        Returns:
            Generated text response
        """
        try:
            model = model_id or self.text_model
            messages = [{'role': 'user', 'content': prompt}]
            
            body = {
                'anthropic_version': 'bedrock-2023-05-31',
                'max_tokens': max_tokens,
                'temperature': temperature,
                'messages': messages
            }
            
            if system_prompt:
                body['system'] = system_prompt
            
            response = self.client.invoke_model(
                modelId=model,
                body=json.dumps(body)
            )
            
            result = json.loads(response['body'].read())
            return result['content'][0]['text']
            
        except Exception as e:
            print(f"Response generation failed: {str(e)}")
            raise
    
    def generate_eligibility_explanation(
        self,
        scheme: Dict,
        user_profile: Dict,
        eligibility_result: Dict,
        language: str = 'hi'
    ) -> Dict:
        """
        Generate personalized eligibility explanation.
        
        Args:
            scheme: Scheme details
            user_profile: User profile data
            eligibility_result: Eligibility check result
            language: Response language (hi/en)
            
        Returns:
            Dictionary with explanation components
        """
        system_prompt = """You are a helpful government services assistant for Indian citizens. 
        Provide clear, empathetic explanations in simple language."""
        
        # Format benefits
        benefits_text = "\n".join([
            f"- {b.get('description', 'Benefit')}: {b.get('amount', 'N/A')} {b.get('unit', '')}"
            for b in scheme.get('benefits', [])
        ])
        
        # Format documents
        docs_text = "\n".join([
            f"- {doc}" 
            for doc in scheme.get('application_process', {}).get('documents_required', [])
        ])
        
        prompt = f"""
        SCHEME: {scheme.get('scheme_name', 'Unknown')}
        DESCRIPTION: {scheme.get('description', '')}
        
        USER PROFILE:
        - Age: {user_profile.get('age', 'Unknown')}
        - Occupation: {user_profile.get('occupation', 'Unknown')}
        - Annual Income: ₹{user_profile.get('income_annual', 'Unknown')}
        - Location: {user_profile.get('location', {}).get('state', 'Unknown')}
        - Category: {user_profile.get('caste_category', 'Unknown')}
        
        ELIGIBILITY RESULT:
        - Eligible: {eligibility_result.get('is_eligible', False)}
        - Confidence: {eligibility_result.get('confidence', 0)}
        - Matching Criteria: {', '.join(eligibility_result.get('matching_criteria', []))}
        - Missing Criteria: {', '.join(eligibility_result.get('missing_criteria', []))}
        
        BENEFITS:
        {benefits_text}
        
        REQUIRED DOCUMENTS:
        {docs_text}
        
        TASK: Provide a response in {language} with:
        1. A warm greeting and summary (2 sentences)
        2. Clear eligibility explanation
        3. Benefits they can receive (bullet points)
        4. Required documents (bullet points)
        5. Next steps to apply
        
        RESPONSE FORMAT (JSON):
        {{
            "summary": "Brief summary",
            "explanation": "Detailed explanation paragraph",
            "benefits": ["benefit 1", "benefit 2"],
            "documents": ["doc 1", "doc 2"],
            "next_steps": ["step 1", "step 2"],
            "confidence": 0.95
        }}
        """
        
        response = self.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.3,
            system_prompt=system_prompt
        )
        
        # Parse JSON response
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Return raw text if JSON parsing fails
            return {
                'summary': response[:200],
                'explanation': response,
                'benefits': [],
                'documents': [],
                'next_steps': [],
                'confidence': 0.5
            }
    
    def extract_entities(
        self, 
        text: str, 
        language: str = 'hi',
        entity_types: Optional[List[str]] = None
    ) -> Dict:
        """
        Extract user profile entities from conversation text.
        
        Args:
            text: Input text
            language: Text language
            entity_types: Optional list of entity types to extract
            
        Returns:
            Dictionary of extracted entities
        """
        default_entities = [
            'age', 'occupation', 'income_annual', 'location', 
            'gender', 'caste_category', 'marital_status', 'disability'
        ]
        entities = entity_types or default_entities
        
        prompt = f"""
        Extract user information from the following text in {language}.
        
        TEXT: "{text}"
        
        Extract these fields if present:
        {chr(10).join([f"- {e}" for e in entities])}
        
        Return ONLY a JSON object with extracted fields. Use null for missing fields.
        Example: {{"age": 35, "occupation": "farmer", "income_annual": null}}
        """
        
        response = self.generate_response(
            prompt=prompt,
            max_tokens=500,
            temperature=0.1
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            print(f"Entity extraction failed for text: {text}")
            return {}
    
    def generate_conversation_response(
        self,
        user_input: str,
        conversation_history: List[Dict],
        language: str = 'hi',
        context: Optional[Dict] = None
    ) -> str:
        """
        Generate conversational response with context.
        
        Args:
            user_input: Current user input
            conversation_history: Previous exchanges
            language: Response language
            context: Additional context (e.g., current intent)
            
        Returns:
            Assistant response
        """
        system_prompt = f"""You are Bharat Sewa Assistant, a helpful AI for Indian government services.
        Respond in {language} in a warm, conversational tone. Be concise but helpful.
        Current context: {json.dumps(context) if context else 'None'}"""
        
        # Build message history
        messages = []
        for exchange in conversation_history[-5:]:  # Last 5 exchanges
            messages.append({'role': 'user', 'content': exchange.get('user', '')})
            messages.append({'role': 'assistant', 'content': exchange.get('assistant', '')})
        messages.append({'role': 'user', 'content': user_input})
        
        # Format for Claude API
        prompt = "\n\n".join([
            f"{'Human' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
            for m in messages
        ])
        prompt += "\n\nAssistant:"
        
        return self.generate_response(
            prompt=prompt,
            max_tokens=800,
            temperature=0.7,
            system_prompt=system_prompt
        )
