# DocMind

Full-stack RAG (Retrieval-Augmented Generation) system with a FastAPI backend and Streamlit frontend. Upload documents, ask questions, get cited answers streamed in real-time.

Built with LangChain, ChromaDB, Groq (LLaMA 3), and HuggingFace embeddings.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## How It Works

```
PDF/DOCX/TXT  -->  Chunking (500 tokens, MD5 dedup)
                        |
                   Embedding (all-MiniLM-L6-v2)
                        |
                   ChromaDB (persistent)
                        |
              +-------- | --------+
              |                   |
         Dense (MMR)        Sparse (BM25)
              |                   |
              +--- RRF Fusion ---+
                        |
                  Query Rewriting
                        |
              Groq LLaMA 3 (streaming)
                        |
                  Cited Answer + Sources
```

## Getting Started

```bash
git clone https://github.com/yourusername/docmind.git
cd docmind
pip install -r requirements.txt
cp .env.example .env   # add your GROQ_API_KEY
```

### Run the Chat UI

```bash
streamlit run app.py
```
Opens at http://localhost:8501

### Run the REST API

```bash
uvicorn api.main:app --port 8000 --reload
```
Swagger docs at http://localhost:8000/docs

### Docker

```bash
docker compose up --build
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload files, returns chunk stats |
| POST | `/api/query` | Question answering with sources |
| POST | `/api/query/stream` | SSE streaming response |
| GET | `/api/collections` | List indexed collections |
| GET | `/api/collections/{name}/stats` | Collection details |
| DELETE | `/api/collections/{name}` | Remove a collection |
| POST | `/api/evaluate` | RAGAS evaluation |
| GET | `/api/health` | Status check |

### Quick Example

```bash
# upload
curl -X POST http://localhost:8000/api/upload \
  -F "files=@paper.pdf" \
  -F "collection_name=research"

# query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What methodology was used?", "collection_name": "research"}'
```

---

## Project Layout

```
.
├── app.py                  # Streamlit chat interface
├── api/
│   ├── main.py             # FastAPI endpoints
│   ├── models.py           # Pydantic schemas
│   └── dependencies.py     # App state management
├── src/
│   ├── config.py           # Environment-based settings
│   ├── logger.py           # Logging setup
│   ├── chains/
│   │   └── qa_chain.py     # RAG chain, BM25, RRF, streaming
│   ├── ingestion/
│   │   └── loader.py       # File parsing + chunking
│   ├── vectorstore/
│   │   └── embedder.py     # Embedding + ChromaDB
│   └── evaluation/
│       └── ragas_eval.py   # RAGAS metrics
├── pages/
│   ├── 1_Document_Manager.py
│   └── 2_Evaluation.py
├── tests/
│   ├── test_ingestion.py
│   └── test_chain.py
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Design Choices

- **Hybrid retrieval**: Dense embeddings catch semantic meaning, BM25 catches exact keywords. Fused via Reciprocal Rank Fusion.
- **Pre-built BM25 index**: Built once at ingestion time and cached. Not rebuilt per query.
- **Query rewriting**: The LLM rewrites vague queries before retrieval, improving context recall significantly.
- **Streaming**: Groq's streaming API pipes tokens directly to the UI. No waiting for full generation.
- **Chunk size 500 / overlap 50**: Empirically balances specificity vs. surrounding context.
- **Multi-stage Docker**: Compiler in build stage only. Runtime image is slim.

---

## Configuration

All settings in `.env`:

```env
GROQ_API_KEY=gsk_...
DEFAULT_MODEL=llama-3.1-8b-instant
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K=5
USE_HYBRID=true
LOG_LEVEL=INFO
```

See `.env.example` for the full list.

---

## Testing

```bash
pytest tests/ -v
```

19 tests covering chunking, deduplication, BM25 retrieval, and rank fusion.

---

## Stack

| Layer | Tech |
|-------|------|
| LLM | Groq (LLaMA 3.1 / 3.3 / Mixtral) |
| Embeddings | all-MiniLM-L6-v2 via HuggingFace |
| Vector DB | ChromaDB |
| Framework | LangChain |
| API | FastAPI + Uvicorn |
| UI | Streamlit |
| Evaluation | RAGAS |
| Deploy | Docker |

---

## License

MIT
