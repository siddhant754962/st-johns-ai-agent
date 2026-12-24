
from app.rag.vector_store import get_collection

# Lower distance means a better match.
# This is a provisional threshold based on our test results.
MAX_DISTANCE = 0.65


def retrieve_relevant_documents(question: str, top_k: int = 3):
    collection = get_collection()

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[question],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    retrieved_documents = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for document, metadata, distance in zip(
        documents, metadatas, distances
    ):
        distance = float(distance)

        # Reject weak or irrelevant matches.
        if distance > MAX_DISTANCE:
            continue

        retrieved_documents.append({
            "content": document,
            "source": metadata["source"],
            "page": metadata["page"],
            "distance": distance
        })

    return retrieved_documents
