import os
import sys
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.vectorstore.embedder import _get_embeddings, build_vectorstore, get_retriever, load_vectorstore, get_collection_stats
from src.chains.qa_chain import build_qa_chain, build_streaming_llm, BM25Index


class AppState:

    def __init__(self):
        self.vectorstores: dict = {}  # collection_name -> Chroma
        self.retrievers: dict = {}
        self.chains: dict = {}
        self.llms: dict = {}
        self.streaming_llms: dict = {}
        self.bm25_indices: dict = {}
        self.all_docs: dict = {}  # collection_name -> List[Document]
        self.ingestion_stats: dict = {}

    def has_collection(self, name: str) -> bool:
        return name in self.vectorstores and self.vectorstores[name] is not None

    def get_or_load_collection(self, name: str):
        if self.has_collection(name):
            return self.vectorstores[name]

        vs = load_vectorstore(name)
        if vs:
            self.vectorstores[name] = vs
            self.retrievers[name] = get_retriever(vs, k=5, fetch_k=20)
            return vs
        return None

    def build_chain_for_collection(
        self,
        name: str,
        model_name: str = "llama-3.1-8b-instant",
        temperature: float = 0.2,
    ):
        if name not in self.retrievers:
            return False

        chain, llm = build_qa_chain(
            self.retrievers[name],
            model_name=model_name,
            temperature=temperature,
        )
        self.chains[name] = chain
        self.llms[name] = llm
        self.streaming_llms[name] = build_streaming_llm(
            model_name=model_name,
            temperature=temperature,
        )
        return True

    def clear_collection(self, name: str):
        for store in [self.vectorstores, self.retrievers, self.chains,
                      self.llms, self.streaming_llms, self.bm25_indices, self.all_docs]:
            store.pop(name, None)
        self.ingestion_stats.pop(name, None)


app_state = AppState()
