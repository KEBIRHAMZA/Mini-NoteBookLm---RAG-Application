# Mini NotebookLM

Mini NotebookLM is an academic application that helps students organize their
course documents and ask questions about their content.

Users create notebooks, add PDF files, and ask questions. Answers are generated
only from the documents in the selected notebook and include citations with the
document name and page number.

## General Architecture

The project has three parts that communicate with the same API:

### Architecture Image

![Mini NotebookLM architecture](Docs/architechture.png)

### Web Application

- Built with React, TypeScript, Vite, and Tailwind CSS.
- Allows users to create notebooks, upload PDFs, and chat with documents.
- Sends requests to the backend with Axios.

### Mobile Application

- Built with React Native, Expo, and Expo Router.
- Provides the same main functions as the web application.
- Uses the same FastAPI backend.

### FastAPI Backend

- Receives requests from the web and mobile applications.
- Manages notebooks, documents, chat, and history.
- Extracts PDF text page by page.
- Splits text into chunks with LangChain or the native chunker.
- Generates embeddings with Gemini.
- Stores vectors and metadata in ChromaDB.
- Searches for relevant passages before generating an answer.
- Stores notebooks and history in SQLite.

## Simple RAG Flow

1. The user uploads a PDF from the web or mobile application.
2. FastAPI extracts the text page by page.
3. The text is split into chunks.
4. Gemini creates embeddings for the chunks.
5. The embeddings are saved in ChromaDB.
6. The user asks a question.
7. Gemini converts the question into an embedding.
8. ChromaDB finds the most relevant passages.
9. FastAPI sends those passages to Gemini with strict instructions.
10. Gemini produces a document-grounded answer.
11. The answer includes citations with the document name and page number.

## Main Features

- Create, rename, and delete notebooks.
- Add and delete PDFs.
- View the documents in a notebook.
- Ask questions about documents.
- Ask follow-up questions.
- Display answers with citations.
- Keep conversation history.
- Reject answers when the documents do not contain the requested information.

## Diagrams

### Class Diagram

![Class diagram](Docs/ClassDiagram.png)

### Use Case Diagram

![Use case diagram](Docs/usecase.png)

## Technologies

| Part | Technologies |
|---|---|
| Web | React, TypeScript, Vite, Tailwind CSS, Axios |
| Mobile | React Native, Expo, Expo Router, TypeScript |
| Backend | Python, FastAPI |
| Splitting | LangChain or native Python chunking |
| AI | Google Gemini |
| Vector search | ChromaDB |
| History | SQLite |

## RAGAS Evaluation

The project includes a standalone RAGAS evaluation for:

- **Context Precision**
- **Context Recall**
- **Faithfulness**

The evaluation uses the existing Gemini API key and generation model configured
in `backend/.env`. The context metrics are LLM-based and do not require an
embedding model, but the evaluation also passes the existing Gemini embedding
adapter for configuration reuse.

### Install

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Make sure `backend/.env` contains a valid `GEMINI_API_KEY`.

### Run

```powershell
cd backend
python -m evaluation.run_ragas
```

The small evaluation dataset is in
`backend/evaluation/ragas_dataset.json`. Each evaluation overwrites the report
at the project root:

```text
RAGAS_REPORT.md
```

The report contains the evaluation date and time, number of questions, metric
scores from 0 to 1, a short interpretation, and an overall summary. This
evaluation is independent from the web and mobile applications and does not
create a dashboard or frontend interface.

## Project Structure

```text
RAG-lm/
├── backend/       FastAPI API, RAG, and storage
├── web/           React application
├── mobile/        React Native application with Expo
├── Docs/          Architecture and diagram images
├── DEMARRAGE.md   Startup instructions
└── README.md
```
