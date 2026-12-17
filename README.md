# ReHAX™ AI Product Assistant

A catalogue-grounded B2B AI product consultant for **ReHAX™** rehabilitation equipment. Built with a Retrieval-Augmented Generation (RAG) architecture grounded in the official `2026` ReHAX General Catalogue (`19` product lines, `28` models/variants across `3` clinical pillars).

---

## Architecture Overview

```text
[knowledge/rehax_product_catalogue.pdf (56 pp.)]
        │
        ▼  PyMuPDF layout-aware extraction (backend/scripts/build_knowledge_base.py)
[knowledge/rehax_knowledge_base.json]
        │
        ▼  Gemini Embeddings + ChromaDB (backend/scripts/ingest_chroma.py)
[backend/chroma_db (rehax_catalogue: 23 chunks)]
        │
        ▼  FastAPI + Structured Gemini RAG (backend/main.py, services/rag_pipeline.py)
[React + Vite + Tailwind CSS UI (frontend/)]
```

### Tech Stack
- **Frontend:** React, Vite, Tailwind CSS, Lucide Icons
- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **AI & Retrieval:** Google Gemini API (`google-genai`), Gemini Embeddings (`gemini-embedding-001`), ChromaDB (`PersistentClient`)
- **Document Processing:** PyMuPDF (`fitz`)

---

## Project Structure

```text
rehax-ai-product-assistant/
├── knowledge/
│   ├── rehax_product_catalogue.pdf     # Official 56-page ReHAX 2026 catalogue
│   └── rehax_knowledge_base.json       # Cleaned structured KB (19 products, 28 models, 3 pillars)
├── backend/
│   ├── main.py                         # FastAPI server (/api/health, /api/chat, /api/enquiry)
│   ├── config.py                       # Env loader, model fallbacks, CORS & paths
│   ├── requirements.txt                # Python dependencies
│   ├── .env.example                    # Environment variable template
│   ├── services/
│   │   ├── vector_store.py             # ChromaDB & Gemini embedding operations
│   │   └── rag_pipeline.py             # Grounded RAG, 503/429 retries, KB fallback, guardrails
│   └── scripts/
│       ├── build_knowledge_base.py     # PDF -> structured JSON extraction
│       ├── ingest_chroma.py            # Idempotent JSON -> ChromaDB ingestion
│       └── run_qa_suite.py             # 12-scenario automated API QA suite
├── frontend/
│   ├── index.html                      # Google Fonts (Montserrat, Inter) + page title
│   ├── vite.config.js                  # Vite + @tailwindcss/vite
│   ├── vercel.json                     # Vercel SPA rewrite configuration
│   ├── .env.example                    # Frontend API URL template
│   └── src/
│       ├── App.jsx
│       ├── index.css                   # ReHAX brand theme tokens
│       ├── data/previewKnowledge.js    # Offline UI preview fallback data
│       ├── services/chatApi.js         # Live API client + offline preview fallback
│       └── components/
│           ├── RehaxShowcaseWrapper.jsx
│           ├── ChatWindow.jsx
│           ├── ChatMessage.jsx
│           ├── ProductCard.jsx
│           ├── SuggestedQuestions.jsx
│           ├── ContactEnquiryCard.jsx
│           └── ChatInput.jsx
├── render.yaml                         # Render backend deployment blueprint
└── README.md
```

---

## Local Development Setup

### 1. Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example` and add your Gemini API key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

*(Optional)* Rebuild the structured JSON knowledge base or re-index ChromaDB:
```bash
python scripts/build_knowledge_base.py
python scripts/ingest_chroma.py
```

Start the FastAPI backend:
```bash
uvicorn main:app --reload --port 8000
```
- Health check: `http://127.0.0.1:8000/api/health`

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
- Open `http://localhost:5173/` (automatically connects to `http://localhost:8000`, with a `Live RAG` / `Preview Mode` status indicator).

### 3. Run the 12-Scenario QA Suite
With the FastAPI server running on port `8000`:
```bash
backend\venv\Scripts\python.exe backend\scripts\run_qa_suite.py
```

---

## Deployment

### Backend (Render)
1. Push the repository to GitHub and create a new **Blueprint** or **Web Service** in Render using `render.yaml`.
2. Set environment variables in Render:
   - `GEMINI_API_KEY`: Your Google Gemini API key
   - `ALLOWED_ORIGINS`: Your deployed Vercel frontend URL (e.g., `https://rehax-assistant.vercel.app`; `*.vercel.app` is also allowed via regex)
3. On first boot, `backend/main.py` automatically detects an empty ChromaDB directory and runs `ingest_chroma.py`.

### Frontend (Vercel)
1. Import the repository into Vercel with **Root Directory** set to `frontend`.
2. Set `VITE_API_BASE_URL` to your Render backend URL (e.g., `https://rehax-ai-product-assistant-api.onrender.com`).
3. `frontend/vercel.json` handles SPA routing automatically.

---

## Official ReHAX™ Contact (Catalogue p. 56)
- **Phone:** `+91 9866924411`
- **Email:** `hello@rehax.in`
- **Address:** Shed-A, Sy No 534/P Kistapur Village, Kistapur, Hyderabad, Medchal-Malkajgiri, Telangana, 501401
