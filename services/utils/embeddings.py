"""
Embeddings Utility

This module provides functions to generate embeddings from text using various models.
"""

import os
import logging
from typing import List, Optional, Union
import numpy as np

logger = logging.getLogger(__name__)

# Try to import OpenAI for embeddings
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Try to import numpy for vector operations
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

def get_embedding(text: str, model: str = "text-embedding-ada-002") -> List[float]:
    """
    Get text embedding using the specified model.
    
    Args:
        text: Text to embed
        model: Name of embedding model to use
        
    Returns:
        List[float]: Embedding vector
    """
    if not text:
        logger.warning("Empty text provided for embedding, returning zero vector")
        return [0.0] * 1536  # Default dimension for OpenAI embeddings
    
    # Check if OpenAI API key is available
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        logger.warning("No OpenAI API key found, returning random embedding")
        if NUMPY_AVAILABLE:
            # Generate a random embedding for testing/development
            return list(np.random.normal(0, 0.1, 1536))
        else:
            # Fallback if numpy is not available
            import random
            return [random.uniform(-0.1, 0.1) for _ in range(1536)]
    
    # Use OpenAI to generate embeddings
    if OPENAI_AVAILABLE:
        try:
            client = OpenAI(api_key=api_key)
            
            response = client.embeddings.create(
                input=text,
                model=model
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating OpenAI embedding: {str(e)}")
            # Fallback to random embedding
            if NUMPY_AVAILABLE:
                return list(np.random.normal(0, 0.1, 1536))
            else:
                import random
                return [random.uniform(-0.1, 0.1) for _ in range(1536)]
    else:
        logger.warning("OpenAI package not available, returning random embedding")
        if NUMPY_AVAILABLE:
            return list(np.random.normal(0, 0.1, 1536))
        else:
            import random
            return [random.uniform(-0.1, 0.1) for _ in range(1536)]

def cosine_similarity(a: List[float], b: List[float]) -> float:
    """
    Calculate cosine similarity between two vectors.
    
    Args:
        a: First vector
        b: Second vector
        
    Returns:
        float: Cosine similarity score (1 = identical, 0 = unrelated, -1 = opposite)
    """
    if not NUMPY_AVAILABLE:
        logger.error("Numpy is required for cosine similarity calculation")
        return 0.0
        
    a_np = np.array(a)
    b_np = np.array(b)
    
    dot_product = np.dot(a_np, b_np)
    norm_a = np.linalg.norm(a_np)
    norm_b = np.linalg.norm(b_np)
    
    if norm_a == 0 or norm_b == 0:
        return 0.0
        
    return dot_product / (norm_a * norm_b) 