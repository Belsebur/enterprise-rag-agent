# Enterprise RAG Agent

A containerized Retrieval-Augmented Generation (RAG) application built with **FastAPI, PostgreSQL, pgvector, and Docker Compose**, featuring document management, semantic search, evaluation tooling, and observability.

This project demonstrates practical backend engineering, database integration, containerization, application security, and monitoring.

## Overview

Enterprise RAG Agent provides a foundation for working with document-based knowledge retrieval.

The application combines document ingestion, vector embeddings, similarity search, and a question-answering pipeline to retrieve relevant information from a document collection.

The project also includes an evaluation framework and monitoring stack to make the system easier to inspect and assess.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL, pgvector |
| Containers | Docker, Docker Compose |
| Monitoring | Prometheus, Grafana |
| API Security | API key authentication, rate limiting |
| Evaluation | Retrieval and answer evaluation tooling |
| Frontend | HTML, CSS, JavaScript |

## Key Features

- **Document management:** API endpoints and web interface for working with documents.
- **Semantic retrieval:** Vector similarity search using PostgreSQL and pgvector.
- **Evaluation framework:** Dataset-based evaluation of retrieval, answer quality, and abstention behavior.
- **Rate limiting:** Request rate control for API endpoints.
- **Structured logging:** Application logging for easier troubleshooting.
- **Observability:** Prometheus metrics and Grafana dashboards.
- **Containerized deployment:** Services orchestrated through Docker Compose.

## RAG Pipeline

- The application implements a Retrieval-Augmented Generation pipeline:

- Semantic retrieval: Retrieves up to five relevant document chunks using vector similarity search.

- Context construction: Builds a contextual input from the retrieved chunks.

- Answer generation: Passes the question and retrieved context to the OpenAI integration.

- Source attribution: Tracks retrieved sources and sources used in the generated answer.

- Abstention handling: Returns an unsupported response when relevant information or sufficient context is unavailable.

The similarity threshold is configurable per request.

### Database Schema

The application uses PostgreSQL with the pgvector extension.

Two primary relational models are implemented:

- **Documents:** stores filenames, content types, SHA-256 content hashes, file metadata, and timestamps.
- **Document Chunks:** stores extracted text segments, document relationships, chunk indexes, page references, and 384-dimensional vector embeddings.

Database features:
- SQLAlchemy ORM.
- PostgreSQL foreign-key relationships.
- Cascading document deletion.
- Unique content hashes for duplicate detection.
- pgvector storage for semantic similarity search.

### Embedding Generation

The application generates text embeddings locally using Sentence Transformers.

- Model: `paraphrase-multilingual-MiniLM-L12-v2`
- Embedding dimensions: 384
- Execution: CPU-based inference
- Normalized embeddings for vector similarity search
- Lazy model initialization with in-memory reuse
- Multilingual semantic representation

Embeddings are generated locally, without requiring an external embedding API.

### Embedding Indexing

Document ingestion and vector indexing are handled as separate operations.

- Identifies document chunks with missing embeddings.
- Processes up to 100 chunks per execution.
- Generates normalized 384-dimensional embeddings locally using Sentence Transformers.
- Uses PostgreSQL row-level locking with `SKIP LOCKED` to support concurrent workers.
- Persists generated vectors using SQLAlchemy and pgvector.
- Uses transaction commit and rollback for consistency.

Endpoint: `POST /embeddings/generate`

Authentication is required.

### Semantic Retrieval

The retrieval layer uses PostgreSQL with pgvector to perform vector similarity search.

- Cosine distance-based retrieval using pgvector's `<=>` operator.
- Configurable minimum similarity threshold.
- SQL-level duplicate filtering using window functions.
- Content normalization to reduce duplicate results.
- Result diversification with a maximum of two chunks per document.
- Configurable retrieval limit between 1 and 20 results.

The retrieval pipeline prioritizes relevant, unique, and diversified document chunks before context construction.

### Answer Generation and Source Validation

The OpenAI integration uses the Responses API with strict JSON Schema output.

- Context-grounded answers: responses must rely exclusively on retrieved document context.
- Structured outputs: generates validated JSON containing the answer, support status, and source IDs.
- Source validation: ensures referenced source IDs belong to the retrieved context and prevents duplicate references.
- Abstention handling: rejects unsupported answers containing source references and requires evidence for supported answers.
- Input validation: checks required configuration, question content, context, and source IDs before generation.

The integration requires an OpenAI API key and model configuration. API usage may incur costs.

### Document Ingestion and Processing

The ingestion pipeline supports PDF, DOCX, and TXT documents.

- File validation before content extraction.
- PDF text extraction with page-level tracking.
- DOCX archive validation with entry-count and decompressed-size limits.
- UTF-8 validation for text files.
- Configurable text chunking with overlapping segments.
- Paragraph- and sentence-aware chunk boundaries.
- SHA-256 content hashing for document integrity.
- SQLAlchemy-based persistence of documents and chunks.
- Document metadata tracking, including file size and PDF page count.

Default chunking configuration:
- Chunk size: 1,000 words.
- Overlap: 150 words.

## Running Locally

## Services & Local Access

The application runs as four Docker Compose services:

| Service | Technology | Local URL |
|---|---|---|
| Web Interface | HTML, CSS, JavaScript | http://localhost:8000 |
| API Documentation | FastAPI / Swagger UI | http://localhost:8000/docs |
| Health Check | FastAPI | http://localhost:8000/health |
| Metrics Endpoint | Prometheus Client | http://localhost:8000/metrics |
| Database | PostgreSQL + pgvector | localhost:5432 |
| Monitoring | Prometheus | http://localhost:9090 |
| Dashboards | Grafana | http://localhost:3000 |

All published ports are bound to `127.0.0.1`, restricting access to the local host.

The API includes API key authentication for protected endpoints and exposes HTTP request metrics for Prometheus scraping.

### Prerequisites

- Docker Desktop
- Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Belsebur/enterprise-rag-agent.git
cd enterprise-rag-agent
```

### 2. Configure environment variables

Create a local environment file from the example:

**PowerShell:**

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables in `.env`. Do not commit this file or expose API keys and passwords.

### 3. Start the application

```bash
docker compose up --build -d
```

### 4. Inspect running services

```bash
docker compose ps
```

Consult the API documentation and monitoring interfaces using the ports configured in `docker-compose.yml`.

### 5. Stop the application

```bash
docker compose down
```

Persistent Docker volumes are retained when using this command.

### Configuration

Application settings are loaded from environment variables using `python-dotenv`.

Required configuration:
- `DATABASE_URL`
- `API_KEY`

OpenAI integration:
- `OPENAI_API_KEY`
- `OPENAI_MODEL`

Optional:
- `OPENAI_EMBEDDING_MODEL` (configured for potential OpenAI embedding integration; the current embedding pipeline uses Sentence Transformers locally).

Sensitive values must be stored in the local `.env` file and must never be committed to version control.

## Evaluation

The repository includes an evaluation dataset and tooling for assessing retrieval and answer-generation behavior.

The baseline evaluation report documents:

- Retrieval hit rate and Mean Reciprocal Rank (MRR).
- Answer evaluation and keyword coverage.
- Abstention behavior for questions without sufficient supporting information.
- Known limitations of the evaluation methodology.

**Important:** The reported results are from a small, controlled evaluation dataset. They should not be interpreted as production benchmarks or independent proof of answer correctness.

The current evaluation setup uses a local mock answer-generation mode; the published baseline does not represent real-world performance from a live LLM API.

See [`evaluation_report.md`](evaluation_report.md) for details.

## Observability

The project includes an observability stack composed of:

- **Prometheus:** Collects application metrics through the `/metrics` endpoint.
- **Grafana:** Provides a dashboard interface for monitoring. Dashboard provisioning and configuration are not currently included in the repository.
- **Structured logging:** Records HTTP request information, including methods, endpoints, response status codes, and request duration.

### Metrics Collection

Prometheus is configured with:

- Scrape interval: 15 seconds.
- Evaluation interval: 15 seconds.
- Target: `app:8000`.
- Metrics endpoint: `/metrics`.

The metrics instrumentation tracks HTTP request counts and request duration, providing visibility into application activity and response performance.

## Security Considerations

- Environment-specific configuration is kept outside version control.
- API key authentication and rate limiting are implemented.
- Secrets should be supplied through environment variables.
- This project is a portfolio demonstration and has not been presented as a production-certified system.

### Security

The API implements header-based API key authentication.

- API key authentication through the `X-API-Key` HTTP header.
- Constant-time credential comparison using `secrets.compare_digest()`.
- Environment-based API key configuration.
- HTTP 401 responses for missing or invalid credentials.
- HTTP 503 responses when authentication is not configured.
- FastAPI dependency-based authentication enforcement.

The current implementation uses a shared API key rather than user accounts, OAuth2, or role-based access control.

## Project Goals

This project was developed to explore and demonstrate:

- REST API development with FastAPI.
- Relational and vector database integration.
- Containerized application architecture.
- Retrieval-Augmented Generation workflows.
- Application security fundamentals.
- Monitoring and observability practices.
- Evaluation of retrieval and answer-generation systems.

## Author

**Belsebur**

GitHub: [@Belsebur](https://github.com/Belsebur)

---

*Built as a hands-on software engineering and cloud infrastructure portfolio project.*