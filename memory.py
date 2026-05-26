# This file stores the demo conversation and the memory selection functions.
#
# The important idea:
# - Full history sends everything.
# - Recent history sends only the newest messages.
# - Adaptive memory searches for the most relevant old messages.

import re


QUESTION = "What framing did my professor want for the project?"

REFERENCE_ANSWER = (
    "The professor wanted the project framed as adaptive context allocation, "
    "where the system chooses useful context for LLMs instead of sending everything."
)


MEMORY = [
    {
        "id": "turn_01",
        "text": (
            "User: My professor accepted the project idea. "
            "The project should be framed as adaptive context allocation: "
            "the system should choose useful context for LLMs instead of sending everything."
        ),
    },
    {
        "id": "turn_02",
        "text": "Assistant: Great. This connects RAG, memory, token efficiency, and agent context.",
    },
    {
        "id": "turn_03",
        "text": "User: I also need slides about stemming, BM25, and lexical retrieval.",
    },
    {
        "id": "turn_04",
        "text": "Assistant: We can compare lexical retrieval, dense retrieval, and hybrid retrieval.",
    },
    {
        "id": "turn_05",
        "text": "User: Later I want to test SciFact, NFCorpus, and FiQA with a local model.",
    },
    {
        "id": "turn_06",
        "text": "Assistant: Ollama with Mistral is a useful local baseline for testing.",
    },
    {
        "id": "turn_07",
        "text": "User: I want this to be a strong hiring project, not only a class demo.",
    },
    {
        "id": "turn_08",
        "text": "Assistant: The portfolio angle should emphasize baselines, metrics, and clear results.",
    },
    {
        "id": "turn_09",
        "text": "User: The demo should compare a normal agent against an adaptive memory agent.",
    },
    {
        "id": "turn_10",
        "text": "Assistant: The standard agent can use recent-only memory, while adaptive memory retrieves useful old turns.",
    },
    {
        "id": "turn_11",
        "text": "User: I need to remember to activate Ollama before local experiments.",
    },
    {
        "id": "turn_12",
        "text": "Assistant: Run ollama run mistral before the experiment if the server is not active.",
    },
]


def tokenize(text):
    # Simple lowercase tokenizer.
    return re.findall(r"[a-z0-9]+", text.lower())


def useful_words(text):
    # Remove common words so the retrieval score focuses on useful words.
    stopwords = {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
    return {word for word in tokenize(text) if len(word) > 2 and word not in stopwords}


def relevance_score(question, memory_text):
    # This is the Information Retrieval step.
    # It scores how much a memory item overlaps with the question.
    question_words = useful_words(question)
    memory_words = useful_words(memory_text)
    if not question_words or not memory_words:
        return 0
    return len(question_words & memory_words) / len(question_words)


def full_history():
    # Baseline: use every memory item.
    return MEMORY


def recent_history(count=4):
    # Baseline: use only the newest memory items.
    return MEMORY[-count:]


def adaptive_memory(count=4):
    # Our method: rank memory by relevance to the question.
    scored = []
    for item in MEMORY:
        score = relevance_score(QUESTION, item["text"])
        scored.append((score, item))

    scored.sort(reverse=True, key=lambda pair: pair[0])

    selected = []
    for score, item in scored:
        if score > 0:
            selected.append(item)

    return selected[:count] or recent_history(count)


def context_from_memory(memory_items):
    # Format selected memory so it can be placed into the LLM prompt.
    blocks = []
    for item in memory_items:
        blocks.append(f"[{item['id']}]\n{item['text']}")
    return "\n\n".join(blocks)
