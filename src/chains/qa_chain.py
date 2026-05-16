import logging
import os
from typing import Any, Dict, Generator, List, Optional

try:
    from langchain_classic.chains import ConversationalRetrievalChain
    from langchain_classic.memory import ConversationBufferWindowMemory
except ImportError:
    from langchain.chains import ConversationalRetrievalChain
    from langchain.memory import ConversationBufferWindowMemory

from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
)
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_groq import ChatGroq
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a precise, expert document assistant.

Rules you must follow without exception:
1. Answer ONLY using the provided context documents.
2. If the answer is not found in the context, respond exactly: "I don't have enough information in the uploaded documents to answer this."
3. Always cite your sources at the end of every answer using this format:
   Source: [filename] - Page [page_number]
4. Be concise but complete. Do not pad answers.
5. If asked a follow-up question, use the chat history to understand context.
6. Use markdown formatting for better readability (headers, bullets, bold).

Context:
{context}
"""


class BM25Index:

    def __init__(self, docs: List[Any]):
        self._docs = docs
        self._tokenized = [doc.page_content.lower().split() for doc in docs]
        self._index = BM25Okapi(self._tokenized) if docs else None
        logger.info(f"BM25 index built with {len(docs)} documents")

    def retrieve(self, query: str, top_k: int = 5) -> List[Any]:
        if not self._index or not self._docs:
            return []
        tokenized_query = query.lower().split()
        scores = self._index.get_scores(tokenized_query)
        top_indices = sorted(
            range(len(scores)), key=lambda i: scores[i], reverse=True
        )[:top_k]
        return [self._docs[i] for i in top_indices if scores[i] > 0]


def _rewrite_query(query: str, llm: ChatGroq) -> str:
    prompt = (
        "Rewrite the following user query to be more specific and optimized "
        "for semantic document search. Return ONLY the rewritten query, nothing else.\n\n"
        f"Original query: {query}\nRewritten query:"
    )
    try:
        result = llm.invoke(prompt)
        rewritten = result.content.strip()
        if rewritten and len(rewritten) < 500:
            logger.debug(f"Query rewritten: '{query}' -> '{rewritten}'")
            return rewritten
        return query
    except Exception as e:
        logger.warning(f"Query rewrite failed: {e}")
        return query


def _reciprocal_rank_fusion(
    dense_docs: List[Any],
    sparse_docs: List[Any],
    k: int = 60,
    top_n: int = 5,
) -> List[Any]:
    scores = {}
    doc_map = {}

    for rank, doc in enumerate(dense_docs):
        key = doc.page_content[:100]
        scores[key] = scores.get(key, 0) + 1 / (rank + k)
        doc_map[key] = doc

    for rank, doc in enumerate(sparse_docs):
        key = doc.page_content[:100]
        scores[key] = scores.get(key, 0) + 1 / (rank + k)
        doc_map[key] = doc

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [doc_map[key] for key, _ in ranked[:top_n]]


def build_qa_chain(
    retriever: VectorStoreRetriever,
    model_name: str = "llama-3.1-8b-instant",
    temperature: float = 0.2,
    max_tokens: int = 2048,
    memory_window: int = 5,
):
    llm = ChatGroq(
        model_name=model_name,
        temperature=temperature,
        max_tokens=max_tokens,
        groq_api_key=os.getenv("GROQ_API_KEY"),
    )

    memory = ConversationBufferWindowMemory(
        k=memory_window,
        memory_key="chat_history",
        return_messages=True,
        output_key="answer",
    )

    chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        return_source_documents=True,
        combine_docs_chain_kwargs={
            "prompt": ChatPromptTemplate.from_messages([
                SystemMessagePromptTemplate.from_template(SYSTEM_PROMPT),
                HumanMessagePromptTemplate.from_template("{question}"),
            ])
        },
        verbose=False,
    )

    logger.info(f"QA chain built: model={model_name}, temp={temperature}")
    return chain, llm


def build_streaming_llm(
    model_name: str = "llama-3.1-8b-instant",
    temperature: float = 0.2,
    max_tokens: int = 2048,
) -> ChatGroq:
    return ChatGroq(
        model_name=model_name,
        temperature=temperature,
        max_tokens=max_tokens,
        groq_api_key=os.getenv("GROQ_API_KEY"),
        streaming=True,
    )


def stream_answer(
    llm: ChatGroq,
    query: str,
    context_docs: List[Any],
    chat_history: List[Dict] = None,
) -> Generator[str, None, None]:
    context = "\n\n---\n\n".join([doc.page_content for doc in context_docs[:5]])

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.replace("{context}", context)},
    ]

    if chat_history:
        for msg in chat_history[-6:]:
            messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": query})

    from langchain_core.messages import HumanMessage, SystemMessage
    lc_messages = []
    for m in messages:
        if m["role"] == "system":
            lc_messages.append(SystemMessage(content=m["content"]))
        else:
            lc_messages.append(HumanMessage(content=m["content"]))

    for chunk in llm.stream(lc_messages):
        if chunk.content:
            yield chunk.content


def run_query(
    chain: ConversationalRetrievalChain,
    llm: ChatGroq,
    query: str,
    all_docs: Optional[List[Any]] = None,
    use_hybrid: bool = True,
    bm25_index: Optional[BM25Index] = None,
) -> Dict[str, Any]:
    rewritten_query = _rewrite_query(query, llm)

    result = chain.invoke({"question": rewritten_query})
    answer = result.get("answer", "")
    source_docs = result.get("source_documents", [])

    if use_hybrid and bm25_index:
        bm25_docs = bm25_index.retrieve(rewritten_query, top_k=5)
        source_docs = _reciprocal_rank_fusion(source_docs, bm25_docs)
    elif use_hybrid and all_docs:
        # Fallback: build index on the fly (slower)
        temp_index = BM25Index(all_docs)
        bm25_docs = temp_index.retrieve(rewritten_query, top_k=5)
        source_docs = _reciprocal_rank_fusion(source_docs, bm25_docs)

    sources = []
    seen = set()
    for doc in source_docs:
        key = f"{doc.metadata.get('source_filename', 'unknown')}_{doc.metadata.get('page_number', 0)}_{doc.metadata.get('chunk_index', 0)}"
        if key not in seen:
            seen.add(key)
            sources.append({
                "filename": doc.metadata.get("source_filename", "unknown"),
                "page": doc.metadata.get("page_number", "N/A"),
                "chunk_index": doc.metadata.get("chunk_index", "N/A"),
                "preview": doc.page_content[:200] + ("..." if len(doc.page_content) > 200 else ""),
            })

    return {
        "answer": answer,
        "sources": sources,
        "rewritten_query": rewritten_query,
        "num_sources": len(sources),
    }


def run_streaming_query(
    llm: ChatGroq,
    retriever: VectorStoreRetriever,
    query: str,
    chat_history: List[Dict] = None,
    all_docs: Optional[List[Any]] = None,
    use_hybrid: bool = True,
    bm25_index: Optional[BM25Index] = None,
) -> Dict[str, Any]:
    rewritten_query = _rewrite_query(query, llm)

    # Retrieve dense docs
    dense_docs = retriever.invoke(rewritten_query)

    # Hybrid merge
    if use_hybrid and bm25_index:
        bm25_docs = bm25_index.retrieve(rewritten_query, top_k=5)
        context_docs = _reciprocal_rank_fusion(dense_docs, bm25_docs)
    elif use_hybrid and all_docs:
        temp_index = BM25Index(all_docs)
        bm25_docs = temp_index.retrieve(rewritten_query, top_k=5)
        context_docs = _reciprocal_rank_fusion(dense_docs, bm25_docs)
    else:
        context_docs = dense_docs[:5]

    # Build sources
    sources = []
    seen = set()
    for doc in context_docs:
        key = f"{doc.metadata.get('source_filename', 'unknown')}_{doc.metadata.get('page_number', 0)}_{doc.metadata.get('chunk_index', 0)}"
        if key not in seen:
            seen.add(key)
            sources.append({
                "filename": doc.metadata.get("source_filename", "unknown"),
                "page": doc.metadata.get("page_number", "N/A"),
                "chunk_index": doc.metadata.get("chunk_index", "N/A"),
                "preview": doc.page_content[:200] + ("..." if len(doc.page_content) > 200 else ""),
            })

    # Return stream generator + metadata
    return {
        "stream": stream_answer(llm, rewritten_query, context_docs, chat_history),
        "sources": sources,
        "rewritten_query": rewritten_query,
        "context_docs": context_docs,
    }
