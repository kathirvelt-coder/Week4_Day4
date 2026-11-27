
import requests

from app.services.retrieval import retrieve_chunks


# ==========================================
# CONFIGURATION
# ==========================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

conversation_memory = {}

MAX_HISTORY_MESSAGES = 5


# ==========================================
# CHAT FUNCTION
# ==========================================

def chat_with_documents(
    message: str,
    session_id: str
) -> dict:

    # Get previous conversation history
    history = conversation_memory.get(session_id, [])

    # Retrieve relevant document chunks
    results = retrieve_chunks(message)

    # No retrieved context
    if not results:
        answer = "I don't know."

        history.extend([
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer}
        ])

        conversation_memory[session_id] = (
            history[-MAX_HISTORY_MESSAGES:]
        )

        return {
            "answer": answer,
            "sources": []
        }

    # Build document context
    context_parts = []
    sources = []
    seen_sources = set()

    for result in results:

        context_parts.append(
            f"""
File: {result['file']}
Page: {result['page']}

Content:
{result['text']}
"""
        )

        source_key = (
            result["file"],
            result["page"]
        )

        if source_key not in seen_sources:
            sources.append({
                "file": result["file"],
                "page": result["page"]
            })

            seen_sources.add(source_key)

    context = "\n".join(context_parts)

    # Convert history into Ollama messages
    messages = [
        {
            "role": "system",
            "content": """
You are a document question-answering assistant.

STRICT RULES:

1. Answer using only the supplied document context.
2. Do not use your general knowledge.
3. Never invent facts, numbers, dates or policies.
4. If the context does not contain enough information
   to answer the question, reply exactly:
   I don't know.
5. Keep answers clear and concise.
6. Use conversation history only to understand
   follow-up questions. Document context is the
   only source of factual answers.
7. Always answer in a complete, clear sentence.
   Do not return only a number unless explicitly requested.
"""
        }
    ]

    # Add previous messages
    messages.extend(history[-MAX_HISTORY_MESSAGES:])

    # Add current question and retrieved context
    messages.append({
        "role": "user",
        "content": f"""
Document context:

{context}

Current question:

{message}

Answer using only the document context.
"""
    })

    # Call Ollama
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0
            }
        },
        timeout=300
    )

    response.raise_for_status()

    response_data = response.json()

    answer = response_data["message"]["content"].strip()

    # If the model says it doesn't know,
    # do not return misleading sources.
    if answer.lower().strip(". ") == "i don't know":
        sources = []

    # Save conversation history
    history.extend([
        {"role": "user", "content": message},
        {"role": "assistant", "content": answer}
    ])

    conversation_memory[session_id] = (
        history[-MAX_HISTORY_MESSAGES:]
    )

    return {
        "answer": answer,
        "sources": sources
    }
