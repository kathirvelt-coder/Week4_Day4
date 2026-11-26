# Week 4 Day 4 - Integrated AI Assistant

## Task 1: Document Upload and Ingestion API

A FastAPI application that accepts PDF and DOCX documents, extracts text, splits it into chunks, generates embeddings, and stores them in ChromaDB.

### Features
- `POST /documents` – Upload PDF and DOCX files.
- Extract text using PyMuPDF and python-docx.
- Split extracted text into overlapping chunks.
- Generate embeddings using Sentence Transformers.
- Store document chunks and metadata in ChromaDB.
- `GET /documents` – List uploaded documents.
- Reject unsupported file formats with HTTP 415.

### Technologies
- Python
- FastAPI
- ChromaDB
- Sentence Transformers
- PyMuPDF
- python-docx

### Run the application

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

### Git branch
`feature/assistant`