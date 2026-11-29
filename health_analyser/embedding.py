from fastembed import TextEmbedding

# Local 384-dimensional embeddings remove the Google embedding dependency.
embedding_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")

def get_embedding(text: str):
    try:
        return list(next(embedding_model.embed([text])))
    except Exception as e:
        print(f"Embedding error: {e}")
        return None
