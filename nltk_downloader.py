import nltk

# Download required NLTK datasets
try:
    nltk.download('punkt')
    nltk.download('stopwords')
    print("NLTK datasets downloaded successfully")
except Exception as e:
    print(f"Error downloading NLTK datasets: {str(e)}")