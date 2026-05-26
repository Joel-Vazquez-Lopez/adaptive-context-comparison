# Shared helper used by all agents.

from llm import call_llm
from memory import context_from_memory
from metrics import answer_score


def run_agent(agent_name, memory_items, args, fallback_used=False):
    # Convert selected memory into context.
    context = context_from_memory(memory_items)

    # Ask the LLM.
    result = call_llm(context, args)

    # Return answer + metrics.
    return {
        "agent": agent_name,
        "memory_items_used": len(memory_items),
        "selected_memory_ids": ", ".join(item["id"] for item in memory_items),
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "total_tokens": result["total_tokens"],
        "token_source": result["token_source"],
        "generation_time_ms": result["generation_time_ms"],
        "fallback_used": fallback_used,
        "answer_f1": answer_score(result["answer"]),
        "answer": result["answer"].replace("\n", " ").strip(),
    }
