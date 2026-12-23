"""
Class chung cho cac provider co API tuong thich OpenAI (Groq, DeepSeek...).
"""

from typing import List, Optional

import openai
from openai import OpenAI
from .. import config
from .base import (
    AIProvider,
    ChatMessage,
    ProviderAuthError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)


class OpenAICompatibleProvider(AIProvider):
    def __init__(self, api_key: Optional[str], model_name: str, base_url: str):
        if not api_key:
            raise ProviderAuthError(f"Thieu API key cho provider '{self.name}'.")
        # self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.client = OpenAI(
            api_key=api_key, 
            base_url=base_url, 
            timeout=config.PROVIDER_TIMEOUTS, 
            max_retries=0)
        self.model_name = model_name

    def generate(self, system_prompt: str, messages: List[ChatMessage]) -> str:
        api_messages = [{"role": "system", "content": system_prompt}]
        api_messages += [{"role": m.role, "content": m.content} for m in messages]

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=api_messages,
            )
            return response.choices[0].message.content

        except openai.RateLimitError as e:
            raise ProviderRateLimitError(str(e)) from e
        except openai.APITimeoutError as e:
            raise ProviderTimeoutError(str(e)) from e
        except openai.AuthenticationError as e:
            raise ProviderAuthError(str(e)) from e
        except (openai.APIConnectionError, openai.InternalServerError) as e:
            raise ProviderUnavailableError(str(e)) from e
        except Exception as e:
            raise ProviderUnavailableError(f"Loi khong xac dinh tu {self.name}: {e}") from e