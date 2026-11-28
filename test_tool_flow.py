
import json
from app.services.chat import call_ollama, execute_tool, CRM_TOOLS

messages = [
    {
        "role": "system",
        "content": (
            "You are a CRM assistant. "
            "For customer-specific questions, you MUST call "
            "get_customer_details. Never guess."
        )
    },
    {
        "role": "user",
        "content": "Which plan is customer 3 on?"
    }
]

print("\nSTEP 1: Asking Ollama to select a tool")

response = call_ollama(messages)
assistant_message = response["message"]

print("Ollama response:")
print(assistant_message)

tool_calls = assistant_message.get("tool_calls", [])

if not tool_calls:
    print("\nERROR: Ollama did not select a tool.")
else:
    messages.append(assistant_message)

    print("\nSTEP 2: Executing CRM tool")

    for tool_call in tool_calls:
        result = execute_tool(tool_call)
        print("CRM result:", result)

        messages.append({
            "role": "tool",
            "content": result
        })

    print("\nSTEP 3: Sending CRM result back to Ollama")

    final_response = call_ollama(messages, include_tools=False)

    print("\nFINAL ANSWER:")
    print(final_response["message"]["content"])
