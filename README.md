# AI Knowledge Base Chatbot

A production-ready SaaS AI Knowledge Base Chatbot built with FastAPI, SQLAlchemy, SQLite, Jinja2, pypdf, OpenAI embeddings, local vector storage, and Retrieval-Augmented Generation.

The application lets teams upload internal PDF knowledge, automatically extract and index content, ask grounded questions, and receive AI answers with source citations.

## Screenshots

Add screenshots here before publishing:

- Dashboard overview
- PDF upload workflow
- Document management table
- AI chat with citations
- Conversation and search history

## Features

- Modern SaaS dashboard UI
- PDF-only document upload
- Secure UUID file storage
- Document metadata management
- PDF text extraction with page numbers
- Text chunking with overlap
- OpenAI embedding generation
- Local JSON vector store
- Top-k semantic similarity search
- RAG answer generation with prompt-injection-aware system instructions
- Source citations with document title, page number, snippet, and score
- AI chat interface with typing indicator, markdown rendering, auto-scroll, and citations panel
- Conversation history
- Search history
- Dashboard analytics for documents, chunks, embeddings, chats, and searches
- Professional API response format
- Swagger API documentation
- Request logging and application logging
- Graceful OpenAI failure handling

## Architecture

```text
Browser / API Client
        |
        v
FastAPI App
        |
        |-- API Routes
        |   |-- Document API
        |   |-- Chat API
        |   `-- Search API
        |
        |-- Services
        |   |-- DocumentService
        |   |-- PDFService
        |   |-- ChunkingService
        |   |-- EmbeddingService
        |   |-- VectorSearchService
        |   |-- SearchService
        |   |-- RAGService
        |   |-- AnalyticsService
        |   `-- DashboardService
        |
        |-- Persistence
        |   |-- Document
        |   |-- DocumentChunk
        |   |-- Conversation
        |   `-- SearchHistory
        |
        |-- Storage
        |   |-- uploads/
        |   `-- vector_store/vectors.json
        |
        `-- UI
            |-- Jinja2 templates
            |-- CSS
            `-- JavaScript
```

## RAG Flow

```text
User question
    |
    v
Question embedding
    |
    v
Vector similarity search
    |
    v
Ranked chunks
    |
    v
Grounded context prompt
    |
    v
OpenAI chat model
    |
    v
Answer with citations
```

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- Jinja2
- HTML, CSS, JavaScript
- pypdf
- OpenAI API

## Installation

Create and activate a virtual environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Copy environment variables:

```bash
copy .env.example .env
```

Configure:

```env
OPENAI_API_KEY=
DATABASE_URL=sqlite:///./knowledge_base.db
APP_NAME=AI Knowledge Base Chatbot
DEBUG=True
UPLOAD_DIR=uploads
VECTOR_STORE_DIR=vector_store
LOG_DIR=logs
```

## Running

```bash
uvicorn app.main:app --reload
```

Open:

- App: `http://127.0.0.1:8000`
- Swagger docs: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`

## API

Documents:

- `POST /api/documents/upload`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `POST /api/documents/{document_id}/reprocess`
- `DELETE /api/documents/{document_id}`

Chat:

- `POST /api/chat`
- `GET /api/chat/history`
- `DELETE /api/chat/history`

Search:

- `POST /api/search`
- `GET /api/search/history`

## API Response Format

Success:

```json
{
  "success": true,
  "message": "...",
  "data": {}
}
```

Error:

```json
{
  "success": false,
  "message": "...",
  "error": "..."
}
```

## Folder Structure

```text
app/
|-- api/
|-- models/
|-- schemas/
|-- services/
|-- static/
|-- templates/
|-- utils/
|-- config.py
|-- constants.py
|-- database.py
|-- main.py
`-- middleware.py
uploads/
vector_store/
logs/
tests/
```

## Production Notes

- Store secrets in environment variables.
- Use a managed database for production.
- Replace local JSON vectors with a production vector database for high scale.
- Add authentication and authorization before multi-user deployment.
- Add background jobs for long-running processing in production.
- Add rate limits for upload, chat, and search endpoints.

## Roadmap

- Authentication and organizations
- User roles and permissions
- Production vector database adapter
- Background worker queue
- Citation viewer with source previews
- Streaming chat responses
- Deployment templates
