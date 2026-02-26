# Financial Document Analyzer (CrewAI) — Fixed & Working

AI-powered financial document analyzer built with **CrewAI** + **FastAPI**.

## What this repo does
- Upload a PDF (financial report, earnings update, etc.)
- Extract text from the PDF
- Run a CrewAI agent to produce a **structured JSON analysis** answering your query

> Note: This provides **educational analysis**, not personalized financial advice.

## Setup

### 1) Create & activate a virtualenv (recommended)
```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies
```bash
python -m pip install -r requirements.txt
```

### 3) Choose a mode: **offline (no cost)** or **online (real LLM)**

#### A. Offline mode (no API key, for local testing)
This mode does **not** call OpenAI (or any other provider).  
You still get a valid JSON response, but the analysis is a deterministic placeholder.

PowerShell:
```powershell
$env:LLM_OFFLINE_MODE = "true"
```

#### B. Online mode (real LLM, requires quota)
If you want real model-generated analysis, configure an LLM:
- Default model: `LLM_MODEL=gpt-4o-mini`
- Requires a valid `OPENAI_API_KEY` with quota.

PowerShell:
```powershell
$env:OPENAI_API_KEY = "YOUR_KEY"
$env:LLM_MODEL = "gpt-4o-mini"
$env:LLM_OFFLINE_MODE = "false"
```

## Run the API
```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Health check:
- `GET /` → `{"message":"Financial Document Analyzer API is running"}`

## API Documentation

### `POST /analyze`
**Form fields**
- **file** (required): PDF file
- **query** (optional): question/instructions (defaults to a general analysis prompt)

**Response**
```json
{
  "status": "success",
  "query": "...",
  "analysis": {
    "document_summary": "...",
    "key_metrics": {},
    "risks": [],
    "opportunities": [],
    "answer": "...",
    "limitations": "..."
  },
  "raw": "...",
  "file_processed": "your.pdf",
  "analysis_id": "...",
  "offline_mode": true
}
```

### `GET /results`
List recent analysis runs (metadata only).

### `GET /results/{analysis_id}`
Fetch a stored analysis result (including the JSON analysis + raw output).

Example call (Python):
```python
import requests
from pathlib import Path

pdf = Path("data/TSLA-Q2-2025-Update.pdf")
files = {"file": (pdf.name, pdf.open("rb"), "application/pdf")}
data = {"query": "Summarize revenue, margins, and key risks."}

r = requests.post("http://127.0.0.1:8000/analyze", files=files, data=data)
print(r.status_code)
payload = r.json()
print(payload)
analysis_id = payload.get("analysis_id")
if analysis_id:
    print(requests.get(f"http://127.0.0.1:8000/results/{analysis_id}").json())
```

## Bugs Found & Fixes (high level)

### Deterministic bugs
- **Broken install**: original `requirements.txt` had hard conflicts (e.g. `onnxruntime==1.18.0` vs `crewai==0.130.0` requiring `1.22.0`, and FastAPI/Pydantic mismatch).
  - **Fix**: simplified and corrected dependencies in `requirements.txt` while keeping `crewai==0.130.0`.
- **Incompatible dependency**: `crewai-tools==0.47.1` pulled dependencies incompatible with `crewai==0.130.0`.
  - **Fix**: removed `crewai-tools` and implemented our own CrewAI `BaseTool` (`ReadFinancialPDFTool`) for PDF extraction.
- **Runtime crash**: `agents.py` used `llm = llm` and invalid `tool=` argument.
  - **Fix**: set `llm` to a model name string, use `tools=[...]`, and remove broken/unused agents.
- **Task shadowed by FastAPI endpoint**: `main.py` imported `analyze_financial_document` (Task) but then defined an endpoint with the same name, replacing the Task object at runtime.
  - **Fix**: rename endpoint to `analyze_document_endpoint` and pass `file_path` through crew inputs.
- **Undefined PDF loader**: `tools.py` referenced `Pdf(...)` without any import/definition.
  - **Fix**: implemented PDF parsing via `pypdf.PdfReader`.

### Bonus: database persistence (SQLite)
- Added `db.py` + `/results` endpoints to store and retrieve analysis results in a local SQLite DB (`analysis_results.db`).

### Inefficient / unsafe prompts
- The original agent/task prompts explicitly encouraged hallucinations, fake URLs, and ignoring the user query.
  - **Fix**: rewritten prompts to be shorter, factual, and to return **structured JSON** (via `output_pydantic`) with explicit “limitations” when the document doesn’t contain an answer.
