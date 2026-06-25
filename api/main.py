import os
import sys
import time
import json
import logging
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.models import (
    QueryRequest,
    QueryResponse,
    UploadConfig,
    UploadResponse,
    CollectionStats,
    HealthResponse,
    ErrorResponse,
    EvalRequest,
    SourceDocument,
)
from api.dependencies import app_state
from api.middleware import (
    APIKeyMiddleware,
    RateLimitMiddleware,
    RequestLoggingMiddleware,
    global_exception_handler,
    http_exception_handler,
    value_error_handler,
)
from src.security import (
    sanitize_collection_name,
    sanitize_filename,
    validate_file_extension,
    validate_file_size,
    validate_file_count,
)

logger = logging.getLogger(__name__)

# --- App Setup ---
app = FastAPI(
    title="DocMind API",
    description="Production-grade RAG API with hybrid retrieval, streaming, and evaluation.",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

_cors_origins = os.getenv("CORS_ORIGINS", "").strip()
if _cors_origins:
    _origins = [o.strip() for o in _cors_origins.split(",") if o.strip()]
else:
    _origins = ["http://localhost:8501", "http://127.0.0.1:8501"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

_api_key = os.getenv("API_KEY", "").strip()
app.add_middleware(APIKeyMiddleware, api_key=_api_key or None)
app.add_middleware(RateLimitMiddleware, max_requests=60, window_seconds=60)
app.add_middleware(RequestLoggingMiddleware)

app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(ValueError, value_error_handler)


# --- Health ---
@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API health and list loaded collections."""
    return HealthResponse(
        status="healthy",
        version="1.1.0",
        model=os.getenv("DEFAULT_MODEL", "llama-3.1-8b-instant"),
        collections=list(app_state.vectorstores.keys()),
    )


# --- Upload & Process ---
@app.post("/api/upload", response_model=UploadResponse, tags=["Documents"])
async def upload_documents(
    files: List[UploadFile] = File(..., description="PDF, DOCX, or TXT files"),
    collection_name: str = Query(default="default"),
    chunk_size: int = Query(default=500, ge=100, le=2000),
    chunk_overlap: int = Query(default=50, ge=0, le=200),
):
    """
    Upload documents, chunk them, embed, and index into a collection.
    Returns ingestion statistics.
    """
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not configured")

    validate_file_count(len(files))
    collection_name = sanitize_collection_name(collection_name)

    from src.ingestion.loader import load_documents_from_files, chunk_documents
    from src.vectorstore.embedder import build_vectorstore, get_retriever
    from src.chains.qa_chain import build_qa_chain, build_streaming_llm, BM25Index

    class FakeUploadedFile:
        """Adapter to match Streamlit's UploadedFile interface."""
        def __init__(self, name, content):
            self.name = name
            self._content = content

        def read(self):
            return self._content

        def seek(self, pos):
            pass

    fake_files = []
    for f in files:
        content = await f.read()
        validate_file_size(content)
        safe_name = sanitize_filename(f.filename or "unknown")
        validate_file_extension(safe_name)
        fake_files.append(FakeUploadedFile(safe_name, content))

    # Load
    raw_docs, load_stats = load_documents_from_files(fake_files)
    if not raw_docs:
        raise HTTPException(status_code=400, detail="No documents could be loaded. Check file formats.")

    # Chunk
    chunks, chunk_stats = chunk_documents(raw_docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    # Embed & store
    vectorstore = build_vectorstore(chunks, collection_name=collection_name)
    retriever = get_retriever(vectorstore, k=5, fetch_k=20)

    # Build chain
    chain, llm = build_qa_chain(retriever)
    streaming_llm = build_streaming_llm()

    # Build BM25 index
    bm25_index = BM25Index(chunks)

    # Store in app state
    app_state.vectorstores[collection_name] = vectorstore
    app_state.retrievers[collection_name] = retriever
    app_state.chains[collection_name] = chain
    app_state.llms[collection_name] = llm
    app_state.streaming_llms[collection_name] = streaming_llm
    app_state.bm25_indices[collection_name] = bm25_index
    app_state.all_docs[collection_name] = chunks
    app_state.ingestion_stats[collection_name] = {**load_stats, **chunk_stats}

    logger.info(f"Indexed {chunk_stats['unique_chunks']} chunks into '{collection_name}'")

    return UploadResponse(
        status="success",
        files_loaded=load_stats["files_loaded"],
        total_chunks=chunk_stats["unique_chunks"],
        duplicates_removed=chunk_stats["duplicates_removed"],
        collection_name=collection_name,
        errors=load_stats.get("errors", []),
    )


# --- Query ---
@app.post("/api/query", response_model=QueryResponse, tags=["Query"])
async def query_documents(req: QueryRequest):
    """
    Ask a question against a document collection.
    Returns grounded answer with source citations.
    """
    collection = req.collection_name

    # Ensure collection is loaded
    if not app_state.has_collection(collection):
        app_state.get_or_load_collection(collection)
        if not app_state.has_collection(collection):
            raise HTTPException(status_code=404, detail=f"Collection '{collection}' not found. Upload documents first.")

    # Ensure chain is built
    if collection not in app_state.chains:
        success = app_state.build_chain_for_collection(
            collection,
            model_name=req.model_name,
            temperature=req.temperature,
        )
        if not success:
            raise HTTPException(status_code=500, detail="Failed to build QA chain")

    from src.chains.qa_chain import run_query

    start = time.time()
    result = run_query(
        chain=app_state.chains[collection],
        llm=app_state.llms[collection],
        query=req.question,
        all_docs=app_state.all_docs.get(collection, []),
        use_hybrid=req.use_hybrid,
        bm25_index=app_state.bm25_indices.get(collection),
    )
    latency = (time.time() - start) * 1000

    sources = [
        SourceDocument(
            filename=s["filename"],
            page=str(s["page"]),
            chunk_index=str(s["chunk_index"]),
            preview=s["preview"],
        )
        for s in result["sources"]
    ]

    return QueryResponse(
        answer=result["answer"],
        sources=sources,
        rewritten_query=result["rewritten_query"],
        num_sources=len(sources),
        model=req.model_name,
        latency_ms=round(latency, 1),
    )


# --- Streaming Query ---
@app.post("/api/query/stream", tags=["Query"])
async def query_documents_stream(req: QueryRequest):
    """
    Stream answer tokens as Server-Sent Events (SSE).
    Use this for real-time UI rendering.
    """
    collection = req.collection_name

    if not app_state.has_collection(collection):
        app_state.get_or_load_collection(collection)
        if not app_state.has_collection(collection):
            raise HTTPException(status_code=404, detail=f"Collection '{collection}' not found.")

    if collection not in app_state.streaming_llms:
        app_state.build_chain_for_collection(collection, model_name=req.model_name, temperature=req.temperature)

    from src.chains.qa_chain import run_streaming_query

    result = run_streaming_query(
        llm=app_state.streaming_llms[collection],
        retriever=app_state.retrievers[collection],
        query=req.question,
        all_docs=app_state.all_docs.get(collection, []),
        use_hybrid=req.use_hybrid,
        bm25_index=app_state.bm25_indices.get(collection),
    )

    def event_generator():
        try:
            sources_data = json.dumps(result["sources"])
            yield f"event: sources\ndata: {sources_data}\n\n"
            yield f"event: rewrite\ndata: {json.dumps(result['rewritten_query'])}\n\n"

            for token in result["stream"]:
                yield f"data: {json.dumps(token)}\n\n"

            yield "event: done\ndata: [DONE]\n\n"
        except Exception as e:
            logger.error(f"Streaming error: {e}", exc_info=True)
            yield f"event: error\ndata: {json.dumps(str(e))}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# --- Collections ---
@app.get("/api/collections", tags=["Collections"])
async def list_collections():
    """List all loaded collections."""
    collections = []
    for name, vs in app_state.vectorstores.items():
        if vs:
            from src.vectorstore.embedder import get_collection_stats
            stats = get_collection_stats(vs)
            collections.append({
                "name": name,
                "total_chunks": stats["total_chunks"],
            })
    return {"collections": collections}


@app.get("/api/collections/{name}/stats", response_model=CollectionStats, tags=["Collections"])
async def collection_stats(name: str):
    """Get statistics for a specific collection."""
    if not app_state.has_collection(name):
        app_state.get_or_load_collection(name)
        if not app_state.has_collection(name):
            raise HTTPException(status_code=404, detail=f"Collection '{name}' not found")

    from src.vectorstore.embedder import get_collection_stats
    stats = get_collection_stats(app_state.vectorstores[name])
    ing_stats = app_state.ingestion_stats.get(name, {})

    return CollectionStats(
        collection_name=name,
        total_chunks=stats["total_chunks"],
        files_loaded=ing_stats.get("files_loaded", 0),
    )


@app.delete("/api/collections/{name}", tags=["Collections"])
async def delete_collection(name: str):
    """Delete a collection and free memory."""
    from src.vectorstore.embedder import delete_collection as del_col

    try:
        del_col(name)
    except Exception:
        pass

    app_state.clear_collection(name)
    return {"status": "deleted", "collection": name}


# --- Evaluation ---
@app.post("/api/evaluate", tags=["Evaluation"])
async def run_evaluation(req: EvalRequest):
    """Run RAGAS evaluation on a collection."""
    collection = req.collection_name

    if not app_state.has_collection(collection):
        raise HTTPException(status_code=404, detail=f"Collection '{collection}' not found")

    if collection not in app_state.chains:
        app_state.build_chain_for_collection(collection)

    from src.evaluation.ragas_eval import run_ragas_evaluation

    scores = run_ragas_evaluation(
        chain=app_state.chains[collection],
        llm=app_state.llms[collection],
        test_questions_path=req.test_questions_path,
    )

    if "error" in scores:
        raise HTTPException(status_code=500, detail=scores["error"])

    return scores


# --- Run ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
