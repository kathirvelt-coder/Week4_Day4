import json
import re

from pydantic import ValidationError

from app.models import EmailDraftResponse
from app.services.chat import conversation_memory, call_ollama


def generate_email_draft(
    session_id: str,
    tone: str = "formal"
) -> dict:

    # Get conversation history
    history = conversation_memory.get(session_id, [])

    if not history:
        raise ValueError(
            "No conversation history found for this session."
        )

    # Keep only actual conversation messages
    conversation = [
        {
            "role": item["role"],
            "content": item["content"]
        }
        for item in history
        if item.get("role") in ["user", "assistant"]
    ]

    if not conversation:
        raise ValueError(
            "No valid conversation messages found."
        )

    # Email drafting instructions
    system_prompt = f"""
You are a professional email drafting assistant.

Create a polite email based only on the conversation provided.

Email tone: {tone}

Requirements:
1. Generate a clear and relevant subject.
2. Write a complete email body.
3. Include the recipient's name only if it is available.
4. Summarize the important conversation points.
5. Include next steps only when supported by the conversation.
6. Never invent names, dates, promises, or facts.
7. If the conversation says "tomorrow", "today",
   or another relative date, preserve that exact wording.
8. Never convert relative dates into calendar dates.
9. Never assume the current date or use an example date.
10. If a specific date is not provided, do not add one.
11. Do not send the email.
12. Return ONLY valid JSON in this exact format:

{{
    "subject": "Email subject",
    "body": "Complete email body"
}}
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": json.dumps(conversation)
        }
    ]

    # Generate draft
    response_data = call_ollama(
        messages,
        include_tools=False
    )

    content = response_data["message"]["content"].strip()

    # Parse JSON and validate the response
    try:
        if content.startswith("```"):
            content = content.replace("```json", "")
            content = content.replace("```", "").strip()

        draft_data = json.loads(content, strict=False)

        # Collect text from the user's messages only
        user_text = " ".join(
            item["content"]
            for item in conversation
            if item["role"] == "user"
        )

        # Check whether the user supplied a relative date
        has_relative_date = re.search(
            r"\b(today|tomorrow|yesterday)\b",
            user_text,
            re.IGNORECASE
        )

        # Check whether the user supplied an explicit date
        has_explicit_date = re.search(
            r"\b(?:January|February|March|April|May|June|"
            r"July|August|September|October|November|December)"
            r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
            r"|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
            user_text,
            re.IGNORECASE
        )

        # Remove unsupported calendar dates from the draft
        if has_relative_date and not has_explicit_date:

            for field in ["subject", "body"]:

                draft_data[field] = re.sub(
                    r",?\s*\b(?:January|February|March|April|May|June|"
                    r"July|August|September|October|November|December)"
                    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?\b",
                    "",
                    draft_data[field],
                    flags=re.IGNORECASE
                )

                draft_data[field] = re.sub(
                    r",?\s*\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
                    "",
                    draft_data[field]
                )

        # Validate response using Pydantic
        validated_draft = EmailDraftResponse(**draft_data)

        return validated_draft.model_dump()

    except (json.JSONDecodeError, ValidationError, KeyError, TypeError) as error:
        raise ValueError(
            f"Could not generate a valid email draft: {error}"
        )
