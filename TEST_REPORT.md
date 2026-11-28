# Week 4 Day 5 – Testing Report

## 1. Overview

**Project:** GenAI Application Development  
**Testing date:** 29 November 2026  
**Total end-to-end scenarios:** 10  
**Passed:** 10  
**Failed:** 0  
**Unit tests passed:** 7

## 2. End-to-End Scenario Results

| Test ID | Scenario | Tool / Component | Response Time | Result |
|---|---|---|---:|---|
| DOC-01 | Casual leave eligibility | RAG | 32.68s | PASS |
| DOC-02 | Maximum casual leave per application | RAG | 11.37s | PASS |
| DOC-03 | Office working hours | RAG | 15.78s | PASS |
| UN-01 | Unavailable sick leave information | RAG / Abstention | 11.80s | PASS |
| UN-02 | Unavailable WFH allowance information | RAG / Abstention | 16.44s | PASS |
| CRM-01 | Customer 3 plan | CRM API | 0.08s | PASS |
| CRM-02 | Customer 5 city | CRM API | 0.01s | PASS |
| ORD-01 | Order 1042 status | PostgreSQL | 19.63s | PASS |
| ORD-02 | Orders belonging to customer 5 | PostgreSQL | 7.20s | PASS |
| EMAIL-01 | Casual leave email draft | Ollama LLM | 45.40s | PASS |

**Final result: 10/10 scenarios passed (100%).**

## 3. Unit Testing

Unit tests were implemented in `tests/test_tools.py` using pytest and mocked responses.

| Test | Description | Result |
|---|---|---|
| 1 | CRM customer success | PASS |
| 2 | CRM customer not found | PASS |
| 3 | Order status success | PASS |
| 4 | Order not found | PASS |
| 5 | Customer orders success | PASS |
| 6 | Invalid order ID | PASS |
| 7 | Invalid customer ID | PASS |

Command executed:

`python -m pytest tests/test_tools.py -v`

**Result: 7 passed.**

## 4. Issues Identified and Fixed

### Issue 1: Invalid JSON in email generation
- Ollama occasionally generated JSON containing unescaped control characters.
- Updated JSON parsing to use `json.loads(content, strict=False)`.
- Verified email generation successfully.

### Issue 2: Unreliable CRM tool selection
- The LLM sometimes failed to call the CRM tool.
- Added deterministic CRM execution using the customer ID and requested fields.
- Verified customer plan and city queries.

### Issue 3: CRM and order routing conflict
- Customer order questions were incorrectly handled as CRM detail questions.
- Updated the CRM execution condition to exclude order questions.
- Verified that customer 5's four orders are returned correctly.

### Issue 4: Invented calendar date in email draft
- The LLM generated a calendar date even though the user only supplied "tomorrow".
- Added Python validation and cleanup to remove unsupported calendar dates.
- Verified that the email preserves "tomorrow" without inventing a date.

## 5. Secrets Hygiene

Security checks performed:

- `.env` is included in `.gitignore`.
- `git check-ignore .env` confirmed that `.env` is ignored.
- `git ls-files .env` returned no output.
- `git status --short` did not show `.env`.

**Result:** Environment secrets are excluded from Git tracking.

## 6. Conclusion

All 10 end-to-end scenarios passed successfully. All 7 unit tests passed.

The CRM integration, PostgreSQL order integration, document retrieval, unanswerable-question handling, and email drafting functionality were tested.

The identified issues were fixed and verified through subsequent testing.

**Week 4 Day 5 Task 1: Completed.**