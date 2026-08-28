"""LLM abstraction layer (section 25). Wraps the Emergent Universal Key.

Only invoke the LLM where real reasoning is required (resume extraction,
cover letter). Everything else is deterministic code (section 26/27).
"""
import json
import logging
from emergentintegrations.llm.chat import LlmChat, UserMessage
from ..config import settings

logger = logging.getLogger("career.llm")


class LLMProvider:
    def __init__(self, provider: str | None = None, model: str | None = None):
        self.provider = provider or settings.LLM_PROVIDER
        self.model = model or settings.LLM_MODEL

    def _chat(self, session_id: str, system: str) -> LlmChat:
        return LlmChat(
            api_key=settings.EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message=system,
        ).with_model(self.provider, self.model)

    async def complete(self, session_id: str, system: str, prompt: str) -> str:
        chat = self._chat(session_id, system)
        resp = await chat.send_message(UserMessage(text=prompt))
        return resp if isinstance(resp, str) else str(resp)

    async def complete_json(self, session_id: str, system: str, prompt: str) -> dict | None:
        raw = await self.complete(session_id, system + "\nRespond with ONLY valid JSON, no markdown.", prompt)
        return _parse_json(raw)


def _parse_json(raw: str) -> dict | None:
    if not raw:
        return None
    txt = raw.strip()
    if txt.startswith("```"):
        txt = txt.split("```", 2)[1] if "```" in txt[3:] else txt
        txt = txt.replace("json", "", 1) if txt.lstrip().startswith("json") else txt
    # find first { and last }
    start, end = txt.find("{"), txt.rfind("}")
    if start != -1 and end != -1:
        txt = txt[start:end + 1]
    try:
        return json.loads(txt)
    except Exception as e:
        logger.warning(f"JSON parse failed: {e}")
        return None


llm = LLMProvider()
