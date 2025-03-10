from core import *
import logging
logger = logging.getLogger(__name__)

class OpenAIAssistant:
    """Handles interaction with OpenAI Assistant"""

    def __init__(self, config: Config):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.assistant_id = config.ASSISTANT_ID
        self.logger = logging.getLogger(__name__)

    def get_expert_advice(self, query: str, max_tokens: int = None) -> str:
        """
        Get advice from the OpenAI Assistant
        
        Args:
            query (str): The query to send to the assistant
            max_tokens (int, optional): Maximum tokens to generate in the response
        
        Returns:
            str: The assistant's response
        """
        try:
            # Create a thread
            thread = self.client.beta.threads.create()

            # Add message to the thread
            message = self.client.beta.threads.messages.create(
                thread_id=thread.id,
                role="user",
                content=query
            )

            # Create run parameters
            run_params = {
                "thread_id": thread.id,
                "assistant_id": self.assistant_id
            }
            
            # The current OpenAI API doesn't support max_tokens for assistant runs
            # If max_tokens was included, we'll log a warning but not include it
            if max_tokens is not None:
                logging.warning("max_tokens parameter is not supported by the OpenAI Assistant API and will be ignored")

            # Create and run the assistant
            run = self.client.beta.threads.runs.create(**run_params)

            # Wait for the run to complete
            while run.status in ["queued", "in_progress"]:
                run = self.client.beta.threads.runs.retrieve(
                    thread_id=thread.id,
                    run_id=run.id
                )

            # Retrieve the assistant's response
            messages = self.client.beta.threads.messages.list(thread_id=thread.id)
            for msg in messages.data:
                if msg.role == 'assistant':
                    return msg.content

            return "No response from assistant."

        except Exception as e:
            logging.error(f"Error getting expert advice: {str(e)}")
            return f"Error consulting expert: {str(e)}"

    def get_embeddings(self, text: str) -> List[float]:
        """Get embeddings for the given text using OpenAI's embedding API."""
        try:
            response = self.client.Embedding.create(
                input=text,
                model="text-embedding-3-large"  # Example model
            )
            embeddings = response['data'][0]['embedding']
            return embeddings
        except Exception as e:
            logging.error(f"Error getting embeddings: {str(e)}")
            return []

    def get_file_url(self, file_id: str) -> Optional[str]:
        """
        Retrieves the URL of a file given its file_id.

        Args:
            file_id (str): The ID of the file to retrieve.

        Returns:
            Optional[str]: The URL of the file if found, else None.
        """
        try:
            # Assuming OpenAI API has an endpoint to retrieve file info
            # Replace with the actual endpoint and parameters as per OpenAI's API documentation
            response = requests.get(
                f"https://api.openai.com/v1/files/{file_id}",
                headers={
                    "Authorization": f"Bearer {self.client.api_key}"
                },
                timeout=10
            )
            response.raise_for_status()
            file_info = response.json()
            # Assuming the file URL is available under 'url'
            return file_info.get('url', None)
        except Exception as e:
            logging.error(f"Error retrieving file URL for {file_id}: {str(e)}")
            return None
