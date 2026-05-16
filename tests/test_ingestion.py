import sys
import os
import pytest
from unittest.mock import MagicMock
from io import BytesIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.ingestion.loader import chunk_documents, _hash_chunk, _count_tokens
from langchain_core.documents import Document


class TestHashChunk:
    def test_consistent_hashing(self):
        text = "Hello world"
        assert _hash_chunk(text) == _hash_chunk(text)

    def test_different_text_different_hash(self):
        assert _hash_chunk("hello") != _hash_chunk("world")

    def test_empty_string(self):
        result = _hash_chunk("")
        assert isinstance(result, str)
        assert len(result) == 32  # MD5 hex digest length


class TestCountTokens:
    def test_basic_count(self):
        tokens = _count_tokens("Hello world")
        assert tokens > 0

    def test_empty_string(self):
        tokens = _count_tokens("")
        assert tokens == 0

    def test_longer_text(self):
        short = _count_tokens("hi")
        long = _count_tokens("This is a much longer text that should have more tokens")
        assert long > short


class TestChunkDocuments:
    def test_basic_chunking(self):
        docs = [
            Document(page_content="A " * 300, metadata={"source_filename": "test.txt"}),
        ]
        chunks, stats = chunk_documents(docs, chunk_size=100, chunk_overlap=20)
        assert len(chunks) > 1
        assert stats["unique_chunks"] == len(chunks)

    def test_deduplication(self):
        same_content = "This is duplicate content. " * 20
        docs = [
            Document(page_content=same_content, metadata={"source_filename": "a.txt"}),
            Document(page_content=same_content, metadata={"source_filename": "b.txt"}),
        ]
        chunks, stats = chunk_documents(docs, chunk_size=100, chunk_overlap=10)
        assert stats["duplicates_removed"] > 0

    def test_metadata_preserved(self):
        docs = [
            Document(
                page_content="Content " * 50,
                metadata={"source_filename": "test.pdf", "page_number": 1},
            ),
        ]
        chunks, stats = chunk_documents(docs, chunk_size=100, chunk_overlap=10)
        for chunk in chunks:
            assert "source_filename" in chunk.metadata
            assert "chunk_index" in chunk.metadata
            assert "token_count" in chunk.metadata

    def test_empty_input(self):
        chunks, stats = chunk_documents([])
        assert len(chunks) == 0
        assert stats["unique_chunks"] == 0


class TestBM25Index:
    def test_build_and_retrieve(self):
        from src.chains.qa_chain import BM25Index

        docs = [
            Document(page_content="Python is a programming language", metadata={}),
            Document(page_content="JavaScript is used for web development", metadata={}),
            Document(page_content="Python and machine learning go together", metadata={}),
        ]
        index = BM25Index(docs)
        results = index.retrieve("Python programming", top_k=2)
        assert len(results) <= 2
        assert any("Python" in doc.page_content for doc in results)

    def test_empty_index(self):
        from src.chains.qa_chain import BM25Index

        index = BM25Index([])
        results = index.retrieve("test query")
        assert results == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
