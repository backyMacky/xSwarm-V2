"""
Embeddings Utility

This module provides functions to generate and compare embeddings from text.  Embeddings are numerical 
representations of text that capture semantic meaning.  This allows for comparison of text 
based on meaning rather than just lexical similarity.

Key Functions:

- `get_embedding`: Generates an embedding for a given text using OpenAI's API.  Handles cases where 
  the API key is missing or the OpenAI library is unavailable by returning a random embedding.
- `cosine_similarity`: Calculates the cosine similarity between two embedding vectors. This measures 
  the semantic similarity between the texts they represent.

Dependencies:

- OpenAI Python library (optional): Used for generating high-quality embeddings.
- NumPy (optional): Used for efficient vector operations and for generating random embeddings 
  when OpenAI is not available.

Business Logic:

The primary business logic revolves around enabling semantic comparison of text. This is crucial for tasks like:

1.  **Document Similarity:** Finding documents with similar meanings, even if they don't share the same keywords.
2.  **Clustering:** Grouping similar pieces of text together based on their underlying meaning.
3.  **Search:** Improving search relevance by matching queries to documents based on semantic meaning.
4. **Recommendation Systems**: Identifying content with similar semantic meaning.

Ontology:

- **Embedding:** A numerical vector representing the semantic meaning of a piece of text.
- **Cosine Similarity:** A metric for measuring the similarity between two vectors, ranging from -1 (opposite) to 1 (identical), with 0 indicating orthogonality (no similarity).
- **Semantic Similarity:** The degree to which two pieces of text have the same meaning.
- **Vector Space:** The multi-dimensional space in which embeddings are located. Texts with similar meanings are located closer together in this space.
- **OpenAI API:** An external service providing access to pre-trained language models for generating embeddings.
- **Fallback Mechanism:** The use of random embeddings when the OpenAI API is unavailable, allowing the system to continue functioning (albeit with reduced accuracy).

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
    Get text embedding using the specified OpenAI model.  If the OpenAI API key is not
    found or the OpenAI library is unavailable, a random embedding is generated as a fallback.

    Args:
        text: The text string to be embedded.  Empty strings are handled gracefully.
        model: The name of the OpenAI embedding model to use. Defaults to "text-embedding-ada-002".

    Returns:
        List[float]: The embedding vector.  Returns a zero vector if the input text is empty.
                     Returns a random vector if the OpenAI API key is not set or if there's an error
                     during embedding generation. The dimension of the returned vector is 1536,
                     which is the default for the "text-embedding-ada-002" model.

    Raises:
        None

    Business Logic:
        This function provides a robust way to generate text embeddings, which are essential for
        various downstream tasks like semantic search, document clustering, and similarity analysis.
        The fallback mechanism ensures that the system continues to function even without access
        to the OpenAI API, albeit with reduced accuracy.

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
    Calculate cosine similarity between two vectors.  Requires NumPy.

    Args:
        a: The first embedding vector (list of floats).
        b: The second embedding vector (list of floats).

    Returns:
        float: The cosine similarity score.  Ranges from -1 (opposite) to 1 (identical),
               with 0 indicating orthogonality (no similarity). Returns 0.0 if either
               input vector has a magnitude of 0.

    Raises:
        None

    Business Logic:
        Cosine similarity is used to determine the semantic similarity between two pieces of text
        represented by their embedding vectors.  A higher cosine similarity score indicates
        a greater degree of similarity. This is a core component for semantic search and
        document comparison.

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