from pinecone import Pinecone, ServerlessSpec
from config import PINECONE_API_KEY

if not PINECONE_API_KEY:
    raise RuntimeError("Missing PINECONE_API_KEY in .env")

pc = Pinecone(api_key=PINECONE_API_KEY)
index_name = "rag-docs-v2"

indexes = pc.list_indexes()
if hasattr(indexes, "names"):
    existing_names = indexes.names() if callable(indexes.names) else indexes.names
else:
    existing_names = [idx.name for idx in getattr(indexes, "indexes", [])]

if index_name not in existing_names:
    pc.create_index(
        name=index_name,
        dimension=3072,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

index = pc.Index(index_name)
