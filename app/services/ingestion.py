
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
# PDF EXTRACTION WITH PAGE NUMBERS
# ==========================================

def extract_pdf_pages(file_bytes: bytes) -> list[tuple[int, str]]:
    """Extract text separately from each PDF page."""

    pages = []

    with pymupdf.open(
        stream=file_bytes,
        filetype="pdf"
    ) as pdf:

        for page_number, page in enumerate(pdf, start=1):
            page_text = page.get_text().strip()

            if page_text:
                pages.append((page_number, page_text))

    return pages


# ==========================================
# WORD EXTRACTION
# ==========================================

def extract_docx_text(file_bytes: bytes) -> str:
    """Extract text from a Word document."""

    word_document = Document(BytesIO(file_bytes))

    paragraphs = []

    for paragraph in word_document.paragraphs:
        if paragraph.text.strip():
            paragraphs.append(paragraph.text)

    return "\n".join(paragraphs)


# ==========================================
# DOCUMENT INGESTION
# ==========================================

def ingest_document(
    filename: str,
    file_bytes: bytes
) -> dict:
    """
    Extract, chunk, embed and store a document.
    Each chunk stores its source filename and page number.
    """

    extension = Path(filename).suffix.lower()

    document_chunks = []
    chunk_page_numbers = []

    # PDF: preserve actual page numbers
    if extension == ".pdf":

        pages = extract_pdf_pages(file_bytes)

        for page_number, page_text in pages:

            page_chunks = split_into_chunks(page_text)

            for chunk in page_chunks:
                document_chunks.append(chunk)
                chunk_page_numbers.append(page_number)

    # DOCX: page number is unknown
    elif extension == ".docx":

        extracted_text = extract_docx_text(file_bytes)

        document_chunks = split_into_chunks(extracted_text)

        # -1 means page number is unavailable
        chunk_page_numbers = [
            -1 for _ in document_chunks
        ]

    else:
        raise ValueError(
            "Only PDF and DOCX files are supported"
        )

    if not document_chunks:
        raise ValueError(
            "No readable text found in the document"
        )

    # Generate unique document ID
    document_id = str(uuid.uuid4())

    # Generate embeddings
    embeddings = embedding_model.encode(
        document_chunks
    ).tolist()

    # Generate unique chunk IDs
    chunk_ids = [
        f"{document_id}_{index}"
        for index in range(len(document_chunks))
    ]

    # Prepare metadata
    metadatas = []

    for index, chunk in enumerate(document_chunks):

        metadatas.append({
            "document_id": document_id,
            "filename": filename,
            "chunk_index": index,
            "page_number": chunk_page_numbers[index]
        })

    # Store in ChromaDB
    collection.add(
        ids=chunk_ids,
        documents=document_chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(
        f"Document stored: {filename}, "
        f"Chunks: {len(document_chunks)}"
    )

    return {
        "id": document_id,
        "chunks": len(document_chunks)
    }


# ==========================================
# LIST UPLOADED DOCUMENTS
# ==========================================

def list_documents() -> list[dict]:
    """Retrieve unique documents from persistent ChromaDB."""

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
