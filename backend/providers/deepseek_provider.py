"""
DeepSeek provider - API tuong thich OpenAI, phan goi API nam o
OpenAICompatibleProvider. Hien dang TAT (bien trong config.py da comment).
"""

from .. import config
from .openai_compatible import OpenAICompatibleProvider


class DeepSeekProvider(OpenAICompatibleProvider):
    name = "deepseek"

    def __init__(self):
        super().__init__(
            api_key=getattr(config, "DEEPSEEK_API_KEY", None),
            model_name=getattr(config, "DEEPSEEK_MODEL", "deepseek-v4-flash"),
            base_url="https://api.deepseek.com",
        )