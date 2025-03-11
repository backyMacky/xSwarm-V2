import unittest
from unittest.mock import patch, MagicMock
import numpy as np

# Assuming Airweave is imported this way
from airweave import Airweave  # Adjust import based on actual implementation

class TestAirweaveSearch(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock credentials for testing
        self.api_key = "test_api_key"
        self.api_url = "https://api.airweave-example.com"
        
        # Create mock Airweave client
        with patch('airweave.Airweave') as mock_airweave:
            self.client = mock_airweave.return_value
            self.airweave = Airweave(api_key=self.api_key, api_url=self.api_url)
    
    def test_vector_search_by_text(self):
        """Test searching by text query."""
        # Mock search results
        mock_results = [
            {"id": "doc1", "content": "Relevant document 1", "score": 0.92},
            {"id": "doc2", "content": "Relevant document 2", "score": 0.85},
        ]
        
        # Configure mock
        self.client.search.return_value = mock_results
        
        # Perform search
        results = self.airweave.search(
            collection_name="test_collection",
            query_text="sample query",
            top_k=2
        )
        
        # Assertions
        self.client.search.assert_called_once()
        self.assertEqual(len(results), 2)
        self.assertGreater(results[0]["score"], results[1]["score"])
    
    def test_vector_search_by_embedding(self):
        """Test searching by vector embedding."""
        # Mock embedding and results
        mock_embedding = np.random.rand(384).tolist()  # Assuming 384-dim embeddings
        mock_results = [
            {"id": "doc1", "content": "Relevant document 1", "score": 0.92},
        ]
        
        # Configure mock
        self.client.search.return_value = mock_results
        
        # Perform search
        results = self.airweave.search(
            collection_name="test_collection",
            query_vector=mock_embedding,
            top_k=1
        )
        
        # Assertions
        self.client.search.assert_called_once()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "doc1")
    
    def test_search_with_filters(self):
        """Test searching with metadata filters."""
        # Mock results
        mock_results = [
            {"id": "doc3", "content": "Filtered document", "score": 0.88, 
             "metadata": {"category": "technology"}}
        ]
        
        # Configure mock
        self.client.search.return_value = mock_results
        
        # Search filters
        filters = {"metadata.category": "technology"}
        
        # Perform search with filters
        results = self.airweave.search(
            collection_name="test_collection",
            query_text="tech query",
            filters=filters,
            top_k=5
        )
        
        # Assertions
        self.client.search.assert_called_once()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["metadata"]["category"], "technology")

if __name__ == '__main__':
    unittest.main() 