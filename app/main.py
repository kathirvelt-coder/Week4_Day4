

from pathlib import Path

import requests
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    ChatRequest,
    ChatResponse,
    EmailDraftRequest,
    EmailDraftResponse
)

from app.services.ingestion import ingest_document, list_documents
from app.services.chat import chat_with_documents
from app.services.email_draft import generate_email_draft


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Integrated AI Assistant",
    description="RAG, CRM, PostgreSQL and Email Draft Assistant",
    version="1.1.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"]
)


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Integrated AI Assistant API is running"
    }


# ==========================================
# DOCUMENT UPLOAD ENDPOINT
# ==========================================

@app.post(
    "/documents",
    status_code=status.HTTP_201_CREATED
)
async def upload_document(file: UploadFile = File(...)):

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=415,
            detail="Only PDF and DOCX files are supported"
        )

    try:
        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        result = ingest_document(
            filename,
            file_bytes
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document ingestion failed: {str(error)}"
        )

    finally:
        await file.close()


# ==========================================
# LIST DOCUMENTS ENDPOINT
# ==========================================

@app.get("/documents")
def get_documents():
    return list_documents()


# ==========================================
# CHAT QUESTION-ANSWERING ENDPOINT
# ==========================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat_endpoint(request: ChatRequest):

    try:
        result = chat_with_documents(
            message=request.message,
            session_id=request.session_id
        )

        return ChatResponse(**result)

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out"
        )

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Make sure Ollama is running."
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Error communicating with Ollama"
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Chat request failed: {str(error)}"
        )


# ==========================================
# EMAIL DRAFT ENDPOINT
# ==========================================

@app.post(
    "/draft-email",
    response_model=EmailDraftResponse
)
def draft_email_endpoint(request: EmailDraftRequest):

    try:
        result = generate_email_draft(
            session_id=request.session_id,
            tone=request.tone
        )

        return EmailDraftResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out"
        )

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Make sure Ollama is running."
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Error communicating with Ollama"
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Email draft generation failed: {str(error)}"
        )
