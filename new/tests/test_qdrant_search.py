import unittest
from unittest.mock import patch, MagicMock
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct, ScoredPoint, SearchRequest

class TestQdrantSearch(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a mock Qdrant client
        with patch('qdrant_client.QdrantClient') as mock_qdrant:
            self.client = mock_qdrant.return_value
            self.qdrant = QdrantClient(url="http://localhost:6333")
            
        self.collection_name = "test_collection"
        
    def test_create_collection(self):
        """Test creating a collection in Qdrant."""
        # Configure mock
        self.client.create_collection.return_value = None
        
        # Call the function to create a collection
        result = self.qdrant.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=1024,
                distance=Distance.COSINE,
            ),
        )
        
        # Assertions
        self.client.create_collection.assert_called_once()
        # The create_collection method typically doesn't return anything
        self.assertIsNone(result)
        
    def test_upsert_points(self):
        """Test upserting points to Qdrant."""
        # Sample data
        test_points = [
            PointStruct(
                id=1,
                vector=np.random.rand(1024).tolist(),
                payload={"text": "Sample document 1"}
            ),
            PointStruct(
                id=2,
                vector=np.random.rand(1024).tolist(),
                payload={"text": "Sample document 2"}
            )
        ]
        
        # Configure mock
        self.client.upsert.return_value = None
        
        # Call the function
        result = self.qdrant.upsert(
            collection_name=self.collection_name,
            points=test_points
        )
        
        # Assertions
        self.client.upsert.assert_called_once()
        
    def test_search_points(self):
        """Test searching for points in Qdrant."""
        # Mock search results
        mock_results = [
            ScoredPoint(id=1, score=0.95, payload={"text": "Sample document 1"}),
            ScoredPoint(id=2, score=0.82, payload={"text": "Sample document 2"})
        ]
        
        # Configure mock
        self.client.search.return_value = mock_results
        
        # Query vector
        query_vector = np.random.rand(1024).tolist()
        
        # Call the search function
        results = self.qdrant.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            limit=2
        )
        
        # Assertions
        self.client.search.assert_called_once()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].id, 1)
        self.assertEqual(results[1].id, 2)
        self.assertGreater(results[0].score, results[1].score)
        
    def test_search_with_filter(self):
        """Test searching with filters in Qdrant."""
        # Mock search results
        mock_results = [
            ScoredPoint(id=1, score=0.95, payload={"text": "Sample document 1", "category": "tech"})
        ]
        
        # Configure mock
        self.client.search.return_value = mock_results
        
        # Query vector and filter
        query_vector = np.random.rand(1024).tolist()
        filter_condition = {"must": [{"key": "category", "match": {"value": "tech"}}]}
        
        # Call the search function with filter
        results = self.qdrant.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=filter_condition,
            limit=5
        )
        
        # Assertions
        self.client.search.assert_called_once()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].payload["category"], "tech")

if __name__ == '__main__':
    unittest.main() 