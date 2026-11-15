# ====================================================================================================
# HDM AI Engine — Vision schema
# ====================================================================================================

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class VisionRequest(BaseModel):
    user_id: Optional[str] = "anon"
    # Either `image` (single data URL / base64) or `images` (list of data URLs)
    image: Optional[str] = None
    images: Optional[List[str]] = None
    prompt: Optional[str] = "Describe this image."
    system_prompt: Optional[str] = None
    # Optional prior conversation (text only)
    messages: Optional[List[Dict[str, Any]]] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 4096