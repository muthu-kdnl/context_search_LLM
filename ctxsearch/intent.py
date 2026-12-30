"""Fast rule-based greeting detection and LLM-backed intent classification."""
import unicodedata
from typing import Literal

from .llm import OllamaClient


GREETING_REPLY: str = (
    "Hello! I'm your internal company assistant. Ask me anything about company "
    "policies, onboarding, or internal documents."
)

_SYSTEM_PROMPT = (
    "Classify the user's message as either GREETING (hello, good morning, "
    "how are you, thanks, bye, small talk) or QUESTION (asking about policies, "
    "procedures, or internal documents). Reply with ONLY one word: GREETING or "
    "QUESTION."
)

_FAST_GREETINGS = {
    "hi",
    "hello",
    "hey",
    "good morning",
    "good afternoon",
    "good evening",
    "gm",
    "namaste",
    "thanks",
    "thank you",
    "bye",
    "goodbye",
    "how are you",
    "hi there",
    "hello there",
    "hey there",
    "how are you doing",
    "how are you today",
    "hello how are you",
    "hi how are you",
    "hey how are you",
    "good morning everyone",
    "good afternoon everyone",
    "good evening everyone",
    "thanks a lot",
    "thank you so much",
    "bye bye",
    "goodbye now",
}


def _normalize(text: str) -> str:
    chars = (" " if unicodedata.category(char).startswith("P") else char for char in text)
    return " ".join("".join(chars).lower().split())


def is_fast_greeting(text: str) -> bool:
    normalized = _normalize(text)
    if not normalized:
        return True
    words = normalized.split()
    return len(words) <= 5 and normalized in _FAST_GREETINGS


def classify_intent(text: str, llm: OllamaClient) -> Literal["GREETING", "QUESTION"]:
    if is_fast_greeting(text):
        return "GREETING"
    try:
        response = llm.chat(
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=0.0,
            num_predict=5,
        )
    except Exception:
        return "QUESTION"
    return "GREETING" if response.strip().upper().startswith("GREETING") else "QUESTION"
