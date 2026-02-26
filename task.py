from __future__ import annotations

from typing import Dict, List, Optional

from crewai import Task
from pydantic import BaseModel, Field

from agents import financial_analyst
from tools import ReadFinancialPDFTool


class FinancialAnalysisResult(BaseModel):
    document_summary: str = Field(..., description="High-level summary of the document.")
    key_metrics: Dict[str, str] = Field(default_factory=dict, description="Key financial metrics found in the document.")
    risks: List[str] = Field(default_factory=list, description="Material risks mentioned or implied by the document.")
    opportunities: List[str] = Field(default_factory=list, description="Material opportunities mentioned or implied by the document.")
    answer: str = Field(..., description="Direct answer to the user's query.")
    limitations: Optional[str] = Field(
        default=None,
        description="What could not be concluded due to missing/unclear info in the document.",
    )


pdf_reader_tool = ReadFinancialPDFTool()


analyze_financial_document = Task(
    description=(
        "You are given a user query and a local PDF file path.\n"
        "1) Use the `read_financial_pdf` tool to extract text from `{file_path}`.\n"
        "2) Base your analysis ONLY on the extracted text; do not invent facts, numbers, URLs, or citations.\n"
        "3) Provide an educational analysis (not personalized investment advice).\n"
        "User query: {query}\n"
        "PDF path: {file_path}"
    ),
    expected_output=(
        "Return a JSON object with: document_summary, key_metrics, risks, opportunities, answer, limitations."
    ),
    agent=financial_analyst,
    tools=[pdf_reader_tool],
    output_pydantic=FinancialAnalysisResult,
    async_execution=False,
)