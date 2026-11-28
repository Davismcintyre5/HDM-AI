# ====================================================================================================
# HDM AI Engine — Embedding Service (/v1/embedding)
# Voyage AI text embeddings | Used by MERN for RAG + MongoDB Atlas vector search
# ====================================================================================================

import httpx
from typing import Dict, Any, List, Optional
from loguru import logger

from config import settings


class EmbeddingService:

    def __init__(self):
        self.base_url = settings.VOYAGE_BASE_URL.rstrip("/")
        self.endpoint = f"{self.base_url}/embeddings"
        self.default_model = settings.VOYAGE_MODEL
        self.default_dimensions = settings.VOYAGE_DIMENSIONS
        self.batch_size = settings.VOYAGE_BATCH_SIZE
        self.timeout = settings.VOYAGE_TIMEOUT

    # --------------------------------------------------------------------------------------------
    # Public API
    # --------------------------------------------------------------------------------------------

    async def embed(
        self,
        texts: List[str],
        input_type: str = "document",
        model: Optional[str] = None,
        dimensions: Optional[int] = None,
        metadata: Optional[dict] = None,
    ) -> Dict[str, Any]:
        if not settings.VOYAGE_API_KEY:
            return {"success": False, "error": "Embedding service not configured."}

        cleaned = [t if isinstance(t, str) else str(t) for t in texts]
        cleaned = [t for t in cleaned if t.strip()]
        if not cleaned:
            return {"success": False, "error": "No non-empty input texts provided."}

        model = model or self.default_model
        dims = dimensions or self.default_dimensions

        all_embeddings: List[List[float]] = []
        total_tokens = 0

        # Voyage supports batching; chunk to avoid oversized payloads.
        for i in range(0, len(cleaned), self.batch_size):
            chunk = cleaned[i:i + self.batch_size]
            result = await self._voyage_call(
                chunk, input_type=input_type, model=model, dimensions=dims,
            )
            if not result.get("success"):
                return result
            all_embeddings.extend(result["embeddings"])
            total_tokens += result.get("tokens_used", 0)

        return {
            "success": True,
            "model": model,
            "dimensions": dims,
            "embeddings": all_embeddings,
            "tokens_used": total_tokens,
            "metadata": metadata,
        }

    # --------------------------------------------------------------------------------------------
    # Single Voyage call
    # --------------------------------------------------------------------------------------------

    async def _voyage_call(
        self,
        texts: List[str],
        input_type: str,
        model: str,
        dimensions: int,
    ) -> Dict[str, Any]:

        headers = {
            "Authorization": f"Bearer {settings.VOYAGE_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "input": texts,
            "model": model,
            "input_type": input_type,
        }
        # Only send dimensions if explicitly requested and supported by model.
        # (voyage-3 supports `output_dimension`; some models ignore it.)
        if dimensions and model.startswith("voyage-3"):
            payload["output_dimension"] = dimensions

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(self.endpoint, headers=headers, json=payload)
                if resp.status_code == 429:
                    logger.warning("Voyage: 429 rate limited")
                    return {"success": False, "error": "Embedding rate limited.", "rate_limited": True}
                resp.raise_for_status()
                data = resp.json()

            embeddings = [item["embedding"] for item in data.get("data", [])]
            tokens = data.get("usage", {}).get("total_tokens", 0)

            if len(embeddings) != len(texts):
                logger.error(f"Voyage: expected {len(texts)} embeddings, got {len(embeddings)}")
                return {"success": False, "error": "Embedding count mismatch."}

            return {"success": True, "embeddings": embeddings, "tokens_used": tokens}

        except httpx.HTTPStatusError as e:
            logger.error(f"Voyage HTTP {e.response.status_code}: {e.response.text[:200]}")
            return {"success": False, "error": "Embedding provider error."}
        except Exception as e:
            logger.error(f"Voyage: {str(e)[:200]}")
            return {"success": False, "error": "Embedding service unavailable."}

    # --------------------------------------------------------------------------------------------
    # Health / config info
    # --------------------------------------------------------------------------------------------

    async def info(self) -> Dict[str, Any]:
        return {
            "configured": bool(settings.VOYAGE_API_KEY),
            "model": self.default_model,
            "dimensions": self.default_dimensions,
            "batch_size": self.batch_size,
            "endpoint": self.endpoint,
        }


embedding_service = EmbeddingService()