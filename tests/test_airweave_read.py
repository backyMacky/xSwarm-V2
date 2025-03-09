import unittest
import os
from unittest.mock import patch, MagicMock
import numpy as np

# Assuming Airweave is imported this way
from airweave import Airweave  # Adjust import based on actual implementation

class TestAirweaveRead(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock credentials for testing
        self.api_key = "test_api_key"
        self.api_url = "https://api.airweave-example.com"
        
        # Create mock Airweave client
        with patch('airweave.Airweave') as mock_airweave:
            self.client = mock_airweave.return_value
            self.airweave = Airweave(api_key=self.api_key, api_url=self.api_url)
    
    def test_read_source_documents(self):
        """Test reading source documents from Airweave."""
        # Mock data
        mock_documents = [
            {"id": "doc1", "content": "Test document 1", "metadata": {"source": "file1.txt"}},
            {"id": "doc2", "content": "Test document 2", "metadata": {"source": "file2.txt"}},
        ]
        
        # Configure mock to return sample documents
        self.client.read_source.return_value = mock_documents
        
        # Call the method being tested
        result = self.airweave.read_source(source_id="test_source")
        
        # Assertions
        self.client.read_source.assert_called_once_with(source_id="test_source")
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["id"], "doc1")
        self.assertEqual(result[1]["content"], "Test document 2")
    
    def test_read_source_with_filters(self):
        """Test reading source documents with filters."""
        # Mock data
        mock_filtered_docs = [{"id": "doc1", "content": "Test document 1"}]
        
        # Configure mock
        self.client.read_source.return_value = mock_filtered_docs
        
        # Call with filters
        filters = {"metadata.type": "article"}
        result = self.airweave.read_source(source_id="test_source", filters=filters)
        
        # Assertions
        self.client.read_source.assert_called_once_with(source_id="test_source", filters=filters)
        self.assertEqual(len(result), 1)
    
    def test_read_source_empty_result(self):
        """Test reading source when no documents match."""
        # Configure mock to return empty list
        self.client.read_source.return_value = []
        
        # Call the method
        result = self.airweave.read_source(source_id="nonexistent_source")
        
        # Assertions
        self.assertEqual(len(result), 0)
        
if __name__ == '__main__':
    unittest.main() 