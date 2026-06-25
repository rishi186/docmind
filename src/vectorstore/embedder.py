import functools
import os
from typing import List, Optional

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever

from src.security import sanitize_collection_name

PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)


@functools.lru_cache(maxsize=1)
def _get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def build_vectorstore(
    chunks: List[Document],
    collection_name: str = "default",
    batch_size: int = 64,
) -> Chroma:
    collection_name = sanitize_collection_name(collection_name)
    embeddings = _get_embeddings()
    persist_path = os.path.join(PERSIST_DIR, collection_name)

    all_batches = [
        chunks[i : i + batch_size] for i in range(0, len(chunks), batch_size)
    ]

    vectorstore = None
    for batch in all_batches:
        if vectorstore is None:
            vectorstore = Chroma.from_documents(
                documents=batch,
                embedding=embeddings,
                persist_directory=persist_path,
                collection_name=collection_name,
            )
        else:
            vectorstore.add_documents(batch)

    vectorstore.persist()
    return vectorstore


def load_vectorstore(collection_name: str = "default") -> Optional[Chroma]:
    collection_name = sanitize_collection_name(collection_name)
    persist_path = os.path.join(PERSIST_DIR, collection_name)
    if not os.path.exists(persist_path):
        return None

    embeddings = _get_embeddings()
    return Chroma(
        persist_directory=persist_path,
        embedding_function=embeddings,
        collection_name=collection_name,
    )


def get_retriever(
    vectorstore: Chroma,
    search_type: str = "mmr",
    k: int = 5,
    fetch_k: int = 20,
) -> VectorStoreRetriever:
    return vectorstore.as_retriever(
        search_type=search_type,
        search_kwargs={"k": k, "fetch_k": fetch_k},
    )


def get_collection_stats(vectorstore: Chroma) -> dict:
    col = vectorstore._collection
    count = col.count()
    return {"total_chunks": count}


def delete_collection(collection_name: str = "default"):
    import shutil
    collection_name = sanitize_collection_name(collection_name)
    persist_path = os.path.join(PERSIST_DIR, collection_name)
    if os.path.exists(persist_path):
        shutil.rmtree(persist_path)
