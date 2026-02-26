import os
from dotenv import load_dotenv

from crewai import Agent

from tools import ReadFinancialPDFTool

load_dotenv()


def _default_llm_model() -> str:
    """
    CrewAI (via LiteLLM) can accept a model name string.
    We default to OpenAI but let users override via env vars.
    """

    return os.getenv("LLM_MODEL", "gpt-4o-mini")


pdf_reader_tool = ReadFinancialPDFTool()


financial_analyst = Agent(
    role="Financial Analyst",
    goal="Analyze the provided financial document and answer the user's question accurately using evidence from the document.",
    backstory=(
        "You are a careful financial analyst. You do not hallucinate numbers, facts, URLs, or citations. "
        "If information is missing from the document, you say so explicitly. "
        "You provide educational insights, not personalized financial advice."
    ),
    verbose=False,
    memory=False,
    tools=[pdf_reader_tool],
    llm=_default_llm_model(),
    allow_delegation=False,
    max_iter=5,
)
