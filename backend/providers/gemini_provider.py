"""
Gemini provider - implement AIProvider bang Google Gemini API.
Dung SDK moi: pip install google-genai
"""

import logging
import time
from typing import List

from google import genai
from google.genai import types
from google.genai import errors as genai_errors

from .. import config
from .base import (
    AIProvider,
    ChatMessage,
    ProviderAuthError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
logger = logging.getLogger("gemini_provider")
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 2

class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self):
        if not config.GEMINI_API_KEY:
            raise ProviderAuthError("Thieu GEMINI_API_KEY trong bien moi truong.")
        self.client = genai.Client(
            api_key=config.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=int(config.PROVIDER_TIMEOUTS * 1000)),
        )
        self.model_name = config.GEMINI_MODEL

    def generate(self, system_prompt: str, messages: List[ChatMessage]) -> str:
        # Gemini dung dinh dang lich su rieng: role "model" thay vi "assistant"
        history = []
        for m in messages[:-1]:
            role = "model" if m.role == "assistant" else "user"
            history.append(types.Content(role=role, parts=[types.Part(text=m.content)]))

        last_message = messages[-1].content

        for attempt in range(MAX_ATTEMPTS):
            try:
                chat = self.client.chats.create(
                    model=self.model_name,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.85,
                        top_p=0.95,
                        response_mime_type="application/json",
                    ),
                    history=history,
                )
                response = chat.send_message(last_message)
                return response.text

            except genai_errors.ClientError as e:
                code = getattr(e, "code", None)
                if code == 429:
                    raise ProviderRateLimitError(str(e)) from e
                if code in (401, 403):
                    raise ProviderAuthError(str(e)) from e
                raise ProviderUnavailableError(str(e)) from e
            except genai_errors.ServerError as e:
                # 503 (quá tải) thường chỉ tạm thời -> thử lại 1 lần sau một lúc ngắn
                if getattr(e, "code", None) == 503 and attempt < MAX_ATTEMPTS - 1:
                    logger.warning("Gemini 503, thử lại sau %ss", RETRY_DELAY_SECONDS)
                    time.sleep(RETRY_DELAY_SECONDS)
                    continue
                raise ProviderUnavailableError(str(e)) from e
            except Exception as e:
                raise ProviderUnavailableError(f"Loi khong xac dinh tu Gemini: {e}") from e