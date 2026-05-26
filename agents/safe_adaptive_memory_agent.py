# Safe Adaptive Memory Agent
#
# This agent first tries adaptive memory.
# If the answer looks weak, it retries with full history.

from agents.shared import run_agent
from memory import adaptive_memory, full_history


def answer_looks_weak(answer_text):
    # Simple safety check.
    # If the model says it lacks information, we expand context.
    weak_phrases = [
        "insufficient",
        "not enough information",
        "cannot determine",
        "not mentioned",
        "not provided",
        "unclear",
        "unknown",
    ]

    lowered = answer_text.lower()
    if len(lowered.split()) < 5:
        return True

    for phrase in weak_phrases:
        if phrase in lowered:
            return True

    return False


def answer(args):
    first_memory = adaptive_memory(args.adaptive_count)
    first = run_agent("Safe Adaptive Memory Agent", first_memory, args)

    # Stop if the compact/adaptive answer looks okay.
    if not answer_looks_weak(first["answer"]):
        return first

    # Otherwise retry with full history.
    second = run_agent("Safe Adaptive Memory Agent", full_history(), args, fallback_used=True)

    # Add both calls together because fallback used two model calls.
    second["prompt_tokens"] = first["prompt_tokens"] + second["prompt_tokens"]
    second["completion_tokens"] = first["completion_tokens"] + second["completion_tokens"]
    second["total_tokens"] = first["total_tokens"] + second["total_tokens"]
    second["generation_time_ms"] = first["generation_time_ms"] + second["generation_time_ms"]
    return second
