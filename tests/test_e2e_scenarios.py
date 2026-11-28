
import requests
import time
import csv
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000"

results = []


def run_chat_test(test_id, category, question, expected, tool):
    session_id = f"test_{test_id.lower()}"
    start = time.perf_counter()

    try:
        response = requests.post(
            f"{BASE_URL}/chat",
            json={
                "message": question,
                "session_id": session_id
            },
            timeout=180
        )

        elapsed = round(time.perf_counter() - start, 2)
        response.raise_for_status()

        data = response.json()
        answer = str(data.get("answer", ""))

        if category == "unanswerable":
            passed = (
                "i don't know" in answer.lower()
                or "i don’t know" in answer.lower()
            )
        else:
            passed = expected.lower() in answer.lower()

        status = "PASS" if passed else "FAIL"

        results.append({
            "ID": test_id,
            "Category": category,
            "Question": question,
            "Expected": expected,
            "Actual": answer,
            "Status": status,
            "Response_Time_Seconds": elapsed,
            "Expected_Tool": tool
        })

        print(f"{test_id}: {status} ({elapsed}s)")
        print("Answer:", answer)
        print("-" * 60)

    except Exception as error:
        elapsed = round(time.perf_counter() - start, 2)

        results.append({
            "ID": test_id,
            "Category": category,
            "Question": question,
            "Expected": expected,
            "Actual": str(error),
            "Status": "FAIL",
            "Response_Time_Seconds": elapsed,
            "Expected_Tool": tool
        })

        print(f"{test_id}: FAIL - {error}")
        print("-" * 60)


def run_email_test():
    test_id = "EMAIL-01"
    session_id = "test_email_001"

    start = time.perf_counter()

    try:
        # Create conversation context first.
        context_response = requests.post(
            f"{BASE_URL}/chat",
            json={
                "message": (
                    "I need to request casual leave tomorrow "
                    "due to a personal reason."
                ),
                "session_id": session_id
            },
            timeout=180
        )

        context_response.raise_for_status()

        # Generate the formal email draft.
        response = requests.post(
            f"{BASE_URL}/draft-email",
            json={
                "session_id": session_id,
                "tone": "formal"
            },
            timeout=180
        )

        elapsed = round(time.perf_counter() - start, 2)
        response.raise_for_status()

        data = response.json()

        subject = str(data.get("subject", ""))
        body = str(data.get("body", ""))

        draft_text = f"Subject: {subject}\n\n{body}"

        passed = bool(subject.strip() and body.strip())

        status = "PASS" if passed else "FAIL"

        results.append({
            "ID": test_id,
            "Category": "email",
            "Question": "Draft a formal casual leave request email.",
            "Expected": "A non-empty email subject and body",
            "Actual": draft_text,
            "Status": status,
            "Response_Time_Seconds": elapsed,
            "Expected_Tool": "Email draft LLM"
        })

        print(f"{test_id}: {status} ({elapsed}s)")
        print("Draft:", draft_text)
        print("-" * 60)

    except Exception as error:
        elapsed = round(time.perf_counter() - start, 2)

        results.append({
            "ID": test_id,
            "Category": "email",
            "Question": "Draft a formal casual leave request email.",
            "Expected": "A non-empty email subject and body",
            "Actual": str(error),
            "Status": "FAIL",
            "Response_Time_Seconds": elapsed,
            "Expected_Tool": "Email draft LLM"
        })

        print(f"{test_id}: FAIL - {error}")
        print("-" * 60)


if __name__ == "__main__":
    print("\nSTARTING WEEK 4 DAY 5 END-TO-END TESTS")
    print("=" * 60)

    # 3 document questions
    run_chat_test(
        "DOC-01", "document",
        "How many casual leave days are employees eligible for per year?",
        "12", "RAG retrieval"
    )

    run_chat_test(
        "DOC-02", "document",
        "What is the maximum number of casual leave days allowed in a single application?",
        "5", "RAG retrieval"
    )

    run_chat_test(
        "DOC-03", "document",
        "What are the normal office working hours?",
        "0900 hours", "RAG retrieval"
    )

    # 2 unanswerable questions
    run_chat_test(
        "UN-01", "unanswerable",
        "How many sick leave days are employees eligible for?",
        "I don't know.", "RAG retrieval"
    )

    run_chat_test(
        "UN-02", "unanswerable",
        "What is the company's work-from-home allowance?",
        "I don't know.", "RAG retrieval"
    )

    # 2 CRM questions
    run_chat_test(
        "CRM-01", "CRM",
        "Which plan is customer 3 on?",
        "Standard", "get_customer_details"
    )

    run_chat_test(
        "CRM-02", "CRM",
        "Which city does customer 5 belong to?",
        "Mumbai", "get_customer_details"
    )

    # 2 order questions
    run_chat_test(
        "ORD-01", "order",
        "What is the status of order 1042?",
        "Shipped", "get_order_status"
    )

    run_chat_test(
        "ORD-02", "order",
        "Show all orders for customer 5.",
        "1042", "get_customer_orders"
    )

    # 1 email draft
    run_email_test()

    # Save results to CSV
    filename = "tests/scenario_results.csv"

    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    passed = sum(r["Status"] == "PASS" for r in results)
    failed = len(results) - passed

    print("\nTEST SUMMARY")
    print("=" * 60)
    print(f"Total scenarios: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Results saved to: {filename}")
    print(
        "Completed:",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
