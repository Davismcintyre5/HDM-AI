# ====================================================================================================
# HDM AI Engine — /v1/vision
# Qwen vision model via Groq (qwen/qwen3.8-27b)
# ====================================================================================================

from fastapi import APIRouter
from loguru import logger

from schemas.vision import VisionRequest
from services.ai_service import ai_service

router = APIRouter(prefix="/v1", tags=["Vision"])


def _to_data_url(raw: str) -> str:
    """Accept either a full data URL or a bare base64 string."""
    if not raw:
        return ""
    raw = raw.strip()
    if raw.startswith("data:image/"):
        return raw
    # Assume JPEG if bare base64
    return f"data:image/jpeg;base64,{raw}"


@router.post("/vision")
async def vision(request: VisionRequest):
    urls = []
    if request.image:
        urls.append(_to_data_url(request.image))
    if request.images:
        urls.extend(_to_data_url(u) for u in request.images if u)

    if not urls:
        return {
            "success": False,
            "error": {"code": "NO_IMAGE", "message": "Provide `image` or `images`."},
        }

    # Groq Qwen3.8-27B hard limit: 3 images per request
    if len(urls) > 3:
        logger.warning(f"Vision: trimming {len(urls)} images to 3 (Groq limit)")
        urls = urls[:3]

    content = [{"type": "text", "text": request.prompt or "Describe this image."}]
    for url in urls:
        content.append({"type": "image_url", "image_url": {"url": url}})

    messages = list(request.messages or [])
    if request.system_prompt:
        messages.insert(0, {"role": "system", "content": request.system_prompt})
    messages.append({"role": "user", "content": content})

    result = await ai_service.groq_vision_chat(
        messages,
        bucket="chat",
        temperature=request.temperature or 0.7,
        max_tokens=request.max_tokens or 4096,
    )

    if not result.get("success"):
        return {
            "success": False,
            "error": {"code": "VISION_FAILED", "message": result.get("error", "Vision call failed")},
        }

    return {"success": True, "data": result}