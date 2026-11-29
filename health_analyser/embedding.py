from google import genai
from config import GOOGLE_API_KEY

client = genai.Client(api_key=GOOGLE_API_KEY) if GOOGLE_API_KEY else None

def get_embedding(text: str):
    if not client:
        return None
    
    try:
        result = client.models.embed_content(
            model="models/gemini-embedding-2",
            contents=text
        )
        return result.embeddings[0].values
    except Exception as e:
        print(f"Embedding error: {e}")
        return None
