from typing import List, Optional
from pydantic import BaseModel, Field



class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="The question to ask")
    collection_name: str = Field(default="default", description="Collection to search")
    use_hybrid: bool = Field(default=True, description="Use hybrid BM25+Dense retrieval")
    stream: bool = Field(default=False, description="Stream the response token by token")
    temperature: float = Field(default=0.2, ge=0.0, le=1.0)
    model_name: str = Field(default="llama-3.1-8b-instant")

    model_config = {"json_schema_extra": {
        "examples": [{
            "question": "What are the main findings of the document?",
            "collection_name": "default",
            "use_hybrid": True,
            "stream": False,
        }]
    }}


class UploadConfig(BaseModel):
    collection_name: str = Field(default="default")
    chunk_size: int = Field(default=500, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=200)


class EvalRequest(BaseModel):
    test_questions_path: str = Field(default="data/test_questions.json")
    collection_name: str = Field(default="default")



class SourceDocument(BaseModel):
    filename: str
    page: str
    chunk_index: str
    preview: str


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceDocument]
    rewritten_query: str
    num_sources: int
    model: str
    latency_ms: float


class UploadResponse(BaseModel):
    status: str
    files_loaded: int
    total_chunks: int
    duplicates_removed: int
    collection_name: str
    errors: List[str] = []


class CollectionStats(BaseModel):
    collection_name: str
    total_chunks: int
    files_loaded: int


class HealthResponse(BaseModel):
    status: str
    version: str
    model: str
    collections: List[str]


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
