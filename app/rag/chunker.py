
def chunk_documents(documents, chunk_size=1000, chunk_overlap=200):
    chunks = []

    for document in documents:
        text = document["content"]

        start = 0

        while start < len(text):
            end = start + chunk_size

            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append({
                    "content": chunk_text,
                    "source": document["source"],
                    "page": document["page"]
                })

            start += chunk_size - chunk_overlap

    return chunks
