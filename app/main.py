
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from pathlib import Path

from app.services.ingestion import ingest_document, list_documents

app = FastAPI(
    title="Integrated AI Assistant",
    description="Document upload and RAG ingestion API",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Integrated AI Assistant API is running"
    }


@app.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    # Validate file type
    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and DOCX files are supported"
        )

    try:
        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty"
            )

        result = ingest_document(filename, file_bytes)

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document ingestion failed: {str(error)}"
        )

    finally:
        await file.close()


@app.get("/documents")
def get_documents():
    return list_documents()
