
from app.services.ingestion import (
    collection,
    embedding_model
)


# ==========================================
# RETRIEVAL CONFIGURATION
# ==========================================

TOP_K = 2

# With cosine distance, smaller means more similar.
# This is a starting threshold; we'll tune it during testing.
MAX_DISTANCE = 0.65


# ==========================================
# RETRIEVE RELEVANT DOCUMENT CHUNKS
# ==========================================

def retrieve_chunks(question: str) -> list[dict]:
    """
    Search ChromaDB for relevant chunks.

    Returns chunk text, filename, page number
    and similarity distance.
    """

    # Convert question into an embedding
    question_embedding = embedding_model.encode(
        [question]
    ).tolist()

    # Search ChromaDB
    results = collection.query(
        query_embeddings=question_embedding,
        n_results=TOP_K,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_chunks = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for text, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):

        # Ignore results that are not sufficiently relevant
        if distance > MAX_DISTANCE:
            continue

        page_number = metadata.get("page_number", -1)

        retrieved_chunks.append({
            "text": text,
            "file": metadata.get("filename", "Unknown"),
            "page": page_number if page_number > 0 else None,
            "distance": distance
        })

    return retrieved_chunks
