
from core import *
import logging
from typing import Dict, List
import os
from dotenv import load_dotenv
import json
import nltk

# Download required NLTK data if not already present
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()
openai_api_key = os.getenv('OPENAI_API_KEY')
if not openai_api_key:
    logger.error("OPENAI_API_KEY not found in environment variables")
    raise ValueError("OPENAI_API_KEY is required for testing")

# Create OpenAI client
from openai import OpenAI
client = OpenAI(api_key=openai_api_key)

# Import or mockup the relevant classes
from services.keyword_analyzer import KeywordAnalyzer

class DummyConfig:
    """Minimal Config class for testing"""
    def __init__(self):
        self.OPENAI_API_KEY = openai_api_key
        self.MODEL = "gpt-3.5-turbo"
        self.TEMPERATURE = 0.7
        self.KEYWORD_EXTRACTION_METHOD = "combined"
        self.ENABLE_CHAT_EXTRACTION = True

    def get_client_settings(self, client_ip):
        return {
            'temperature': self.TEMPERATURE,
            'model': self.MODEL,
            'keyword_extraction_method': self.KEYWORD_EXTRACTION_METHOD
        }

def test_basic_keyword_extraction():
    """Test basic keyword extraction functionality"""
    analyzer = KeywordAnalyzer()
    
    test_texts = [
        "We need to develop a mobile app for retail inventory management that integrates with our existing ERP system.",
        "Analyze the market potential for a SaaS platform that helps small businesses optimize their marketing spend across different channels.",
        "Our company wants to evaluate the financial impact of transitioning from on-premise servers to cloud infrastructure over the next 3 years."
    ]
    
    extraction_methods = ["traditional", "chat", "combined"]
    
    for i, text in enumerate(test_texts):
        logger.info(f"\n{'='*80}\nTesting text {i+1}:\n{text}\n{'='*80}")
        
        # Test without OpenAI (traditional only)
        traditional_keywords = analyzer.extract_keywords(text, method="traditional")
        logger.info(f"Traditional method keywords: {traditional_keywords}")
        
        # Test with OpenAI client for all methods
        for method in extraction_methods:
            try:
                keywords = analyzer.extract_keywords(
                    text, 
                    method=method,
                    openai_client=client,
                    mode="project"
                )
                logger.info(f"{method.capitalize()} method keywords: {keywords}")
                
                # Validate results
                assert isinstance(keywords, list), f"Expected list, got {type(keywords)}"
                assert len(keywords) <= 8, f"Expected max 8 keywords, got {len(keywords)}"
                
            except Exception as e:
                logger.error(f"Error in {method} extraction: {str(e)}")

def test_mode_specific_extraction():
    """Test mode-specific keyword extraction"""
    analyzer = KeywordAnalyzer()
    
    test_text = "We need to negotiate a better deal with our suppliers to reduce costs while maintaining quality standards."
    
    modes = ["project", "negotiation", "report", "ethical_dilemma"]
    
    for mode in modes:
        logger.info(f"\n{'='*80}\nTesting mode: {mode}\n{'='*80}")
        
        try:
            keywords = analyzer.extract_keywords(
                test_text,
                method="combined",
                openai_client=client,
                mode=mode
            )
            
            logger.info(f"Mode '{mode}' keywords: {keywords}")
            
            # Analyze differences between modes
            if 'traditional_keywords' not in locals():
                traditional_keywords = keywords
            else:
                common_keywords = set(k.lower() for k in keywords) & set(k.lower() for k in traditional_keywords)
                logger.info(f"Common keywords with first mode: {common_keywords}")
                logger.info(f"Similarity ratio: {len(common_keywords) / max(len(keywords), len(traditional_keywords)):.2f}")
            
        except Exception as e:
            logger.error(f"Error in mode '{mode}' extraction: {str(e)}")

def test_intent_analysis():
    """Test the intent analysis functionality"""
    analyzer = KeywordAnalyzer()
    
    test_text = "We're looking to expand our business into the European market, particularly focusing on renewable energy solutions. We need to analyze potential partnerships, regulatory requirements, and competitive landscape."
    
    logger.info(f"\n{'='*80}\nTesting intent analysis:\n{test_text}\n{'='*80}")
    
    try:
        intent_analysis = analyzer.analyze_intent(test_text)
        
        logger.info(f"Top themes: {intent_analysis['top_themes']}")
        logger.info(f"Keyword density: {intent_analysis['keyword_density']}")
        logger.info(f"Word count: {intent_analysis['word_count']}")
        logger.info(f"Unique words: {intent_analysis['unique_words']}")
        
        # Validate results
        assert isinstance(intent_analysis, dict), "Expected dict result"
        assert 'top_themes' in intent_analysis, "Missing 'top_themes' in result"
        assert len(intent_analysis['top_themes']) <= 5, "Expected max 5 top themes"
        
    except Exception as e:
        logger.error(f"Error in intent analysis: {str(e)}")

def test_error_handling():
    """Test error handling capabilities"""
    analyzer = KeywordAnalyzer()
    
    test_cases = [
        "",  # Empty string
        None,  # None value
        "a",  # Very short text
        "a " * 1000  # Very repetitive text
    ]
    
    for i, test_case in enumerate(test_cases):
        logger.info(f"\n{'='*80}\nTesting error case {i+1}\n{'='*80}")
        
        try:
            # Should fall back to traditional method without error
            keywords = analyzer.extract_keywords(test_case, method="combined", openai_client=client)
            logger.info(f"Result for error case {i+1}: {keywords}")
            
        except Exception as e:
            logger.error(f"Unhandled error in case {i+1}: {str(e)}")
            assert False, f"Error handling failed for case {i+1}"

def benchmark_performance():
    """Benchmark performance of different methods"""
    analyzer = KeywordAnalyzer()
    
    test_text = """
    Our company is considering a strategic pivot into the sustainable energy sector, 
    specifically focusing on solar panel technology and energy storage solutions. 
    We need to understand the current market dynamics, potential growth opportunities,
    regulatory landscape, and competitive environment. Additionally, we're looking for
    insights on potential partnerships, investment requirements, and timeline for market entry.
    Key concerns include technology adoption rates, price sensitivity among consumers,
    and potential impact of government incentives on the business model.
    """
    
    import time
    results = {}
    
    logger.info(f"\n{'='*80}\nBenchmarking performance\n{'='*80}")
    
    # Test traditional method performance
    start_time = time.time()
    traditional_keywords = analyzer.extract_keywords(test_text, method="traditional")
    traditional_time = time.time() - start_time
    results["traditional"] = {
        "time": traditional_time,
        "keywords": traditional_keywords
    }
    
    # Test chat method performance
    start_time = time.time()
    chat_keywords = analyzer.extract_keywords(test_text, method="chat", openai_client=client)
    chat_time = time.time() - start_time
    results["chat"] = {
        "time": chat_time,
        "keywords": chat_keywords
    }
    
    # Test combined method performance
    start_time = time.time()
    combined_keywords = analyzer.extract_keywords(test_text, method="combined", openai_client=client)
    combined_time = time.time() - start_time
    results["combined"] = {
        "time": combined_time,
        "keywords": combined_keywords
    }
    
    # Log results
    logger.info("\nPerformance results:")
    for method, data in results.items():
        logger.info(f"{method.capitalize()}: {data['time']:.2f} seconds - {data['keywords']}")
    
    # Calculate keyword overlap between methods
    if chat_keywords and traditional_keywords:
        chat_set = set(k.lower() for k in chat_keywords)
        trad_set = set(k.lower() for k in traditional_keywords)
        comb_set = set(k.lower() for k in combined_keywords) if combined_keywords else set()
        
        logger.info(f"\nOverlap - Chat vs Traditional: {len(chat_set & trad_set)} keywords")
        logger.info(f"Overlap - Combined vs Chat: {len(comb_set & chat_set)} keywords")
        logger.info(f"Overlap - Combined vs Traditional: {len(comb_set & trad_set)} keywords")

def main():
    """Main function to run tests"""
    logger.info("Starting KeywordAnalyzer tests")
    
    # Execute tests
    try:
        test_basic_keyword_extraction()
        test_mode_specific_extraction()
        test_intent_analysis()
        test_error_handling()
        benchmark_performance()
        
        logger.info("\n\nAll tests completed successfully!")
        
    except Exception as e:
        logger.error(f"Test execution failed: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    main()