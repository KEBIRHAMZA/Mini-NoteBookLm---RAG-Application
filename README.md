# Mini NotebookLM

An academic RAG application for course documents. The React web and Expo mobile
clients use the same FastAPI API.

## Backend setup

Requirements: Python 3.10+ and a Gemini API key.

From the project root, create a virtual environment and install the backend
dependencies:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` in `backend/.env`, then start the API:

```powershell
uvicorn app.main:app --reload
```

Check `http://127.0.0.1:8000/api/health` or open
`http://127.0.0.1:8000/docs`. Gemini API calls are made only from the backend.
PDF uploads are available at
`POST /api/notebooks/{notebook_id}/documents` using multipart form field `file`.
PDFs are stored under `backend/data/uploads/`; ChromaDB persists vectors under
`backend/data/chroma/`. The default maximum upload size is 20 MiB, configurable
with `MAX_UPLOAD_BYTES`. Chunk size and overlap are character counts,
configurable with `CHUNK_SIZE` and `CHUNK_OVERLAP`.

Ask questions with `POST /api/notebooks/{notebook_id}/chat` using JSON
`{"question":"..."}`. Retrieve a notebook's saved turns with
`GET /api/notebooks/{notebook_id}/chat/history`. Retrieval defaults to four
final chunks, reranked from a candidate pool of 12, and at most 12,000 context
characters per request; configure these with `RETRIEVAL_TOP_K`,
`RETRIEVAL_CANDIDATE_K`, and `MAX_CONTEXT_CHARS`. Recent notebook history is
used only to resolve follow-up references; the answer still uses freshly
retrieved document passages as its evidence. Chat history is stored in
`backend/data/notebooklm.db`.

The API also supports notebook CRUD at `/api/notebooks` and PDF source listing
and deletion at `/api/notebooks/{notebook_id}/documents`.

## Web client

In another PowerShell terminal, install and start the web application:

```powershell
cd web
npm install
Copy-Item .env.example .env
npm run dev
```

The default API URL is `http://localhost:8000/api`; override it with
`VITE_API_BASE_URL` in `web/.env`. The backend allows the default Vite origins
`http://localhost:5173` and `http://127.0.0.1:5173`, plus Expo web origins on
port `8081`. AI answers render Markdown, highlighted code, and clickable source
citations; use the copy control to copy the original answer text.

## Mobile client

The Expo Router app is in `mobile`. Copy its environment example and start Expo:

```powershell
cd mobile
npm install
Copy-Item .env.example .env
npm run start
```

The default `EXPO_PUBLIC_API_BASE_URL` targets the FastAPI server from an
Android emulator (`http://10.0.2.2:8000/api`). For the iOS simulator use
`http://localhost:8000/api`. For a physical device, set the value in
`mobile/.env` to the computer's LAN IP (for example,
`http://192.168.1.20:8000/api`) and start FastAPI with
`uvicorn app.main:app --reload --host 0.0.0.0` so the device can reach it.
The Gemini API key remains on the backend.
Mobile answers also render Markdown and syntax-highlighted code. Citation
badges open the matching source and page details, and the copy control copies
the original answer.

## Validation

Run the backend unit and API integration tests from `backend`:

```powershell
python -m unittest discover -s tests -v
```

The small retrieval benchmark case set is in
`backend/evaluation/rag_quality_cases.json`. Its expected page numbers reflect
the local course PDF used during evaluation and must be adjusted for other
notebooks.

Run client checks from each client directory:

```powershell
cd web
npm run lint
npm run build

cd ..\mobile
npm run lint
npm run typecheck
npm run build
npx expo export --platform web
npx expo-doctor
```

The mobile `build` command exports an Android JavaScript bundle; it does not
produce a signed APK. Live PDF ingestion and question answering require a valid
`GEMINI_API_KEY` in the backend `.env`; automated backend tests mock Gemini.

PDF text is extracted page-by-page and divided into overlapping chunks with
LangChain's `CharacterTextSplitter`; LangChain `Document` objects preserve the
source page metadata. Set `USE_LANGCHAIN_CHUNKING=false` in `backend/.env` to
use the native chunker instead. Gemini's `gemini-embedding-001` model generates
batched document embeddings, which are stored with notebook, document, and page
metadata in ChromaDB. Scanned PDFs without selectable text and password-protected
PDFs are rejected. Scanned PDFs will need OCR support if that use case is
required. Question answering retrieves only notebook-matched chunks, keeps
context bounded, and returns validated citations from stored document/page
metadata. If no supporting source is found or the model fails to cite a
retrieved source, the API responds that the answer isn't in the notebook's
documents.
