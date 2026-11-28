# ====================================================================================================
# HDM AI Engine — /v1/embedding
# ====================================================================================================

from fastapi import APIRouter
from loguru import logger

from schemas.embedding import EmbeddingRequest
from services.embedding_service import embedding_service

router = APIRouter(prefix="/v1", tags=["Embedding"])


@router.post("/embedding")
async def embedding(request: EmbeddingRequest):
    result = await embedding_service.embed(
        texts=request.input,
        input_type=request.input_type,
        model=request.model,
        dimensions=request.dimensions,
        metadata=request.metadata,
    )

    if not result.get("success"):
        return {
            "success": False,
            "error": {
                "code": "EMBEDDING_FAILED",
                "message": result.get("error", "Embedding call failed."),
            },
        }

    return {
        "success": True,
        "data": {
            "model": result["model"],
            "dimensions": result["dimensions"],
            "embeddings": result["embeddings"],
            "tokens_used": result["tokens_used"],
            "metadata": result.get("metadata"),
        },
    }


@router.get("/embedding/info")
async def embedding_info():
    info = await embedding_service.info()
    return {"success": True, "data": info}