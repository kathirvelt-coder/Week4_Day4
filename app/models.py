
from pydantic import BaseModel, Field


# ==========================================
# CHAT REQUEST MODEL
# ==========================================

class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        description="User's question"
    )

    session_id: str = Field(
        ...,
        min_length=1,
        description="Unique conversation session ID"
    )


# ==========================================
# SOURCE MODEL
# ==========================================

class Source(BaseModel):
    file: str
    page: int | None = None


# ==========================================
# CHAT RESPONSE MODEL
# ==========================================

class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = Field(
        default_factory=list
    )
