<div align="center">

# 🧠 DocMind

**Production-grade RAG system with hybrid retrieval, streaming answers, and cited sources.**

Upload documents, ask questions, get grounded answers with source citations — streamed in real-time.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![LangChain](https://img.shields.io/badge/LangChain-0.2+-1C3C3C?style=flat-square&logo=langchain&logoColor=white)](https://langchain.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5+-FF6F00?style=flat-square)](https://trychroma.com)
[![Groq](https://img.shields.io/badge/Groq-LLaMA%203-F55036?style=flat-square)](https://groq.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](https://opensource.org/licenses/MIT)

[Features](#-features) &bull; [Quick Start](#-quick-start) &bull; [How It Works](#-how-it-works) &bull; [API Reference](#-api-reference) &bull; [Configuration](#-configuration) &bull; [Testing](#-testing) &bull; [Docker](#-docker-deployment)

</div>

---

## ✨ Features

- **Hybrid Retrieval** — Dense embeddings (semantic) + BM25 (keyword) fused via Reciprocal Rank Fusion (RRF) for the best of both worlds
- **Real-Time Streaming** — Token-by-token answer streaming via Groq's high-speed inference (up to 500 tokens/sec)
- **Source Citations** — Every answer includes exact file name, page number, and chunk preview
- **Query Rewriting** — LLM rewrites vague questions before retrieval, improving context recall
- **Multi-Format Support** — Upload PDF, DOCX, DOC, TXT, or Markdown files
- **Persistent Vector Store** — ChromaDB persists embeddings to disk; collections survive restarts
- **RAGAS Evaluation** — Built-in evaluation pipeline with faithfulness, answer relevance, and context metrics
- **Production-Ready API** — FastAPI backend with API key auth, rate limiting, CORS, and structured error handling
- **Docker Deployment** — Multi-stage Dockerfile with non-root user, health checks, and docker-compose orchestration
- **Clean UI** — Polished Streamlit interface with file chips, source cards, and chat export

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Groq API Key** — Get one free at [console.groq.com](https://console.groq.com)

### Option A: Run Locally

```bash
# 1. Clone
git clone https://github.com/yourusername/docmind.git
cd docmind

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# 4a. Launch the chat UI
streamlit run app.py
# → http://localhost:8501

# 4b. Or launch the REST API
uvicorn api.main:app --port 8000 --reload
# → Swagger docs at http://localhost:8000/docs
```

### Option B: Docker

```bash
# Clone & configure
git clone https://github.com/yourusername/docmind.git
cd docmind
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# Build & run both services
docker compose up --build

# Frontend → http://localhost:8501
# API       → http://localhost:8000/docs
```

---

## 🧬 How It Works

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│ PDF / DOCX  │────▶│  Chunking        │────▶│  Embedding      │
│ TXT / MD    │     │  500 tokens      │     │  all-MiniLM-L6  │
└─────────────┘     │  MD5 dedup       │     │  HuggingFace    │
                    └──────────────────┘     └────────┬────────┘
                                                      │
                                              ┌───────▼────────┐
                                              │   ChromaDB     │
                                              │  (persistent)  │
                                              └───────┬────────┘
                                                      │
                    ┌─────────────────────────────────┼──────────────────┐
                    │                                 │                  │
              ┌─────▼─────┐                    ┌──────▼───────┐          │
              │ Dense MMR │                    │  Sparse BM25 │          │
              │ (semantic)│                    │  (keyword)   │          │
              └─────┬─────┘                    └──────┬───────┘          │
                    │                                 │                  │
                    └────────────┬────────────────────┘                  │
                                 │                                        │
                          ┌──────▼───────┐                                │
                          │  RRF Fusion  │◀───────────────────────────────┘
                          └──────┬───────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Query Rewriting       │
                    │   (LLM rewrites query)  │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Groq LLaMA 3          │
                    │   (streaming tokens)    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Cited Answer          │
                    │   + Source Previews     │
                    └─────────────────────────┘
```

---

## 📡 API Reference

### Endpoints

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `POST` | `/api/upload` | Upload files, chunk, embed, and index |
| `POST` | `/api/query` | Ask a question, get cited answer |
| `POST` | `/api/query/stream` | SSE streaming response (token-by-token) |
| `GET` | `/api/collections` | List all indexed collections |
| `GET` | `/api/collections/{name}/stats` | Get collection statistics |
| `DELETE` | `/api/collections/{name}` | Delete a collection |
| `POST` | `/api/evaluate` | Run RAGAS evaluation |
| `GET` | `/api/health` | Health check + loaded collections |

### Quick Examples

```bash
# Upload documents
curl -X POST http://localhost:8000/api/upload \
  -F "files=@research_paper.pdf" \
  -F "files=@notes.docx" \
  -F "collection_name=research"

# Ask a question
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What methodology was used in the study?",
    "collection_name": "research"
  }'

# Stream answer (SSE)
curl -N -X POST http://localhost:8000/api/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "Summarize the key findings", "collection_name": "research"}'

# Check health
curl http://localhost:8000/api/health
```

> **Note:** If `API_KEY` is set in `.env`, include `Authorization: Bearer <your-key>` header for all API requests.

---

## ⚙️ Configuration

All settings are controlled via environment variables (`.env` file):

| Variable | Default | Description |
|:---------|:--------|:------------|
| `GROQ_API_KEY` | — | **Required.** Your Groq API key |
| `API_KEY` | _(empty)_ | Optional API key for endpoint authentication |
| `CORS_ORIGINS` | `localhost:8501` | Comma-separated allowed CORS origins |
| `DEFAULT_MODEL` | `llama-3.1-8b-instant` | Default LLM model |
| `MAX_TOKENS` | `2048` | Max tokens per response |
| `TEMPERATURE` | `0.2` | LLM temperature (0.0–1.0) |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | HuggingFace embedding model |
| `EMBEDDING_DEVICE` | `cpu` | Device for embeddings (`cpu` or `cuda`) |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | ChromaDB persistence directory |
| `CHUNK_SIZE` | `500` | Token chunk size (100–2000) |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `TOP_K` | `5` | Number of chunks to retrieve |
| `MMR_FETCH_K` | `20` | Candidates for MMR diversification |
| `USE_HYBRID` | `true` | Enable BM25 + dense hybrid retrieval |
| `MEMORY_WINDOW` | `5` | Conversation turns to keep in memory |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

See [`.env.example`](.env.example) for the full template.

### Available Models

| Model | Speed | Context | Best For |
|:------|:------|:--------|:---------|
| `llama-3.1-8b-instant` | ⚡ Fastest | 128K | Quick Q&A, real-time chat |
| `llama-3.3-70b-versatile` | 🧠 Smartest | 128K | Complex reasoning, analysis |
| `mixtral-8x7b-32768` | ⚖️ Balanced | 32K | General-purpose tasks |

---

## 📁 Project Layout

```
docmind/
├── app.py                       # Streamlit chat interface
├── api/
│   ├── main.py                  # FastAPI endpoints
│   ├── models.py                # Pydantic request/response schemas
│   ├── dependencies.py          # App state management
│   └── middleware.py            # Auth, rate limiting, logging
├── src/
│   ├── config.py                # Environment-based settings
│   ├── logger.py                # Logging setup
│   ├── security.py              # Input validation & sanitization
│   ├── chains/
│   │   └── qa_chain.py          # RAG chain, BM25, RRF, streaming
│   ├── ingestion/
│   │   └── loader.py            # File parsing + chunking + dedup
│   ├── vectorstore/
│   │   └── embedder.py          # Embedding + ChromaDB operations
│   └── evaluation/
│       └── ragas_eval.py        # RAGAS evaluation metrics
├── pages/
│   ├── 1_Document_Manager.py    # Document management UI
│   └── 2_Evaluation.py          # Evaluation dashboard
├── tests/
│   ├── test_ingestion.py        # Chunking & dedup tests
│   └── test_chain.py            # Retrieval & fusion tests
├── data/
│   └── test_questions.json      # RAGAS evaluation questions
├── Dockerfile                   # Multi-stage build
├── docker-compose.yml           # API + frontend orchestration
├── requirements.txt             # Python dependencies
└── .env.example                 # Environment template
```

---

## 🏗️ Architecture & Design Choices

### Hybrid Retrieval (Dense + BM25 + RRF)

Dense embeddings capture **semantic meaning** ("climate impact" ≈ "global warming effects"), while BM25 catches **exact keyword matches** (product codes, names, technical terms). Reciprocal Rank Fusion merges both ranked lists into a single, stronger ranking.

### Pre-built BM25 Index

The BM25 index is built **once at ingestion time** and cached in memory — not rebuilt on every query. This keeps query latency low even for large document sets.

### Query Rewriting

Before retrieval, the LLM rewrites vague user queries into more precise search terms. For example, *"What about the thing on page 12?"* becomes *"What is discussed on page 12 regarding [topic from chat history]?"*. This significantly improves context recall.

### Streaming via Groq

Groq's LPU inference delivers tokens at **500+ tokens/sec**. The streaming API pipes tokens directly to the UI, so users see the answer forming in real-time — no waiting for the full response.

### Chunk Size 500 / Overlap 50

Empirically tuned to balance **specificity** (smaller chunks = more precise retrieval) against **context** (larger chunks = more surrounding info). 50-token overlap ensures no information falls at chunk boundaries.

### Multi-Stage Docker

The builder stage compiles heavy C extensions (`chromadb`, `sentence-transformers`); the runtime stage is slim with no compiler — smaller image, smaller attack surface. Runs as a non-root user.

---

## 🐳 Docker Deployment

```bash
# Build and start both services
docker compose up --build

# Run in background
docker compose up -d --build

# View logs
docker compose logs -f

# Stop
docker compose down
```

| Service | Port | Description |
|:--------|:-----|:------------|
| `docmind-api` | `8000` | FastAPI backend with Swagger docs |
| `docmind-frontend` | `8501` | Streamlit chat interface |

Both services include health checks and auto-restart (`unless-stopped`).

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=src --cov-report=term-missing
```

Tests cover:

- **Chunking** — Token-based splitting with configurable size and overlap
- **Deduplication** — MD5 hash-based duplicate detection
- **BM25 Retrieval** — Sparse keyword matching
- **RRF Fusion** — Reciprocal Rank Fusion of dense + sparse results

---

## 📊 Evaluation

DocMind includes a built-in RAGAS evaluation pipeline:

```bash
# Via API
curl -X POST http://localhost:8000/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{"collection_name": "research"}'
```

Or use the **Evaluation** page in the Streamlit UI (sidebar → Page 2).

Metrics measured:

- **Faithfulness** — Is the answer grounded in the retrieved context?
- **Answer Relevancy** — Does the answer address the question?
- **Context Precision** — Are the retrieved chunks relevant?
- **Context Recall** — Did retrieval find all necessary information?

> RAGAS dependencies are optional. Uncomment `ragas` and `datasets` in `requirements.txt` to enable.

---

## 🛠️ Tech Stack

| Layer | Technology |
|:------|:-----------|
| LLM Inference | [Groq](https://groq.com) (LLaMA 3.1 / 3.3 / Mixtral) |
| Embeddings | [HuggingFace](https://huggingface.co) `all-MiniLM-L6-v2` |
| Vector Database | [ChromaDB](https://trychroma.com) (persistent) |
| Framework | [LangChain](https://langchain.com) |
| Backend API | [FastAPI](https://fastapi.tiangolo.com) + Uvicorn |
| Frontend | [Streamlit](https://streamlit.io) |
| Evaluation | [RAGAS](https://docs.ragas.io) |
| Containerization | [Docker](https://docker.com) + docker-compose |

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/amazing-feature`
3. **Commit** your changes: `git commit -m 'Add amazing feature'`
4. **Push** to the branch: `git push origin feature/amazing-feature`
5. **Open** a Pull Request

### Guidelines

- Follow the existing code style (enforced by `pytest` tests)
- Add tests for any new functionality
- Update documentation as needed
- Keep PRs focused and well-described

---

## 📝 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with LangChain, ChromaDB, Groq, and HuggingFace embeddings.**

⭐ Star this repo if you find it useful!

</div>
