# Engineering Brain

Engineering Brain is a retrieval-augmented generation (RAG) platform that allows engineering organizations to search across design docs, Jira tickets, Confluence pages, and API specifications. It enforces tenant-aware permissions, produces cited answers, and offers a pluggable vector store implementation (Pinecone or Weaviate).

## Features

- 🔐 Multi-tenant authentication with OIDC + JWT and group-based filtering.
- 🔎 Hybrid dense + sparse retrieval with reranking and citation formatting.
- 📦 Ingestion pipelines for Git-based docs, Confluence pages, Jira issues, and API specs.
- 📊 Observability hooks with LangSmith tracing and Prometheus counters.
- ✅ Evaluation harness using RAGAS metrics for regression detection.
- 🧱 Modular architecture so you can swap vector stores, rerankers, and guardrails.

## Repository structure

```text
api/            FastAPI application exposing the `/ask` endpoint
core/           Shared config, logging, and utilities (auth guards, secret scrubbers)
ingest/         Data ingestion pipelines for docs, Confluence, Jira, API specs
rag/            Prompting, pipeline graph, and evaluators
retrieval/      Vector store abstractions and search helpers
scripts/        Command-line utilities (e.g., evaluation)
tests/          Unit tests and fixtures
```

## Getting started

### 1. Prerequisites

- Python 3.11+
- Poetry **or** pip
- Docker (optional but recommended for local dependencies such as Postgres/Weaviate)

### 2. Environment variables

Create a `.env` file with the required variables:

```env
# OpenAI
OPENAI_API_KEY=sk-...

# Vector stores (set one)
PINECONE_API_KEY=pc-...
PINECONE_INDEX=eng-brain
USE_WEAVIATE=0
WEAVIATE_URL=http://localhost:8080
WEAVIATE_API_KEY=

# Database + storage
DB_URL=postgresql://postgres:postgres@localhost:5432/eng_brain
S3_ENDPOINT=
S3_BUCKET=
S3_ACCESS_KEY=
S3_SECRET_KEY=

# Auth
OIDC_ISSUER=https://your-idp
OIDC_AUDIENCE=eng-brain
OIDC_JWKS_URL=https://your-idp/.well-known/jwks.json

# Atlassian (Confluence + Jira)
ATLASSIAN_BASE=https://your-domain.atlassian.net
ATLASSIAN_USER=bot@your-domain
ATLASSIAN_TOKEN=...

# Observability
LANGCHAIN_PROJECT=eng-brain
PROMETHEUS_PORT=9000
```

### 3. Install dependencies

```bash
poetry install
# or
pip install -r requirements.txt
```

### 4. Run local services (optional)

```bash
docker compose up postgres weaviate
```

### 5. Launch the API

```bash
poetry run uvicorn api.app:app --reload
# or
uvicorn api.app:app --reload
```

The API will be available at `http://localhost:8000`. Use `/ask` to query the brain once you have ingested data. Provide the
question and optional `history` (a list of `[user, assistant]` pairs) in the JSON body.

### 6. Ingest sample data

```bash
poetry run python ingest/cli.py load-git --repo https://github.com/your-org/your-repo.git \
  --tenant-id mtn --groups eng,vod

poetry run python ingest/cli.py load-confluence --space ENG --tenant-id mtn --groups eng,vod

poetry run python ingest/cli.py load-jira --project VOD --tenant-id mtn --groups eng,vod
```

### 7. Evaluate

```bash
poetry run python scripts/run_ragas_eval.py --fixture fixtures/sample_corpus
```

## Deployment

1. Provide the environment variables via your secret manager.
2. Build the container:

   ```bash
   docker build -t eng-brain-api .
   ```

3. Deploy to your compute platform (Kubernetes, ECS, etc.).
4. Point the UI (Next.js) to the `/ask` endpoint with the same OIDC provider.

## Testing

```bash
poetry run pytest
```

## License

MIT
