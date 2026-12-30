"""Score-gated retrieval-augmented answering with strict document-only responses."""
from .engine import Engine
from .intent import GREETING_REPLY, classify_intent
from .llm import OllamaClient


FALLBACK_REPLY = (
    "I couldn't find anything related to that in the internal documents. "
    "Please reach out to the concerned department for assistance."
)

SYSTEM_PROMPT = """You are an internal company assistant.
Answer the user's question using ONLY the provided internal document excerpts.
Rules:
1. Do NOT use outside knowledge, assumptions, or general policies.
2. If the provided excerpts do not explicitly contain the answer, reply ONLY with:
"I couldn't find anything related to that in the internal documents. Please reach out to the concerned department for assistance."
3. Be concise, clear, and write in plain English. Cite the source file name when helpful."""


def answer_question(
    question: str,
    engine: Engine,
    llm: OllamaClient,
    k: int = 5,
) -> dict:
    if classify_intent(question, llm) == "GREETING":
        return {"answer": GREETING_REPLY, "sources": [], "intent": "GREETING"}

    hits = engine.search(question, k)
    filtered_hits = [h for h in hits if h["score"] >= engine.s.min_score]
    if not filtered_hits:
        return {"answer": FALLBACK_REPLY, "sources": [], "intent": "QUESTION"}

    context_parts = [
        f"[Excerpt {index}]\nSource: {hit['path']}\n{hit['text']}"
        for index, hit in enumerate(filtered_hits, start=1)
    ]
    user_content = (
        "Internal document excerpts:\n"
        + "\n\n".join(context_parts)
        + "\n\nUser question:\n"
        + question
    )
    answer = llm.chat(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.0,
        num_predict=256,
    )

    highest_by_path = {}
    for hit in filtered_hits:
        existing = highest_by_path.get(hit["path"])
        if existing is None or hit["score"] > existing["score"]:
            highest_by_path[hit["path"]] = hit
    deduped_hits = list(highest_by_path.values())
    sources = [
        {"title": hit["path"], "url": hit["url"], "score": hit["score"]}
        for hit in deduped_hits
    ]
    return {"answer": answer, "sources": sources, "intent": "QUESTION"}
