"""
Autonomous AI Agent — FastAPI Application

Main entry point for the agent API. Exposes:
- POST /agent       : Accept a natural language request, plan, execute, and
                      return a polished Word document.
- GET  /download/{f}: Download a generated .docx file.
- GET  /health      : Health check endpoint.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from agent.executor import execute_plan
from agent.models import AgentRequest, AgentResponse, ExecutionLog
from agent.planner import create_plan

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="DocForge — Autonomous AI Document Generator",
    description=(
        "DocForge is an autonomous AI agent that accepts natural language requests, "
        "creates its own task plan, executes each step using specialised tools, "
        "and forges a polished Microsoft Word document."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "autonomous-ai-agent",
        "api_key_configured": bool(GEMINI_API_KEY),
    }


@app.post("/agent", response_model=AgentResponse)
async def run_agent(payload: AgentRequest):
    """
    Main agent endpoint.

    Accepts a natural language request and:
    1. Plans — decomposes the request into tasks via LLM
    2. Executes — runs each task using the appropriate tool
    3. Generates — assembles a polished Word document
    4. Responds — returns the task list, logs, and download URL
    """
    api_key_to_use = GEMINI_API_KEY
    if not api_key_to_use or api_key_to_use == "your_gemini_api_key_here":
        api_key_to_use = "mock"
        logger.warning("GEMINI_API_KEY is not configured. Running in MOCK Mode.")

    logger.info("Received agent request (api_key_mode=%s): %.100s…", "real" if api_key_to_use != "mock" else "mock", payload.request)

    # ── Step 1: Plan ──────────────────────────────────────────────────────
    try:
        tasks, assumptions = await create_plan(
            user_request=payload.request,
            api_key=api_key_to_use,
        )
    except Exception as exc:
        logger.exception("Planning failed")
        raise HTTPException(
            status_code=500,
            detail=f"Planning phase failed: {exc}",
        )

    logger.info(
        "Plan created: %d tasks, %d assumptions",
        len(tasks), len(assumptions),
    )

    # ── Step 2: Execute ───────────────────────────────────────────────────
    try:
        context, logs = await execute_plan(
            tasks=tasks,
            user_request=payload.request,
            api_key=api_key_to_use,
        )
    except Exception as exc:
        logger.exception("Execution failed")
        raise HTTPException(
            status_code=500,
            detail=f"Execution phase failed: {exc}",
        )

    # ── Step 3: Build response ────────────────────────────────────────────
    document_path = context.get("document_path", "")
    document_filename = Path(document_path).name if document_path else ""
    download_url = f"/download/{document_filename}" if document_filename else ""

    completed = sum(1 for t in tasks if t.status.value == "completed")
    summary = (
        f"Agent completed {completed}/{len(tasks)} tasks. "
        f"Document generated: {document_filename}"
        if document_filename
        else f"Agent completed {completed}/{len(tasks)} tasks. No document was generated."
    )

    return AgentResponse(
        request=payload.request,
        assumptions=assumptions,
        tasks=tasks,
        execution_log=logs,
        document_filename=document_filename,
        download_url=download_url,
        summary=summary,
    )


@app.get("/download/{filename}")
async def download_document(filename: str):
    """Serve a generated .docx file for download."""
    filepath = os.path.join(OUTPUT_DIR, filename)

    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Document not found.")

    return FileResponse(
        path=filepath,
        media_type=(
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        ),
        filename=filename,
    )


# ---------------------------------------------------------------------------
# Serve Frontend UI
# ---------------------------------------------------------------------------
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/ui", StaticFiles(directory=static_dir, html=True), name="static")


@app.get("/", include_in_schema=False)
async def root_redirect():
    """Redirect root to the frontend UI."""
    return RedirectResponse(url="/ui/index.html")


# ---------------------------------------------------------------------------
# Entry point for `python main.py`
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
