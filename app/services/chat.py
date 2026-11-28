
import json
import re
import requests

from app.services.retrieval import retrieve_chunks
from app.services.crm_tool import get_customer_details


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

conversation_memory = {}
MAX_HISTORY_MESSAGES = 5


CRM_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer_details",
            "description": (
                "Retrieve customer information from the CRM. "
                "Use this when the user asks about a specific "
                "customer's name, plan, email, or city."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "integer",
                        "description": "The customer ID"
                    }
                },
                "required": ["customer_id"]
            }
        }
    }
]


def is_crm_question(message: str, history: list) -> bool:
    """
    Detect customer-specific questions.

    CRM tools are enabled only when a customer is identified.
    """

    text = message.lower().strip()

    # Explicit customer or client ID.
    customer_id_pattern = (
        r"\b(customer|client)\s*(?:id\s*)?#?\s*\d+\b"
    )

    if re.search(customer_id_pattern, text):
        return True

    # Follow-up questions referring to a customer discussed earlier.
    follow_up_patterns = [
        r"\btheir\s+(?:name|plan|email|city)\b",
        r"\bwhat\s+about\s+their\b",
        r"\bthat\s+customer\b",
        r"\bthis\s+customer\b",
        r"\bthat\s+client\b",
        r"\bthis\s+client\b"
    ]

    is_follow_up = any(
        re.search(pattern, text)
        for pattern in follow_up_patterns
    )

    if is_follow_up:
        previous_messages = " ".join(
            item.get("content", "")
            for item in history
        ).lower()

        if re.search(customer_id_pattern, previous_messages):
            return True

    return False


def execute_tool(tool_call: dict) -> str:
    """Execute the CRM tool requested by Ollama."""

    function = tool_call.get("function", {})
    function_name = function.get("name")
    arguments = function.get("arguments", {})

    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError:
            return json.dumps({
                "success": False,
                "error": "Invalid tool arguments."
            })

    if function_name == "get_customer_details":

        customer_id = arguments.get("customer_id")

        if customer_id is None:
            return json.dumps({
                "success": False,
                "error": "Customer ID is required."
            })

        try:
            customer_id = int(customer_id)

            if customer_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return json.dumps({
                "success": False,
                "error": "Invalid customer ID."
            })

        result = get_customer_details(customer_id)

        return json.dumps(result)

    return json.dumps({
        "success": False,
        "error": f"Unknown tool: {function_name}"
    })


def call_ollama(messages: list, include_tools: bool = False):
    """Send messages to the local Ollama model."""

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0
        }
    }

    if include_tools:
        payload["tools"] = CRM_TOOLS

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    response.raise_for_status()

    return response.json()


def chat_with_documents(message: str, session_id: str) -> dict:
    """Handle document questions and customer-specific questions."""

    history = conversation_memory.get(session_id, [])

    # Detect whether this is a CRM question.
    crm_question = is_crm_question(message, history)

    print("\n--- QUESTION ROUTING ---")

    if crm_question:
        print("Selected: CRM")
    else:
        print("Selected: RAG DOCUMENT SEARCH")

    # Retrieve relevant document chunks.
    results = retrieve_chunks(message)

    context_parts = []
    sources = []
    seen_sources = set()

    for result in results:

        context_parts.append(
            f"File: {result['file']}\n"
            f"Page: {result['page']}\n"
            f"Content:\n{result['text']}\n"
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

    if not context:
        context = "No relevant document context was found."

    system_prompt = """
You are an intelligent company assistant.

You have two capabilities:
1. Answer company policy questions using uploaded documents.
2. Retrieve customer information using the CRM tool.

DOCUMENT QUESTIONS:
- Answer using only the supplied document context.
- Never invent facts, numbers, dates, or policies.
- If the answer is not available in the documents,
  reply exactly: I don't know.
- Do not generate customer tool requests as text.

CRM QUESTIONS:
- For customer-specific questions, use the CRM tool.
- Never guess customer information.
- Use actual information returned by the CRM tool.
- If CRM returns an error, explain it clearly.
- Never invent customer details.

GENERAL:
- Use conversation history for follow-up questions.
- Answer in clear, complete sentences.
- Keep answers concise.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    messages.extend(history[-MAX_HISTORY_MESSAGES:])

    messages.append({
        "role": "user",
        "content": (
            f"DOCUMENT CONTEXT:\n{context}\n\n"
            f"CURRENT QUESTION:\n{message}\n\n"
            "Answer according to the question type."
        )
    })

    tool_used = False

    # CRM questions can use tools.
    # Document questions cannot use CRM tools.
    allow_tools = crm_question

    for attempt in range(3):

        response_data = call_ollama(
            messages,
            include_tools=allow_tools
        )

        assistant_message = response_data["message"]

        print("\n--- DEBUG: OLLAMA RESPONSE ---")
        print(assistant_message)

        tool_calls = assistant_message.get("tool_calls", [])

        print("\n--- DEBUG: TOOL CALLS ---")
        print(tool_calls)

        if not tool_calls:

            answer = assistant_message.get(
                "content", ""
            ).strip()

            break

        if not allow_tools:
            answer = "I don't know."
            break

        tool_used = True

        messages.append(assistant_message)

        for tool_call in tool_calls:

            print("\n--- DEBUG: EXECUTING TOOL ---")

            tool_result = execute_tool(tool_call)

            print("TOOL RESULT:", tool_result)

            messages.append({
                "role": "tool",
                "content": tool_result
            })

    else:
        response_data = call_ollama(
            messages,
            include_tools=False
        )

        answer = response_data["message"]["content"].strip()

    if not answer:
        answer = "I don't know."

    # CRM answers should not cite document sources.
    if crm_question or tool_used:
        sources = []

   # Normalize unsupported document answers.
    if not crm_question and answer.lower().startswith("i don't know"):
        answer = "I don't know."
    sources = []
    # Save conversation history.
    history.extend([
        {
            "role": "user",
            "content": message
        },
        {
            "role": "assistant",
            "content": answer
        }
    ])

    conversation_memory[session_id] = (
        history[-MAX_HISTORY_MESSAGES:]
    )

    return {
        "answer": answer,
        "sources": sources
    }
