# DocForge — Autonomous AI Document Generator

An autonomous AI agent built with **FastAPI** and **Google Gemini** that accepts natural language requests, forges its own multi-step execution plan, and produces polished Microsoft Word (`.docx`) documents.

## Architecture

```
POST /agent {"request": "..."}
        │
        ▼
┌──────────────────┐
│  Request Validator│  ← Pydantic validation (10–5000 chars)
└────────┬─────────┘
         ▼
┌──────────────────┐
│  Planner (LLM)   │  ← Gemini decomposes request into tasks
└────────┬─────────┘
         ▼
┌──────────────────┐
│  Executor Engine  │  ← Sequential task execution with retry
│  ┌─────────────┐ │
│  │ Tool Router  │ │  ← Dispatches to: research, generate,
│  └─────────────┘ │     review, create_document
└────────┬─────────┘
         ▼
┌──────────────────┐
│  Doc Generator   │  ← python-docx with professional styling
└────────┬─────────┘
         ▼
   JSON Response + .docx download
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` and add your **Google Gemini API key** (free tier):

```
GEMINI_API_KEY=your_api_key_here
```

Get a free API key at: https://aistudio.google.com/apikey

### 3. Run the Server

```bash
python main.py
```

Or with uvicorn directly:

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.
API docs at `http://localhost:8000/docs`.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/agent` | Submit a request → get a task plan + Word document |
| `GET` | `/download/{filename}` | Download a generated `.docx` file |
| `GET` | `/health` | Health check |

### POST /agent

**Request:**
```json
{
  "request": "Create a project proposal for developing a mobile app for a local restaurant."
}
```

**Response:**
```json
{
  "request": "...",
  "assumptions": ["Assumed a mid-size restaurant...", "..."],
  "tasks": [
    {"id": 1, "description": "Research mobile app requirements...", "tool": "research_topic", "status": "completed", "result": "..."},
    {"id": 2, "description": "Generate executive summary...", "tool": "generate_content", "status": "completed", "result": "..."},
    ...
  ],
  "execution_log": [...],
  "document_filename": "agent_output_20250703_120000_a1b2c3.docx",
  "download_url": "/download/agent_output_20250703_120000_a1b2c3.docx",
  "summary": "Agent completed 6/6 tasks. Document generated: ..."
}
```

## Test Inputs

### Test 1 — Standard Business Request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create a project proposal for developing a mobile app for a local restaurant that wants online ordering and delivery tracking."}'
```

### Test 2 — Complex / Ambiguous Request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "We had a Q3 product planning meeting. The team discussed launching in EU markets, but legal flagged GDPR concerns. Engineering wants to delay for performance testing. Marketing insists on a September launch. Summarize this and create a document with recommendations."}'
```

## Engineering Improvement: Multi-Step Planning + Tool Calling

### What
The agent autonomously decomposes any request into a structured, ordered task list. Each task is dispatched to a specialised tool (research, generate, review, create_document) via a registry pattern.

### Why I Chose This
Multi-step planning is the hallmark of a truly autonomous agent. Rather than following a hardcoded workflow, the agent dynamically decides *what* needs to be done and *in what order*. Combined with tool calling, this creates a flexible, extensible system.

### How It Improves the Agent
- **Handles diverse requests** — proposals, meeting minutes, SOPs, reports — without code changes
- **Transparent reasoning** — the task list is returned in the response, making the agent's planning visible
- **Extensibility** — new tools can be added via the `@register_tool` decorator
- **Resilience** — retry logic handles transient LLM failures gracefully

## Project Structure

```
├── main.py                 # FastAPI app & endpoints
├── agent/
│   ├── __init__.py
│   ├── models.py           # Pydantic schemas
│   ├── planner.py          # LLM-based task planner
│   ├── executor.py         # Task execution engine
│   └── tools.py            # Tool registry & implementations
├── document/
│   ├── __init__.py
│   └── generator.py        # Word document generator
├── output/                 # Generated .docx files
├── requirements.txt
├── .env.example
└── README.md
```

## Technologies

- **Python 3.11+**
- **FastAPI** — async web framework
- **Google Gemini** (gemini-2.0-flash) — LLM for planning & content generation
- **python-docx** — Word document generation
- **Pydantic v2** — data validation
- **Uvicorn** — ASGI server
