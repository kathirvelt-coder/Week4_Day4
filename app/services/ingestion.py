
import uuid
from pathlib import Path
from io import BytesIO

import pymupdf
from docx import Document
import chromadb
from sentence_transformers import SentenceTransformer


# ==========================================
# CONFIGURATION
# ==========================================

CHROMA_PATH = "./chroma_db"
COLLECTION_NAME = "uploaded_documents"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


# ==========================================
# INITIALIZE EMBEDDING MODEL
# ==========================================

print("Loading embedding model...")

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


# ==========================================
# INITIALIZE CHROMADB
# ==========================================

chroma_client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = chroma_client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


# ==========================================
# PDF TEXT EXTRACTION
# ==========================================

def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from a PDF document."""

    text_parts = []

    with pymupdf.open(
        stream=file_bytes,
        filetype="pdf"
    ) as pdf:

        for page in pdf:
            page_text = page.get_text()

            if page_text.strip():
                text_parts.append(page_text)

    return "\n".join(text_parts)


# ==========================================
# WORD TEXT EXTRACTION
# ==========================================

def extract_docx_text(file_bytes: bytes) -> str:
    """Extract text from a Word document."""

    word_document = Document(
        BytesIO(file_bytes)
    )

    paragraphs = []

    for paragraph in word_document.paragraphs:

        if paragraph.text.strip():
            paragraphs.append(paragraph.text)

    return "\n".join(paragraphs)


# ==========================================
# TEXT CHUNKING
# ==========================================

def split_into_chunks(text: str) -> list[str]:
    """Split text into overlapping chunks."""

    text = text.strip()

    if not text:
        return []

    chunks = []

    start = 0

    while start < len(text):

        end = start + CHUNK_SIZE

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


# ==========================================
# DOCUMENT INGESTION
# ==========================================

def ingest_document(
    filename: str,
    file_bytes: bytes
) -> dict:
    """
    Extract, chunk, embed and store a document.
    """

    extension = Path(filename).suffix.lower()

    # Extract text based on file type
    if extension == ".pdf":

        extracted_text = extract_pdf_text(file_bytes)

    elif extension == ".docx":

        extracted_text = extract_docx_text(file_bytes)

    else:

        raise ValueError(
            "Only PDF and DOCX files are supported"
        )

    # Split text into chunks
    chunks = split_into_chunks(extracted_text)

    if not chunks:

        raise ValueError(
            "No readable text found in the document"
        )

    # Generate unique document ID
    document_id = str(uuid.uuid4())

    # Generate embeddings
    embeddings = embedding_model.encode(
        chunks
    ).tolist()

    # Generate unique chunk IDs
    chunk_ids = [
        f"{document_id}_{index}"
        for index in range(len(chunks))
    ]

    # Prepare metadata
    metadatas = [
        {
            "document_id": document_id,
            "filename": filename,
            "chunk_index": index
        }
        for index in range(len(chunks))
    ]

    # Store in ChromaDB
    collection.add(
        ids=chunk_ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(
        f"Document stored: {filename}, "
        f"Chunks: {len(chunks)}"
    )

    return {
        "id": document_id,
        "chunks": len(chunks)
    }


# ==========================================
# LIST UPLOADED DOCUMENTS
# ==========================================

def list_documents() -> list[dict]:
    """
    Retrieve unique uploaded documents
    directly from persistent ChromaDB storage.
    """

    stored_data = collection.get(
        include=["metadatas"]
    )

    unique_documents = {}

    for metadata in stored_data["metadatas"]:

        if metadata:

            document_id = metadata.get("document_id")
            filename = metadata.get("filename")

            if document_id and filename:

                unique_documents[document_id] = {
                    "id": document_id,
                    "name": filename
                }

    return list(unique_documents.values())
