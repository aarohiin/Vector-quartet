"""
OpenSearch Client for Bharat Sewa Assistant
Handles vector search for scheme matching
"""

import os
from typing import Dict, List, Any, Optional
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth


class OpenSearchClient:
    """Client for OpenSearch vector search."""
    
    def __init__(self, host: Optional[str] = None, index_name: str = 'scheme-embeddings'):
        self.host = host or os.environ.get('OPENSEARCH_HOST')
        self.index_name = index_name
        self.region = os.environ.get('AWS_REGION', 'us-east-1')
        self.client = self._create_client()
    
    def _create_client(self) -> OpenSearch:
        """Create OpenSearch client with AWS authentication."""
        credentials = boto3.Session().get_credentials()
        aws_auth = AWS4Auth(
            credentials.access_key,
            credentials.secret_key,
            self.region,
            'es',
            session_token=credentials.token
        )
        
        return OpenSearch(
            hosts=[{'host': self.host, 'port': 443}],
            http_auth=aws_auth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection
        )
    
    def create_index(self, dimensions: int = 1024) -> bool:
        """
        Create the scheme embeddings index with k-NN support.
        
        Args:
            dimensions: Vector dimensions
            
        Returns:
            True if successful
        """
        mapping = {
            "settings": {
                "index": {
                    "knn": True,
                    "knn.space_type": "cosinesimil"
                }
            },
            "mappings": {
                "properties": {
                    "scheme_id": {"type": "keyword"},
                    "scheme_name": {"type": "text"},
                    "scheme_name_hi": {"type": "text"},
                    "description": {"type": "text"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": dimensions,
                        "method": {
                            "name": "hnsw",
                            "space_type": "cosinesimil",
                            "engine": "nmslib"
                        }
                    },
                    "metadata": {
                        "properties": {
                            "ministry": {"type": "keyword"},
                            "tags": {"type": "keyword"},
                            "target_demographics": {"type": "keyword"},
                            "state_eligible": {"type": "keyword"}
                        }
                    }
                }
            }
        }
        
        try:
            if not self.client.indices.exists(index=self.index_name):
                self.client.indices.create(
                    index=self.index_name,
                    body=mapping
                )
                print(f"Created index: {self.index_name}")
            return True
        except Exception as e:
            print(f"Error creating index: {e}")
            return False
    
    def index_scheme(self, scheme: Dict, embedding: List[float]) -> bool:
        """
        Index a scheme with its embedding.
        
        Args:
            scheme: Scheme document
            embedding: Vector embedding
            
        Returns:
            True if successful
        """
        doc = {
            "scheme_id": scheme.get('scheme_id'),
            "scheme_name": scheme.get('scheme_name'),
            "scheme_name_hi": scheme.get('scheme_name_hi'),
            "description": scheme.get('description'),
            "embedding": embedding,
            "metadata": {
                "ministry": scheme.get('ministry'),
                "tags": scheme.get('tags', []),
                "target_demographics": scheme.get('target_demographics', []),
                "state_eligible": scheme.get('geographic_coverage', [])
            }
        }
        
        try:
            self.client.index(
                index=self.index_name,
                id=scheme.get('scheme_id'),
                body=doc
            )
            return True
        except Exception as e:
            print(f"Error indexing scheme: {e}")
            return False
    
    def knn_search(
        self, 
        vector: List[float], 
        k: int = 20,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Perform k-NN search for similar schemes.
        
        Args:
            vector: Query vector
            k: Number of results
            filters: Optional metadata filters
            
        Returns:
            List of matching schemes
        """
        query = {
            "size": k,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": vector,
                        "k": k
                    }
                }
            }
        }
        
        # Add filters if provided
        if filters:
            filter_clauses = []
            for key, value in filters.items():
                if isinstance(value, list):
                    filter_clauses.append({"terms": {f"metadata.{key}": value}})
                else:
                    filter_clauses.append({"term": {f"metadata.{key}": value}})
            
            query["query"] = {
                "bool": {
                    "must": [
                        {"knn": {"embedding": {"vector": vector, "k": k}}}
                    ],
                    "filter": filter_clauses
                }
            }
        
        try:
            response = self.client.search(
                index=self.index_name,
                body=query
            )
            
            hits = response.get('hits', {}).get('hits', [])
            return [
                {
                    'scheme_id': hit['_source'].get('scheme_id'),
                    'scheme_name': hit['_source'].get('scheme_name'),
                    'scheme_name_hi': hit['_source'].get('scheme_name_hi'),
                    'description': hit['_source'].get('description'),
                    'metadata': hit['_source'].get('metadata'),
                    'score': hit['_score']
                }
                for hit in hits
            ]
        except Exception as e:
            print(f"Error in k-NN search: {e}")
            return []
    
    def search_by_text(
        self, 
        query_text: str, 
        size: int = 20
    ) -> List[Dict]:
        """
        Perform text search on schemes.
        
        Args:
            query_text: Search query
            size: Number of results
            
        Returns:
            List of matching schemes
        """
        query = {
            "size": size,
            "query": {
                "multi_match": {
                    "query": query_text,
                    "fields": ["scheme_name^3", "scheme_name_hi^3", "description"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            }
        }
        
        try:
            response = self.client.search(
                index=self.index_name,
                body=query
            )
            
            hits = response.get('hits', {}).get('hits', [])
            return [
                {
                    'scheme_id': hit['_source'].get('scheme_id'),
                    'scheme_name': hit['_source'].get('scheme_name'),
                    'scheme_name_hi': hit['_source'].get('scheme_name_hi'),
                    'description': hit['_source'].get('description'),
                    'metadata': hit['_source'].get('metadata'),
                    'score': hit['_score']
                }
                for hit in hits
            ]
        except Exception as e:
            print(f"Error in text search: {e}")
            return []
    
    def delete_scheme(self, scheme_id: str) -> bool:
        """
        Delete a scheme from the index.
        
        Args:
            scheme_id: Scheme ID to delete
            
        Returns:
            True if successful
        """
        try:
            self.client.delete(
                index=self.index_name,
                id=scheme_id
            )
            return True
        except Exception as e:
            print(f"Error deleting scheme: {e}")
            return False
    
    def get_stats(self) -> Dict:
        """Get index statistics."""
        try:
            return self.client.indices.stats(index=self.index_name)
        except Exception as e:
            print(f"Error getting stats: {e}")
            return {}
