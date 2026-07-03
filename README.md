# DocForge — An Autonomous AI Agent & Document Generator

DocForge is a state-of-the-art, autonomous AI agent built with **FastAPI**, **Google Gemini**, and **python-docx**. It accepts natural language requests, dynamically formulates its own multi-step execution plans, researches each topic, writes comprehensive content section-by-section, and generates professional, styled Microsoft Word (`.docx`) documents — all rendered in a premium, glassmorphic dark-mode web dashboard.

---

## 🌟 Key Benefits of DocForge

- **True Autonomy**: Instead of running a static script, DocForge decomposes any prompt into a dynamic sequence of sub-tasks. It handles strategic proposals, compliance reports, meeting summaries, and technical specifications with ease.
- **Robust Local Mock Mode**: No API key? No problem. The project detects the absence of a `GEMINI_API_KEY` and falls back to a deterministic **Mock Mode**, permitting full testing of both complex scenarios without charging credits or failing.
- **Polished Professional Typography**: Documents aren't just raw text. They contain styled title pages, clean headers/footers with dynamic page numbers, custom margins, colored heading accents, bullet-point parsers, and custom tables.
- **Premium Real-Time UI**: Features an immersive dark-mode web dashboard utilizing an animated background mesh, a visual timeline tracking execution steps, a console logbook displaying live server operations, and a one-click fetch-blob download helper.
- **Bypass Browser Redirects**: Bypasses traditional anchor downloads that get shadowed by static routes. Downloads are triggered asynchronously via programmatic Blobs for maximum stability.

---

## 🛠 Tech Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiolo.org/) (Asynchronous ASGI application)
- **AI Orchestration**: Google Gemini API (`gemini-2.0-flash`) via `google-generativeai` SDK
- **Document Engineering**: `python-docx` (with custom XML namespace overrides for advanced styling)
- **Frontend Dashboard**: Vanilla HTML5, CSS3 Custom Properties (with animated SVG and GPU-accelerated Keyframe Meshes), and asynchronous JavaScript (fetch, Blob API)
- **Server**: Uvicorn (ASGI server)
- **Validation**: Pydantic v2
- **Environment Management**: python-dotenv

---

## 📁 Project Folder Structure

```
DocForge/
│
├── main.py                 # FastAPI Web Server, App Initialization, and API routes
├── requirements.txt        # Production Python dependencies
├── .gitignore              # Git patterns to exclude env secrets, build caches, and outputs
├── .env.example            # Configuration template for Gemini API key
├── Python ai Engineer.pdf  # Design specification reference
│
├── agent/                  # AI Orchestration Module
│   ├── __init__.py         # Module entrypoint
│   ├── planner.py          # Decomposes requests into plans (Real Gemini / Mock branches)
│   ├── executor.py         # Handles task execution order, logging, and retry routines
│   ├── models.py           # Pydantic Schemas for Agent Requests & API Responses
│   └── tools.py            # Specialised tools: research_topic, generate_content, review_content
│
├── document/               # Document Generation Module
│   ├── __init__.py         # Module entrypoint
│   └── generator.py        # Assembles structured paragraphs, tables, titles, headers, and styles
│
├── static/                 # Web Interface (Frontend)
│   └── index.html          # DocForge premium glassmorphic dark-mode dashboard
│
└── output/                 # Destination folder for all forged Word documents
```

---

## 🚀 How to Run DocForge

### 1. Clone & Set Up Environment

Initialize the directory:
```bash
git clone https://github.com/Sandilyamishraabhishek/DocForge.git
cd DocForge
```

### 2. Install Dependencies

Ensure you have Python 3.10+ installed. Install the requirements:
```bash
pip install -r requirements.txt
```

### 3. Setup Secrets (Optional)

Create a `.env` file in the root folder:
```bash
cp .env.example .env
```
Inside `.env`, populate your Gemini key:
```ini
GEMINI_API_KEY=your_actual_gemini_api_key
```
*Note: If `GEMINI_API_KEY` is left empty or as placeholder, DocForge will automatically run in **Mock Mode**, enabling you to test the application's flow instantly.*

### 4. Launch the Server

Run the main script to start the server:
```bash
python main.py
```
Or run directly via Uvicorn:
```bash
uvicorn main:app --reload --port 8000
```

### 5. Access the Web Dashboard

Open your browser and navigate to:
**[http://localhost:8000](http://localhost:8000)** (which redirects to `/ui/index.html`).

---

## 🔌 API Documentation

DocForge exposes interactive API documentation out-of-the-box. Access it at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Primary Endpoint: `POST /agent`

- **URL**: `/agent`
- **Method**: `POST`
- **Headers**: `Content-Type: application/json`
- **Request Body**:
  ```json
  {
    "request": "Create a detailed project proposal for a mobile restaurant ordering application."
  }
  ```
- **Response**: Returns a detailed log of all formulated assumptions, execution logs, steps completed, and the dynamic download URL for the generated file.
