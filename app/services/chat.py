
import json
import re
import requests

from app.services.retrieval import retrieve_chunks
from app.services.crm_tool import get_customer_details
from app.services.order_tool import (
    get_order_status,
    get_customer_orders
)


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

conversation_memory = {}
MAX_HISTORY_MESSAGES = 5


# --------------------------------------------------
# AVAILABLE AI TOOLS
# --------------------------------------------------

AVAILABLE_TOOLS = [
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
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": (
                "Retrieve the status and shipping details "
                "of a specific order using its order ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The order ID"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer_orders",
            "description": (
                "Retrieve all orders belonging to a customer. "
                "Use this when the user asks for a customer's "
                "order history or list of orders."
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


# --------------------------------------------------
# QUESTION DETECTION
# --------------------------------------------------

def is_crm_question(message: str, history: list) -> bool:
    """Detect customer-specific CRM questions."""

    text = message.lower().strip()

    customer_id_pattern = (
        r"\b(customer|client)\s*(?:id\s*)?#?\s*\d+\b"
    )

    if re.search(customer_id_pattern, text):
        return True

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


def is_order_question(message: str) -> bool:
    """Detect questions related to orders."""

    text = message.lower().strip()

    order_patterns = [
        r"\border\b",
        r"\borders\b",
        r"\bshipment\b",
        r"\bshipping\b",
        r"\bdelivery\b",
        r"\btracking\b",
        r"\bpurchase\b"
    ]

    return any(
        re.search(pattern, text)
        for pattern in order_patterns
    )


# --------------------------------------------------
# TOOL EXECUTION
# --------------------------------------------------

def execute_tool(tool_call: dict) -> str:
    """Execute only approved CRM and PostgreSQL tools."""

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

    if not isinstance(arguments, dict):
        return json.dumps({
            "success": False,
            "error": "Tool arguments must be an object."
        })

    # CRM TOOL
    if function_name == "get_customer_details":

        customer_id = arguments.get("customer_id")

        try:
            if isinstance(customer_id, bool):
                raise ValueError

            customer_id = int(customer_id)

            if customer_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return json.dumps({
                "success": False,
                "error": "Invalid customer ID."
            })

        result = get_customer_details(customer_id)

        return json.dumps(result, default=str)

    # POSTGRESQL: GET ONE ORDER
    if function_name == "get_order_status":

        order_id = arguments.get("order_id")

        try:
            if isinstance(order_id, bool):
                raise ValueError

            order_id = int(order_id)

            if order_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return json.dumps({
                "success": False,
                "error": "Invalid order ID."
            })

        result = get_order_status(order_id)

        return json.dumps(result, default=str)

    # POSTGRESQL: GET CUSTOMER ORDER HISTORY
    if function_name == "get_customer_orders":

        customer_id = arguments.get("customer_id")

        try:
            if isinstance(customer_id, bool):
                raise ValueError

            customer_id = int(customer_id)

            if customer_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return json.dumps({
                "success": False,
                "error": "Invalid customer ID."
            })

        result = get_customer_orders(customer_id)

        return json.dumps(result, default=str)

    # REJECT UNKNOWN TOOLS
    return json.dumps({
        "success": False,
        "error": f"Unknown tool: {function_name}"
    })


# --------------------------------------------------
# FORMAT DATABASE RESULTS DIRECTLY
# --------------------------------------------------

def format_order_status(result: dict) -> str:
    """
    Format one order using database values only.
    The LLM does not generate or modify these details.
    """

    if not isinstance(result, dict):
        return "I couldn't retrieve the order information."

    if result.get("error"):
        return result["error"]

    order_id = result.get("order_id")
    status = result.get("status")

    if order_id is None or status is None:
        return "The database returned incomplete order information."

    answer = (
        f"Order {order_id} is currently {status}."
    )

    order_date = result.get("order_date")
    shipping_date = result.get("shipping_date")
    delivery_date = result.get("delivery_date")

    if order_date:
        answer += f" Order date: {order_date}."

    if shipping_date:
        answer += f" Shipping date: {shipping_date}."
    else:
        answer += " No shipping date is currently recorded."

    if delivery_date:
        answer += f" Delivery date: {delivery_date}."
    else:
        answer += " No delivery date is currently recorded."

    return answer


def format_customer_orders(result, customer_id: int) -> str:
    """Format a customer's order history using database results."""

    if isinstance(result, dict) and result.get("error"):
        return result["error"]

    if not isinstance(result, list):
        return "I couldn't retrieve the customer's order history."

    if not result:
        return f"No orders were found for customer {customer_id}."

    answer = (
        f"Customer {customer_id} has {len(result)} order(s):"
    )

    for order in result:

        order_id = order.get("order_id")
        status = order.get("status")
        order_date = order.get("order_date")
        shipping_date = order.get("shipping_date")
        delivery_date = order.get("delivery_date")

        answer += f"\n\nOrder {order_id}: {status}."

        if order_date:
            answer += f" Order date: {order_date}."

        if shipping_date:
            answer += f" Shipping date: {shipping_date}."
        else:
            answer += " No shipping date is currently recorded."

        if delivery_date:
            answer += f" Delivery date: {delivery_date}."
        else:
            answer += " No delivery date is currently recorded."

    return answer


# --------------------------------------------------
# OLLAMA API
# --------------------------------------------------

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
        payload["tools"] = AVAILABLE_TOOLS

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    response.raise_for_status()

    return response.json()


# --------------------------------------------------
# MAIN CHAT FUNCTION
# --------------------------------------------------

def chat_with_documents(message: str, session_id: str) -> dict:
    """Handle RAG, CRM and PostgreSQL order questions."""

    history = conversation_memory.get(session_id, [])

    crm_question = is_crm_question(message, history)
    order_question = is_order_question(message)

    print("\n--- QUESTION ROUTING ---")

    if order_question:
        print("Selected: POSTGRESQL ORDER DATABASE")

    elif crm_question:
        print("Selected: CRM")

    else:
        print("Selected: RAG DOCUMENT SEARCH")

    # Retrieve document chunks for RAG.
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

    # SYSTEM PROMPT
    system_prompt = """
You are an intelligent company assistant.

You have three capabilities:

1. Answer company policy questions using uploaded documents.
2. Retrieve customer information using the CRM tool.
3. Retrieve order information using PostgreSQL tools.

DOCUMENT QUESTIONS:
- Answer using only the supplied document context.
- Never invent facts, numbers, dates, or policies.
- If the answer is not available in the documents,
  reply exactly: I don't know.
- Do not generate customer or order tool requests as text.

CRM QUESTIONS:
- For customer-specific questions about name, plan,
  email, or city, use get_customer_details.
- Never guess customer information.
- Use actual information returned by the CRM tool.
- If CRM returns an error, explain it clearly.
- Never invent customer details.

ORDER DATABASE QUESTIONS:
- For a specific order's status, shipping, or delivery,
  use get_order_status.
- For a customer's order history, use get_customer_orders.
- Never guess order information.
- Use only information returned by PostgreSQL tools.
- Never generate SQL queries.
- Never execute SQL generated by the LLM.
- If an order is not found, explain that clearly.
- If delivery_date is null, say:
  "No delivery date is currently recorded."
- If shipping_date is null, say:
  "No shipping date is currently recorded."
- Never claim an order is scheduled for delivery unless
  the database explicitly provides a delivery date.
- Never invent delivery dates, shipping dates, or promises.

GENERAL:
- Use conversation history for follow-up questions.
- Choose the correct tool based on the user's question.
- Never invent database or CRM results.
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
    answer = ""

    # Enable tools only for CRM and order questions.
    allow_tools = crm_question or order_question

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

            if order_question:
                answer = (
                    "I couldn't retrieve the order information. "
                    "Please try asking again."
                )

            break

        if not allow_tools:
            answer = "I don't know."
            break

        tool_used = True

        messages.append(assistant_message)

        for tool_call in tool_calls:

            function_name = (
                tool_call.get("function", {}).get("name")
            )

            print("\n--- DEBUG: EXECUTING TOOL ---")

            tool_result = execute_tool(tool_call)

            print("TOOL RESULT:", tool_result)

            # For PostgreSQL order questions, format the
            # actual database result directly. Do not ask
            # the LLM to rewrite or interpret database dates.
            if function_name == "get_order_status":

                try:
                    result_data = json.loads(tool_result)
                    answer = format_order_status(result_data)

                except (json.JSONDecodeError, TypeError):
                    answer = "I couldn't retrieve the order information."

                break

            if function_name == "get_customer_orders":

                try:
                    result_data = json.loads(tool_result)

                    arguments = tool_call.get(
                        "function", {}
                    ).get("arguments", {})

                    if isinstance(arguments, str):
                        arguments = json.loads(arguments)

                    customer_id = int(
                        arguments.get("customer_id")
                    )

                    answer = format_customer_orders(
                        result_data,
                        customer_id
                    )

                except (
                    json.JSONDecodeError,
                    TypeError,
                    ValueError,
                    AttributeError
                ):
                    answer = (
                        "I couldn't retrieve the customer's order history."
                    )

                break

            # CRM tool result goes back to the LLM.
            messages.append({
                "role": "tool",
                "content": tool_result
            })

        # Order results are already formatted from PostgreSQL.
        if order_question:
            break

    else:
        # Final response for CRM tool interaction.
        response_data = call_ollama(
            messages,
            include_tools=False
        )

        answer = response_data["message"]["content"].strip()

    if not answer:
        answer = "I don't know."

    # CRM and PostgreSQL answers should not cite document sources.
    if crm_question or order_question or tool_used:
        sources = []

    # Normalize unsupported document answers.
    if not crm_question and not order_question:
        if answer.lower().startswith("i don't know"):
            answer = "I don't know."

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
