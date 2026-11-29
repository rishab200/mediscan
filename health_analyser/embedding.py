from fastembed import TextEmbedding

# Local 384-dimensional embeddings remove the Google embedding dependency.
embedding_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")

def get_embedding(text: str):
    try:
        # FastEmbed returns numpy.float32 values; Pinecone's JSON encoder
        # requires native Python floats.
        return [float(value) for value in next(embedding_model.embed([text]))]
    except Exception as e:
        print(f"Embedding error: {e}")
        return None
