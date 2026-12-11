# RAG Application Architecture – 5-Minute Presentation

## 1. Introduction (30 seconds)

Hello everyone.

Today, I'm going to explain the architecture of our project, which is a simple RAG application inspired by Google NotebookLM.

The main goal of this application is to help students interact with their academic documents.

Users can upload PDF files, ask questions about their content, and receive AI-generated answers with references to the original documents.

## 2. Frontend Layer (40 seconds)

Let's start with the frontend layer.

Our application has two interfaces:

- A web application developed with React.
- A mobile application developed with React Native.

Both applications provide the same main features.

Users can create notebooks, upload PDF documents, and ask questions.

Both interfaces communicate with the same backend through REST APIs.

## 3. Backend Layer (50 seconds)

Now, let's move to the backend layer.

The backend is developed using Python and FastAPI.

It acts as the central part of our application.

Its main responsibilities are:

- Managing users' requests.
- Managing notebooks and documents.
- Processing uploaded PDF files.
- Communicating with the database and AI services.

In simple terms, the backend connects the frontend with the RAG system.

## 4. RAG Pipeline (2 minutes)

Now, let's look at the most important part of our application: the RAG pipeline.

RAG stands for Retrieval-Augmented Generation.

It combines two main operations: information retrieval and answer generation.

The pipeline has two main workflows.

### First: Document Processing

When a user uploads a PDF document:

1. The backend extracts the text from the PDF using PyMuPDF.
2. The extracted text is divided into smaller parts called chunks.
3. Each chunk is converted into a numerical representation called an embedding using Gemini.
4. These embeddings are stored in ChromaDB, our vector database.

This process allows the system to search for relevant information later.

### Second: Question Answering

When a user asks a question:

1. The question is converted into an embedding.
2. ChromaDB searches for the most relevant chunks.
3. These chunks are sent as context to the Gemini model.
4. Gemini generates an answer based on the retrieved information.
5. Finally, the application displays the answer with references to the original documents.

The important point is that the AI does not simply answer from its general knowledge. It uses information retrieved from the documents uploaded by the user.

## 5. Storage and External Services (40 seconds)

Finally, let's talk about storage and external services.

We use three main components:

- **ChromaDB:** to store and search document embeddings.
- **File Storage:** to keep the original PDF documents.
- **Gemini API:** to generate embeddings and produce AI answers.

These components work together to provide the RAG functionality.

## 6. Conclusion (20 seconds)

To conclude, our architecture is based on four main parts: the frontend, the backend, the RAG pipeline, and the storage layer.

The web and mobile applications share the same backend and the same RAG system.

This architecture allows students to interact with their academic documents and obtain relevant answers with source references.

Thank you for your attention.

---

## Important Concepts to Remember

| Concept | Simple Explanation |
|---|---|
| **RAG** | Retrieve information first, then generate an answer. |
| **Embedding** | A numerical representation of text. |
| **Chunk** | A small part of a document. |
| **Vector Database** | A database used to find semantically similar information. |
| **Context** | Relevant information given to Gemini to generate an answer. |

## Main RAG Workflow

### Document Processing

PDF Upload → Text Extraction → Chunking → Embeddings → ChromaDB

### Question Answering

User Question → Embedding → Vector Search → Relevant Context → Gemini → Answer with Sources