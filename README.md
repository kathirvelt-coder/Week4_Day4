# GenAI Customer Support Assistant

A GenAI-powered customer support assistant built using FastAPI, Python, Ollama, Retrieval-Augmented Generation (RAG), ChromaDB, CRM API integration, and PostgreSQL.

The application allows users to:
- Ask questions about uploaded PDF and DOCX documents.
- Retrieve customer information through a CRM API.
- Retrieve order information from PostgreSQL.
- Generate professional email drafts.
- Handle questions when the required information is unavailable.

## 1. Project Purpose

The purpose of this project is to build an AI-powered assistant that combines document retrieval and external tools to answer customer and employee questions.

Instead of relying only on an LLM, the application retrieves information from documents and connected business systems.

## 2. Features

- Document upload and processing (PDF and DOCX).
- Semantic search using Sentence Transformers.
- Vector storage and retrieval using ChromaDB.
- Local LLM integration using Ollama.
- CRM customer information retrieval.
- PostgreSQL order status and customer order retrieval.
- Email draft generation.
- Conversation session memory.
- FastAPI backend.
- Browser-based frontend.

## 3. Architecture

```mermaid
flowchart TD
    U[User] --> UI[Frontend - HTML CSS JavaScript]
    UI --> API[FastAPI Backend]

    API --> CHAT[Chat Service]
    API --> UPLOAD[Document Upload API]
    API --> EMAIL[Email Draft Service]

    UPLOAD --> EMB[Sentence Transformers]
    EMB --> VS[(ChromaDB Vector Store)]

    CHAT --> VS
    CHAT --> CRMTOOL[CRM Tool]
    CRMTOOL --> CRM[Mock CRM FastAPI]
    CRM --> CRMDB[(Customer Data)]

    CHAT --> ORDERTOOL[Order Tool]
    ORDERTOOL --> PG[(PostgreSQL Database)]

    CHAT --> LLM[Ollama - qwen2.5:3b]
    EMAIL --> LLM

    VS --> CHAT
    CRMTOOL --> CHAT
    ORDERTOOL --> CHAT
    LLM --> API
    API --> UI
```

### Architecture Components

| Component | Responsibility |
|---|---|
| Frontend | User interface for chat, document upload and email drafts |
| FastAPI | Backend API and request handling |
| Chat Service | Coordinates RAG and tool execution |
| ChromaDB | Stores document embeddings |
| Sentence Transformers | Generates document and query embeddings |
| CRM Tool | Retrieves customer information |
| Mock CRM API | Provides customer information |
| Order Tool | Retrieves order information |
| PostgreSQL | Stores order records |
| Ollama | Runs the local LLM |

## 4. Technology Stack

- Python 3.13
- FastAPI
- HTML, CSS, JavaScript
- Ollama
- qwen2.5:3b
- ChromaDB
- Sentence Transformers
- PostgreSQL
- SQL
- PyMuPDF
- python-docx
- Requests
- Pytest

## 5. Project Structure

```text
Week4_Day4/
│
├── app/
│   ├── main.py
│   ├── models.py
│   ├── mock_crm.py
│   │
│   └── services/
│       ├── chat.py
│       ├── retrieval.py
│       ├── crm_tool.py
│       ├── order_tool.py
│       └── email_draft.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── tests/
│   ├── test_tools.py
│   ├── test_e2e_scenarios.py
│   └── scenario_results.csv
│
├── data/
├── chroma_db/
├── .env
├── .gitignore
├── requirements.txt
├── TEST_REPORT.md
└── README.md
```

## 6. Prerequisites

Install the following:

1. Python 3.13
2. PostgreSQL
3. Ollama
4. Git
5. Visual Studio Code

Download Ollama from:

https://ollama.com/

## 7. Installation and Setup

### Step 1: Clone the repository

```bash
git clone https://github.com/kathirvelt-coder/Week4_Day4.git
cd Week4_Day4
```

### Step 2: Create a virtual environment

Windows:

```powershell
py -3.13 -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install the PostgreSQL and environment packages if they are not already listed in requirements:

```powershell
pip install psycopg2-binary python-dotenv
```

### Step 4: Configure environment variables

Create a `.env` file in the project root.

Add the following variables with your own PostgreSQL connection details:

```env
ORDER_DB_HOST=localhost
ORDER_DB_PORT=5432
ORDER_DB_NAME=week4_orders
ORDER_DB_USER=your_database_username
ORDER_DB_PASSWORD=your_database_password
```

Never commit `.env` or share its secret values.

### Step 5: Start Ollama

Pull the model:

```powershell
ollama pull qwen2.5:3b
```

Start Ollama if it is not already running:

```powershell
ollama serve
```

The application uses the local Ollama service at:

`http://localhost:11434`

### Step 6: Configure PostgreSQL

Make sure PostgreSQL is running and the configured database and order tables are available.

The application uses the read-only database connection configured in `order_tool.py`.

## 8. How to Run the Application

Open separate terminals from the project root.

### Terminal 1: Start the Mock CRM API

```powershell
python -m uvicorn app.mock_crm:app --host 127.0.0.1 --port 8001
```

CRM API:

`http://127.0.0.1:8001`

### Terminal 2: Start the FastAPI Backend

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API documentation:

`http://127.0.0.1:8000/docs`

### Terminal 3: Start the Frontend

Open `frontend/index.html` using the VS Code Live Server extension.

Frontend URL:

`http://127.0.0.1:5500/Week4_Day4/frontend/index.html`

Make sure Ollama and PostgreSQL are also running.

## 9. Example Questions

### Document Q&A

- How many casual leave days are employees eligible for per year?
- What is the maximum number of casual leave days allowed in one application?
- What are the normal office working hours?

### CRM Questions

- Which plan is customer 3 on?
- Which city does customer 5 belong to?
- What are the details of customer 3?

### Order Questions

- Where is order 1042?
- Show me all orders for customer 5.

### Unanswerable Questions

- What is the sick leave allowance?
- What is the WFH allowance?

The assistant should avoid inventing information when the answer is not available in its knowledge sources.

### Email Drafting

Example:

"Draft a formal email requesting casual leave for tomorrow due to a personal reason."

The application generates an email draft without sending it.

## 10. Testing

### Run unit tests

```powershell
python -m pytest tests/test_tools.py -v
```

### Run end-to-end scenarios

```powershell
python tests/test_e2e_scenarios.py
```

The end-to-end test script records:
- Test scenario
- Pass or fail status
- Response time
- Actual response

Results are saved in:

`tests/scenario_results.csv`

See `TEST_REPORT.md` for the testing summary.

## 11. Security

- Environment variables are stored in `.env`.
- `.env` is excluded using `.gitignore`.
- PostgreSQL queries use parameterized SQL.
- The order tool uses a read-only database connection.
- The assistant should not invent unavailable customer or document information.

## 12. Demo

The five-minute demonstration covers:

1. Document upload and document-based Q&A.
2. CRM or PostgreSQL tool execution.
3. Refusal when information is unavailable.
4. Professional email draft generation.

## 13. Repository

GitHub:

https://github.com/kathirvelt-coder/Week4_Day4

---

**Project:** GenAI Customer Support Assistant
**Focus:** RAG, LLM integration, tool calling, FastAPI, CRM, PostgreSQL and email generation.