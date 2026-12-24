
import chromadb
from chromadb.utils import embedding_functions

from app.rag.loader import load_school_pdfs
from app.rag.chunker import chunk_documents


CHROMA_PATH = "vectorstore"
COLLECTION_NAME = "st_johns_school"


def get_collection():
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    embedding_function = (
        embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function
    )

    return collection


def build_vector_database():
    documents = load_school_pdfs()

    if not documents:
        print("No PDF documents available.")
        return

    chunks = chunk_documents(documents)

    if not chunks:
        print("No text chunks generated.")
        return

    collection = get_collection()

    # Remove old records so rebuilding does not create duplicates.
    existing = collection.get()

    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    ids = [f"chunk_{index}" for index in range(len(chunks))]

    texts = [chunk["content"] for chunk in chunks]

    metadatas = [
        {
            "source": chunk["source"],
            "page": chunk["page"]
        }
        for chunk in chunks
    ]

    collection.add(
        ids=ids,
        documents=texts,
        metadatas=metadatas
    )

    print(f"Successfully stored {len(chunks)} chunks in ChromaDB!")


if __name__ == "__main__":
    build_vector_database()
