# Enterprise RAG Agent

A containerized Retrieval-Augmented Generation (RAG) application built with **FastAPI, PostgreSQL, pgvector, Sentence Transformers, and Docker Compose**.

The project provides document ingestion, local vector embeddings, semantic retrieval, context-grounded answer generation, source validation, evaluation tooling, a web chat interface, and application observability.

It is designed as a hands-on software engineering portfolio project demonstrating backend development, database integration, AI application architecture, containerization, security fundamentals, and monitoring.

## Video Demonstration

A complete walkthrough of the Enterprise RAG Agent, covering its architecture, document ingestion, semantic search, RAG pipeline, security considerations, evaluation, and deployment strategy.

**[Watch the Technical Demonstration](https://youtu.be/YvgCVtoO9SY)**

---

## Table of Contents

- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Features](#features)
- [RAG Pipeline](#rag-pipeline)
- [Database Design](#database-design)
- [Installation and Setup](#installation-and-setup)
- [Accessing the Application](#accessing-the-application)
- [Using the API](#using-the-api)
- [Evaluation Framework](#evaluation-framework)
- [Observability](#observability)
- [Running Tests](#running-tests)
- [Configuration Reference](#configuration-reference)
- [Troubleshooting](#troubleshooting)
- [Security Considerations](#security-considerations)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Author](#author)

---

## Architecture

The application follows a containerized architecture with separate services for the API, database, and monitoring stack.

![Enterprise RAG Agent Architecture](docs/architecture-diagram.png)

### Docker Compose Services

| Service | Container | Purpose |
|---|---|---|
| Application | `enterprise-rag-app` | FastAPI backend and frontend |
| Database | `enterprise-rag-db` | PostgreSQL with pgvector |
| Prometheus | `enterprise-rag-prometheus` | Metrics collection |
| Grafana | `enterprise-rag-grafana` | Monitoring interface |

---

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL 17, pgvector |
| ORM | SQLAlchemy |
| Embeddings | Sentence Transformers |
| Embedding Model | `paraphrase-multilingual-MiniLM-L12-v2` |
| LLM Integration | OpenAI Responses API |
| AI Output Validation | Pydantic, JSON Schema |
| Frontend | HTML, CSS, JavaScript |
| Containers | Docker, Docker Compose |
| Monitoring | Prometheus, Grafana |
| Testing | Pytest |
| Evaluation | Custom retrieval and answer evaluation scripts |
| Version Control | Git, GitHub |

---

## Features

### Document Management

- Document ingestion through the API.
- Support for PDF, DOCX, and TXT files.
- File validation before extraction.
- Document metadata and content-hash tracking.
- Text extraction and chunking.
- Page-level tracking for PDF documents.
- Duplicate detection using SHA-256 hashes.

### Semantic Search

- Local embedding generation.
- Vector storage with pgvector.
- Cosine-distance-based similarity search.
- Configurable similarity thresholds.
- Duplicate-result filtering.
- Maximum of two chunks per document.
- Configurable retrieval limit.

### Retrieval-Augmented Generation

- Context-grounded question answering.
- Integration with the OpenAI Responses API.
- Structured JSON responses.
- Source attribution and validation.
- Unsupported-answer handling.
- Protection against references to sources outside the retrieved context.

### Frontend

- Web-based chat interface.
- Question submission to the backend.
- Display of generated answers.
- Support status and source information.
- Retrieved document information and similarity scores.

### Security

- API key authentication.
- Constant-time credential comparison.
- Environment-based secrets.
- Request rate limiting.
- Input and output validation.

### Observability

- Prometheus metrics endpoint.
- Grafana monitoring interface.
- HTTP request metrics.
- Structured application logging.
- Docker health checks.

### Evaluation

- Dataset-based retrieval evaluation.
- Hit Rate, MRR, Precision@K, Recall@K, and F1.
- Similarity-threshold comparison.
- Unanswerable-question evaluation.
- Answer evaluation tooling.

---

## RAG Pipeline

The application implements the following workflow:

1. **Document ingestion:** Files are validated, extracted, and divided into text chunks.
2. **Embedding generation:** Sentence Transformers generates vector representations locally.
3. **Vector storage:** Embeddings are stored in PostgreSQL using pgvector.
4. **Semantic retrieval:** The user's question is embedded and compared against stored document chunks.
5. **Context construction:** Relevant chunks are assembled into the context for answer generation.
6. **Answer generation:** The OpenAI Responses API receives the question and retrieved context.
7. **Source validation:** The generated response is checked against the retrieved source identifiers.
8. **Response delivery:** The API returns the answer, support status, and source information.

### Embedding Generation

Embeddings are generated locally using Sentence Transformers.

| Setting | Value |
|---|---|
| Model | `paraphrase-multilingual-MiniLM-L12-v2` |
| Dimensions | 384 |
| Execution | CPU |
| Normalization | Enabled |
| Provider | Local inference |

The embedding pipeline does not require an external embedding API.

### Semantic Retrieval

The retrieval layer uses PostgreSQL and pgvector.

Key characteristics:

- Cosine distance through the pgvector `<=>` operator.
- Configurable minimum similarity threshold.
- SQL-level duplicate filtering.
- Content normalization.
- Maximum of two chunks per document.
- Retrieval limit between 1 and 20 results.

### Answer Generation

The OpenAI integration uses the Responses API with structured JSON output.

The expected response contains:

- `answer`: generated response.
- `supported`: whether the retrieved context supports the answer.
- `used_sources`: identifiers of the sources used.

Validation rules include:

- Supported answers must reference valid retrieved sources.
- Unsupported answers must not contain source references.
- Source identifiers must belong to the retrieved context.
- Invalid response structures are rejected.

**Note:** OpenAI API access requires a valid API key and may incur usage costs. Embedding generation and semantic retrieval run locally.

---

## Database Design

The application uses PostgreSQL 17 with the pgvector extension.

### Documents

Stores document metadata, including:

- Document identifier.
- Filename.
- Content type.
- SHA-256 content hash.
- File size.
- Page count.
- Creation and update timestamps.

### Document Chunks

Stores extracted document content and its associated vector representation.

- Document relationship.
- Chunk index.
- Page number.
- Extracted text.
- 384-dimensional embedding.

### Database Features

- SQLAlchemy ORM.
- PostgreSQL foreign-key relationships.
- Cascading document deletion.
- Unique content hashes for duplicate detection.
- pgvector vector storage.
- Transaction management.

### Document Chunking

Default configuration:

| Setting | Value |
|---|---|
| Chunk size | 1,000 words |
| Overlap | 150 words |

Chunk boundaries consider paragraphs and sentences to preserve contextual continuity.

---
# User Interface

## Dashboard

Main interface of the Enterprise RAG Agent, providing access to document management and AI-powered question answering.

![Application Dashboard](docs/images/dashboard.jpg)

## Document Upload

Upload PDF, DOCX, and TXT files to make their content available for processing and semantic retrieval. The application validates file types and enforces a maximum upload size of 10 MB.

![Upload Documents](docs/images/document-upload.jpg)

## Uploaded Documents

View the documents stored in the system and manage the available knowledge base used by the RAG pipeline.

![Uploaded Documents](docs/images/document-list.jpg)

## AI Powered Document Question Answering

Ask questions about uploaded documents. The assistant retrieves relevant document chunks using semantic search and generates context-grounded answers with source references.

![AI-Powered-QuestionAnswering](docs/images/chat-interface.jpg)

# Installation and Setup

This section explains how to run the application on a new machine using Docker Compose.

## Prerequisites

Install the following software:

| Requirement | Purpose |
|---|---|
| Git | Clone the repository |
| Docker Desktop | Run containers on Windows |
| Docker Engine | Run containers on Linux |
| Docker Compose v2 | Orchestrate services |
| OpenAI API key | Enable answer generation |

Docker Desktop includes Docker Compose on supported Windows and macOS installations.

**No local Python installation is required to run the application through Docker Compose.**

For local development and testing, Python 3.11 is recommended.

## 1. Clone the Repository

```bash
git clone https://github.com/Belsebur/enterprise-rag-agent.git

cd enterprise-rag-agent
```

## 2. Configure Environment Variables

Create a local environment file from the example:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Open `.env` and configure the required values.

Example configuration:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=your_supported_openai_model
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

DATABASE_URL=postgresql+psycopg://rag_user:replace_with_a_secure_password@postgres:5432/enterprise_rag
API_KEY=replace_with_a_long_random_api_key
POSTGRES_PASSWORD=replace_with_a_secure_password
```

Configure each variable according to your environment:

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | API key used for OpenAI answer generation. |
| `OPENAI_MODEL` | OpenAI model selected for answer generation. |
| `OPENAI_EMBEDDING_MODEL` | Embedding model setting. The current retrieval pipeline generates embeddings locally with Sentence Transformers; confirm whether this setting is used by your active configuration before changing it. |
| `DATABASE_URL` | PostgreSQL connection string used by the application. |
| `API_KEY` | Shared API key required by protected endpoints. |
| `POSTGRES_PASSWORD` | Password used by the PostgreSQL container. |

Important:

- Use the same password in `POSTGRES_PASSWORD` and in the password portion of `DATABASE_URL`.
- When running through Docker Compose, use `postgres` as the database hostname, not `localhost`.
- Configure a valid OpenAI API key and a model supported by your account.
- Keep `.env` local and never commit it to GitHub.
- Do not share API keys or database credentials.

## 3. Build and Start the Application

From the project root:

```bash
docker compose up --build -d
```

This command:

- Builds the application image.
- Creates the required containers.
- Starts PostgreSQL.
- Starts the FastAPI application.
- Starts Prometheus and Grafana.
- Creates persistent database storage.

The first build may take several minutes because the embedding model and Python dependencies must be installed.

## 4. Verify the Containers

Run:

```bash
docker compose ps
```

The application and database should be running, and the database should report a healthy status.

Check application logs:

```bash
docker compose logs -f app
```

Check database logs:

```bash
docker compose logs -f postgres
```

Press `Ctrl + C` to stop following the logs. This does not stop the containers.

## 5. Verify Application Health

**PowerShell:**

```powershell
Invoke-RestMethod http://localhost:8000/health
```

**Linux / macOS:**

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "enterprise-rag-agent"
}
```

If the health endpoint responds successfully, the application is running.

---

## Accessing the Application

Once the containers are running, the following services are available locally.

| Component | URL |
|---|---|
| Web Interface | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |
| Prometheus Metrics | http://localhost:8000/metrics |
| Prometheus UI | http://localhost:9090 |
| Grafana UI | http://localhost:3000 |

The PostgreSQL service is exposed locally on:

```text
127.0.0.1:5432
```

Published service ports are bound to localhost in the Docker Compose configuration.

---

## Using the API

The interactive Swagger documentation is available at:

http://localhost:8000/docs

Protected endpoints require API key authentication through the `X-API-Key` header.

Example:

```http
X-API-Key: your_api_key
```

### Typical Workflow

1. Start the Docker Compose services.
2. Open the Swagger documentation.
3. Upload a supported document.
4. Generate embeddings for document chunks.
5. Submit a question through the chat interface or API.
6. Inspect the generated answer and source references.

The document ingestion, embedding generation, and question-answering stages are separate operations.

---

## Evaluation Framework

The repository includes an evaluation dataset and scripts under the `evaluation/` directory.

```text
evaluation/
├── evaluation_dataset.json
├── evaluate_answers.py
└── evaluate_retrieval.py
```

### Retrieval Evaluation

The retrieval evaluator measures how effectively the system retrieves expected documents.

Implemented metrics:

| Metric | Description |
|---|---|
| Hit Rate@K | Percentage of answerable questions with at least one relevant result |
| MRR | Mean Reciprocal Rank of the first relevant result |
| Precision@K | Proportion of retrieved results considered relevant |
| Recall@K | Proportion of expected relevant documents retrieved |
| F1 | Harmonic mean of aggregate precision and recall |

The evaluator also compares retrieval behavior across different minimum similarity thresholds.

Current tested thresholds:

```text
0.30
0.40
0.50
0.60
```

The evaluation includes answerable and unanswerable questions.

### Current Experimental Results

In the current eight-question dataset, a similarity threshold of `0.30` produced the strongest overall retrieval results among the tested thresholds.

| Threshold | Hit Rate@5 | MRR | Precision@5 | Recall@5 | F1@5 |
|---|---:|---:|---:|---:|---:|
| 0.30 | 100% | 0.833 | 20% | 66.67% | 30.77% |
| 0.40 | 50% | 0.417 | 10% | 33.33% | 15.38% |
| 0.50 | 16.67% | 0.167 | 3.33% | 16.67% | 5.56% |
| 0.60 | 16.67% | 0.167 | 3.33% | 16.67% | 5.56% |

**Important evaluation limitations:**

- The dataset currently contains only eight questions.
- These results are experimental, not production benchmarks.
- The best threshold among the tested values is not necessarily the globally optimal threshold.
- Semantically similar results can still be irrelevant to a particular question.
- Retrieval similarity alone does not establish whether a question is answerable.

The F1 value shown is calculated from aggregate precision and recall.

### Answer Evaluation

The answer evaluation tooling checks generated-answer behavior against the evaluation dataset, including answer support and expected information.

The current answer evaluation uses a mock-based evaluation mode. Its results must not be interpreted as measured performance of a live LLM.

---

## Observability

The application includes Prometheus and Grafana.

### Prometheus

Prometheus collects metrics from the application.

Configuration:

| Setting | Value |
|---|---|
| Scrape interval | 15 seconds |
| Evaluation interval | 15 seconds |
| Target | `app:8000` |
| Metrics endpoint | `/metrics` |

### Grafana

Grafana provides the monitoring interface.

Access:

http://localhost:3000

Dashboard provisioning and configuration are not currently included in the repository.

### Application Metrics

The application exposes HTTP request metrics, including:

- Request counts.
- HTTP methods and endpoints.
- Response status codes.
- Request duration.

---

## Running Tests

For local development, create a Python 3.11 virtual environment and install the project dependencies.

**Windows PowerShell:**

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the test suite from the project root:

```bash
python -m pytest -v
```

The test suite covers application components such as:

- Authentication.
- Chat security.
- Document security.
- OpenAI response validation.
- RAG service behavior.
- Retrieval security.
- Search security.
- Vector security.

The project has previously passed 58 tests. This is a historical result, not a guarantee that every future version will produce the same result.

---

## Configuration Reference

The following variables are used by the application and Docker Compose configuration.

| Variable | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | PostgreSQL database password |
| `DATABASE_URL` | SQLAlchemy database connection string |
| `API_KEY` | Shared API authentication key |
| `OPENAI_API_KEY` | OpenAI API authentication |
| `OPENAI_MODEL` | Model used for answer generation |
| `OPENAI_EMBEDDING_MODEL` | Embedding model setting; current retrieval embeddings are generated locally with Sentence Transformers |

Check `.env.example` for the exact configuration expected by the current repository version.

---

## Stopping and Restarting the Application

Stop containers:

```bash
docker compose down
```

This stops and removes the containers but preserves named Docker volumes.

Restart the application:

```bash
docker compose up -d
```

Rebuild the application after code changes:

```bash
docker compose up --build -d app
```

View running containers:

```bash
docker compose ps
```

Follow application logs:

```bash
docker compose logs -f app
```

### Removing Persistent Data

To remove the containers and their associated named volumes:

```bash
docker compose down -v
```

**Warning:** This permanently deletes the persistent PostgreSQL data stored in those Docker volumes. Use this only when you intentionally want to reset the database.

---

## Troubleshooting

### Application does not start

Inspect the application logs:

```bash
docker compose logs app
```

Verify that the required environment variables exist in `.env`.

### Database connection errors

Check PostgreSQL:

```bash
docker compose ps
```

Inspect database logs:

```bash
docker compose logs postgres
```

Verify that `DATABASE_URL` uses the correct database hostname (`postgres`) when connecting from inside Docker Compose.

### OpenAI authentication or generation errors

Verify:

- `OPENAI_API_KEY` is valid.
- `OPENAI_MODEL` references a model available to your account.
- The application container received the updated environment configuration.

After modifying environment variables, recreate the application container:

```bash
docker compose up -d --force-recreate app
```

### Port already in use

If a required port is occupied, inspect the Docker Compose port mappings and the process currently using that port.

### Application image changes are not reflected

Rebuild the image and recreate the application:

```bash
docker compose up --build -d app
```

---

## Security Considerations

The application includes several security mechanisms:

- Header-based API key authentication through `X-API-Key`.
- Constant-time credential comparison using `secrets.compare_digest()`.
- Environment-based secret configuration.
- HTTP 401 responses for missing or invalid credentials.
- HTTP 503 responses when authentication is not configured.
- FastAPI dependency-based authentication enforcement.
- Request rate limiting.
- Input and generated-response validation.
- Localhost-bound published service ports.

The current authentication model uses a shared API key. It does not implement individual user accounts, OAuth2, or role-based access control.

This is a portfolio and development project, not a production-certified enterprise deployment. A production deployment would require additional security, access control, secret management, infrastructure hardening, and operational validation.

---

## Limitations and Future Improvements

Potential next steps include:

- Expand the evaluation dataset with more questions and paraphrases.
- Evaluate retrieval across larger document collections.
- Improve answerability detection and evidence validation.
- Add more detailed LLM evaluation using real model responses.
- Implement automated dashboard provisioning in Grafana.
- Improve frontend document management.
- Add more comprehensive integration and end-to-end tests.
- Introduce user-level authentication and authorization.
- Add CI/CD workflows for automated testing and image builds.
- Improve deployment documentation for cloud environments.

---

## Author

**Belsebur**

GitHub: [@Belsebur](https://github.com/Belsebur)

Repository: [enterprise-rag-agent](https://github.com/Belsebur/enterprise-rag-agent)

---

*Built as a hands-on software engineering and AI infrastructure portfolio project.*
