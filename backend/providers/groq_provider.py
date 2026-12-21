"""
Groq provider - Groq co API tuong thich OpenAI, phan goi API nam o
OpenAICompatibleProvider.
"""

from .. import config
from .openai_compatible import OpenAICompatibleProvider


class GroqProvider(OpenAICompatibleProvider):
    name = "groq"

    def __init__(self):
        super().__init__(
            api_key=config.GROQ_API_KEY,
            model_name=config.GROQ_MODEL,
            base_url="https://api.groq.com/openai/v1",
        )