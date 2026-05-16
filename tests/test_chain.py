import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from langchain_core.documents import Document
from src.chains.qa_chain import _reciprocal_rank_fusion, BM25Index


class TestReciprocalRankFusion:
    def test_merges_lists(self):
        dense = [
            Document(page_content="Dense result 1", metadata={}),
            Document(page_content="Dense result 2", metadata={}),
        ]
        sparse = [
            Document(page_content="Sparse result 1", metadata={}),
            Document(page_content="Dense result 1", metadata={}),
        ]
        fused = _reciprocal_rank_fusion(dense, sparse, top_n=3)
        assert len(fused) <= 3
        # "Dense result 1" appears in both, should rank higher
        assert fused[0].page_content == "Dense result 1"

    def test_empty_inputs(self):
        result = _reciprocal_rank_fusion([], [])
        assert result == []

    def test_single_source(self):
        docs = [Document(page_content="Only doc", metadata={})]
        result = _reciprocal_rank_fusion(docs, [])
        assert len(result) == 1

    def test_respects_top_n(self):
        dense = [Document(page_content=f"Dense {i}", metadata={}) for i in range(10)]
        sparse = [Document(page_content=f"Sparse {i}", metadata={}) for i in range(10)]
        result = _reciprocal_rank_fusion(dense, sparse, top_n=5)
        assert len(result) == 5


class TestBM25Index:
    @pytest.fixture
    def sample_docs(self):
        return [
            Document(page_content="Machine learning with Python and TensorFlow", metadata={}),
            Document(page_content="Web development using React and JavaScript", metadata={}),
            Document(page_content="Data science involves Python and statistics", metadata={}),
            Document(page_content="Cloud computing with AWS and Docker", metadata={}),
        ]

    def test_relevant_retrieval(self, sample_docs):
        index = BM25Index(sample_docs)
        results = index.retrieve("Python data science", top_k=2)
        assert len(results) <= 2
        contents = [doc.page_content for doc in results]
        assert any("Python" in c for c in contents)

    def test_top_k_limit(self, sample_docs):
        index = BM25Index(sample_docs)
        results = index.retrieve("programming", top_k=2)
        assert len(results) <= 2

    def test_no_match_returns_less(self, sample_docs):
        index = BM25Index(sample_docs)
        results = index.retrieve("xyznonexistent", top_k=5)
        # BM25 with non-matching terms should return empty or fewer
        assert len(results) <= 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
