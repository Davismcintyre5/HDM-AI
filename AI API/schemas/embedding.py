# ====================================================================================================
# HDM AI Engine — Embedding schema
# ====================================================================================================

from pydantic import BaseModel, Field
from typing import Optional, List, Literal


class EmbeddingRequest(BaseModel):
    user_id: Optional[str] = "anon"

    # Single string or list of strings. Voyage accepts both.
    input: List[str] = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Texts to embed. One embedding returned per string.",
    )

    # Retrieval optimization: 'query' for search input, 'document' for stored docs.
    input_type: Literal["query", "document", "classification", "clustering"] = "document"

    # Optional per-request overrides
    model: Optional[str] = None
    dimensions: Optional[int] = None

    # Optional metadata echoed back (useful for MERN to correlate)
    metadata: Optional[dict] = None


class EmbeddingResponse(BaseModel):
    success: bool = True
    model: str
    dimensions: int
    embeddings: List[List[float]]
    tokens_used: int = 0
    metadata: Optional[dict] = None