import uuid
from embedding import get_embedding
from pinecone_db import index

def store_document(chunks: list, doc_id: str = None):
    if not doc_id:
        doc_id = str(uuid.uuid4())
    
    vectors = []
    for i, chunk in enumerate(chunks):
        embedding = get_embedding(chunk)
        if embedding:
            vectors.append({
                "id": f"{doc_id}_{i}",
                "values": embedding,
                "metadata": {
                    "text": chunk,
                    "doc_id": doc_id,
                    "chunk_index": i
                }
            })
    
    if not vectors:
        return None

    index.upsert(vectors=vectors)
    return doc_id
