import hashlib
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

import tiktoken

from src.security import sanitize_filename, validate_file_extension, validate_file_size

logger = logging.getLogger(__name__)
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document


def _hash_chunk(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _count_tokens(text: str, model: str = "cl100k_base") -> int:
    enc = tiktoken.get_encoding(model)
    return len(enc.encode(text))


def load_documents_from_files(uploaded_files) -> Tuple[List[Document], dict]:
    raw_docs: List[Document] = []
    stats = {"files_loaded": 0, "errors": []}
    logger.info(f"Processing {len(uploaded_files)} uploaded files")

    for uf in uploaded_files:
        tmp_path = None
        try:
            safe_name = sanitize_filename(uf.name)
            suffix = validate_file_extension(safe_name)

            content = uf.read()
            if hasattr(uf, 'seek'):
                uf.seek(0)
            validate_file_size(content)

            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            if suffix == ".pdf":
                loader = PyPDFLoader(tmp_path)
            elif suffix in (".docx", ".doc"):
                loader = Docx2txtLoader(tmp_path)
            elif suffix in (".txt", ".md"):
                loader = TextLoader(tmp_path, encoding="utf-8")
            else:
                stats["errors"].append(f"Unsupported file type: {safe_name}")
                continue

            docs = loader.load()
            for i, doc in enumerate(docs):
                doc.metadata["source_filename"] = safe_name
                doc.metadata["file_type"] = suffix.lstrip(".")
                doc.metadata["upload_timestamp"] = datetime.utcnow().isoformat()
                if "page" not in doc.metadata:
                    doc.metadata["page_number"] = i
                else:
                    doc.metadata["page_number"] = doc.metadata["page"]

            raw_docs.extend(docs)
            stats["files_loaded"] += 1
            logger.info(f"Loaded {safe_name}: {len(docs)} pages")

        except ValueError as e:
            logger.warning(f"Validation error for {getattr(uf, 'name', 'unknown')}: {e}")
            stats["errors"].append(f"{getattr(uf, 'name', 'unknown')}: {str(e)}")
        except Exception as e:
            logger.error(f"Failed to load {getattr(uf, 'name', 'unknown')}: {e}")
            stats["errors"].append(f"{getattr(uf, 'name', 'unknown')}: {str(e)}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    logger.warning(f"Failed to clean up temp file: {tmp_path}")

    return raw_docs, stats


def chunk_documents(
    raw_docs: List[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> Tuple[List[Document], dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks = splitter.split_documents(raw_docs)

    seen_hashes = set()
    unique_chunks: List[Document] = []
    duplicates = 0

    for i, chunk in enumerate(all_chunks):
        h = _hash_chunk(chunk.page_content)
        if h in seen_hashes:
            duplicates += 1
            continue
        seen_hashes.add(h)
        chunk.metadata["chunk_index"] = i
        chunk.metadata["token_count"] = _count_tokens(chunk.page_content)
        unique_chunks.append(chunk)

    stats = {
        "total_chunks_before_dedup": len(all_chunks),
        "unique_chunks": len(unique_chunks),
        "duplicates_removed": duplicates,
    }

    logger.info(
        f"Chunking complete: {stats['unique_chunks']} unique chunks "
        f"({stats['duplicates_removed']} duplicates removed)"
    )
    return unique_chunks, stats
