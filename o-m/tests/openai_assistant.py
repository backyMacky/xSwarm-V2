import os
from openai import OpenAI

def test_assistant_retrieval():
    # Ensure your .env values are loaded, or set these variables manually
    api_key = os.getenv("OPENAI_API_KEY", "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")
    assistant_id = os.getenv("ASSISTANT_ID", "asst_Ddy4MHsNpjhngt401g79Ozd8")
    
    # Initialize the OpenAI client using the official SDK
    try:
        client = OpenAI(api_key=api_key)
        # Retrieve the assistant info using the beta endpoint
        assistant_info = client.beta.assistants.retrieve(assistant_id=assistant_id)
        print("Assistant retrieved successfully:")
        print(assistant_info)
    except Exception as e:
        print("Error retrieving assistant info:")
        print(e)

if __name__ == "__main__":
    test_assistant_retrieval()