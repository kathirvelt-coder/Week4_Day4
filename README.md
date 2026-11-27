# Week 4 Day 4 – Integrated AI Assistant

A document-based AI assistant built using FastAPI, Retrieval-Augmented Generation (RAG), ChromaDB, Sentence Transformers, and Ollama.

## Features

### Task 1 – Document Upload and Ingestion
- Upload PDF and DOCX documents.
- Extract text from uploaded files.
- Split extracted text into chunks.
- Generate embeddings using `all-MiniLM-L6-v2`.
- Store document chunks and metadata in ChromaDB.
- List uploaded documents.
- Reject unsupported file formats.

### Task 2 – RAG Chat API
- Ask questions about uploaded documents.
- Retrieve relevant document chunks using semantic search.
- Generate answers using the local Ollama LLM (`qwen2.5:3b`).
- Return source filenames and PDF page numbers.
- Maintain the last five conversation messages per session.
- Return `I don't know.` when the retrieved context does not support an answer.

## Technology Stack

- Python
- FastAPI
- Uvicorn
- ChromaDB
- Sentence Transformers
- Ollama – qwen2.5:3b
- PyMuPDF
- python-docx
- Requests
- Pydantic

## Project Structure

```text
Week4_Day4/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   └── services/
│       ├── __init__.py
│       ├── ingestion.py
│       ├── retrieval.py
│       └── chat.py
├── data/
├── requirements.txt
├── README.md
└── .gitignore
```

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Make sure Ollama is installed and running, with the model downloaded:

```bash
ollama pull qwen2.5:3b
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

Open Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

### 1. Upload Document

`POST /documents`

Accepts PDF and DOCX files and stores their extracted chunks and embeddings.

### 2. List Documents

`GET /documents`

Returns the uploaded documents and their metadata.

### 3. Chat with Documents

`POST /chat`

Request example:

```json
{
  "message": "How many casual leave days are employees eligible for?",
  "session_id": "session_001"
}
```

Response example:

```json
{
  "answer": "Employees are eligible for 12 casual leave days per year.",
  "sources": [
    {
      "file": "hr_policy.pdf",
      "page": 21
    }
  ]
}
```

## Testing

The following scenarios were tested through Swagger:

1. Casual leave question – correct document-based answer.
2. Follow-up question – conversation memory successfully used.
3. Unsupported question – returned `I don't know.` with an empty sources list.

## Storage

- ChromaDB uses persistent local storage.
- Uploaded document chunks include filename and page metadata.
- Conversation history is maintained in application memory per session.

## Branch

`feature/assistant`