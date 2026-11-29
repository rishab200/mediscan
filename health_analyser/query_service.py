from embedding import get_embedding
from pinecone_db import index

def retrieve_context(query: str, top_k: int = 3, doc_id: str = None):
    query_embedding = get_embedding(query)
    if not query_embedding:
        return ""

    query_filter = {"doc_id": {"$eq": doc_id}} if doc_id else None

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter=query_filter,
    )

    contexts = [match.metadata["text"] for match in results.matches if "text" in match.metadata]
    return "\n\n".join(contexts)
