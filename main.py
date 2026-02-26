from fastapi import FastAPI, File, UploadFile, Form, HTTPException
import os
import uuid
import asyncio

from crewai import Crew, Process
from agents import financial_analyst
from task import FinancialAnalysisResult, analyze_financial_document
from db import get_analysis, init_db, list_analyses, save_analysis

app = FastAPI(title="Financial Document Analyzer")


def _offline_mode_enabled() -> bool:
    return os.getenv("LLM_OFFLINE_MODE", "false").lower() in ("1", "true", "yes")


@app.on_event("startup")
def _startup() -> None:
    init_db()


def run_crew(query: str, file_path: str = "data/TSLA-Q2-2025-Update.pdf"):
    """Run the CrewAI pipeline in online mode (requires a valid LLM provider)."""
    # Only enforce API key when not explicitly running in offline mode.
    if not _offline_mode_enabled():
        model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        if model.startswith("gpt") and not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError(
                "Missing OPENAI_API_KEY. Set it in your environment "
                "(or change LLM_MODEL to a provider you configured)."
            )

    financial_crew = Crew(
        agents=[financial_analyst],
        tasks=[analyze_financial_document],
        process=Process.sequential,
    )

    result = financial_crew.kickoff({"query": query, "file_path": file_path})
    return result


def _run_offline_analysis(query: str, file_path: str) -> tuple[dict, str]:
    """
    Deterministic, zero-cost fallback used when LLM_OFFLINE_MODE is enabled.
    It does NOT call any external APIs but returns a realistic-shaped analysis.
    """
    import os as _os

    file_name = _os.path.basename(file_path)
    summary = (
        f"Offline analysis summary for '{file_name}'. "
        "This mode is for local testing without an LLM provider."
    )
    analysis = FinancialAnalysisResult(
        document_summary=summary,
        key_metrics={
            "total_pages_estimate": "See PDF viewer for exact pages.",
            "mode": "offline_stub",
        },
        risks=[
            "Risk analysis is not available in offline mode.",
        ],
        opportunities=[
            "Opportunities analysis is not available in offline mode.",
        ],
        answer=(
            "Offline mode is enabled, so this is a placeholder answer. "
            "Configure an LLM provider to get real model-generated analysis."
        ),
        limitations=(
            "No external LLM was called. Results are static and for demo only."
        ),
    )
    raw = str(analysis.model_dump())
    return analysis.model_dump(), raw

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Financial Document Analyzer API is running"}

@app.get("/results")
async def list_results(limit: int = 20):
    """List recent analysis results."""
    records = list_analyses(limit=limit)
    return {
        "count": len(records),
        "results": [
            {
                "analysis_id": r.analysis_id,
                "created_at": r.created_at,
                "file_name": r.file_name,
                "query": r.query,
            }
            for r in records
        ],
    }


@app.get("/results/{analysis_id}")
async def get_result(analysis_id: str):
    """Fetch a stored analysis result by id."""
    record = get_analysis(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="analysis_id not found")
    return {
        "analysis_id": record.analysis_id,
        "created_at": record.created_at,
        "file_name": record.file_name,
        "query": record.query,
        "analysis": record.analysis,
        "raw": record.raw,
    }


@app.post("/analyze")
async def analyze_document_endpoint(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    """Analyze financial document and provide comprehensive investment recommendations"""
    
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"
    
    try:
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if query=="" or query is None:
            query = "Analyze this financial document for investment insights"

        # Process the financial document
        analysis_id = str(uuid.uuid4())

        if _offline_mode_enabled():
            analysis_dict, raw = _run_offline_analysis(query.strip(), file_path)
        else:
            response = await asyncio.to_thread(
                run_crew, query=query.strip(), file_path=file_path
            )
            analysis_dict = response.to_dict()
            raw = response.raw

        save_analysis(
            analysis_id=analysis_id,
            file_name=file.filename,
            query=query,
            analysis=analysis_dict,
            raw=raw,
        )

        return {
            "status": "success",
            "analysis_id": analysis_id,
            "query": query,
            "analysis": analysis_dict,
            "raw": raw,
            "file_processed": file.filename,
            "offline_mode": _offline_mode_enabled(),
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing financial document: {str(e)}")
    
    finally:
        # Clean up uploaded file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass  # Ignore cleanup errors

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)