#!/usr/bin/env python3

import argparse
import json
import math
import os
import re
import time
import urllib.request


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "why",
    "with", "did", "do", "does", "my", "me", "you", "your", "i"
}


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def useful_words(text):
    return {w for w in tokenize(text) if len(w) > 2 and w not in STOPWORDS}


def estimate_tokens(text):
    return max(1, math.ceil(len(tokenize(text)) * 1.3))


def relevance_score(question, memory_text):
    q_words = useful_words(question)
    m_words = useful_words(memory_text)

    if not q_words or not m_words:
        return 0.0

    return len(q_words & m_words) / len(q_words)


def context_from_memory(memory_items):
    if not memory_items:
        return "No memory stored yet."

    blocks = []
    for item in memory_items:
        blocks.append(f"[{item['id']}]\n{item['text']}")
    return "\n\n".join(blocks)


def full_history(memory):
    return memory


def recent_history(memory, count):
    return memory[-count:]


def adaptive_memory(memory, question, count):
    scored = []

    for item in memory:
        score = relevance_score(question, item["text"])
        scored.append((score, item))

    scored.sort(reverse=True, key=lambda pair: pair[0])

    selected = [item for score, item in scored if score > 0]

    return selected[:count] or recent_history(memory, count)


def make_prompt(question, context):
    return (
        "You are a memory-aware assistant.\n"
        "Answer the user's question using only the memory context below.\n"
        "If the memory does not contain the answer, say that the memory is insufficient.\n"
        "Be concise and do not invent details.\n\n"
        f"Question:\n{question}\n\n"
        f"Memory context:\n{context}\n\n"
        "Answer:"
    )


def call_llm(question, memory_items, args):
    context = context_from_memory(memory_items)
    prompt = make_prompt(question, context)

    api_key = os.environ.get(args.api_key_env)
    if not api_key:
        raise RuntimeError(f"Missing API key. Set {args.api_key_env} first.")

    url = args.base_url.rstrip("/") + "/chat/completions"

    body = {
        "model": args.model,
        "temperature": 0,
        "max_tokens": args.max_tokens,
        "messages": [
            {"role": "system", "content": "You are a careful memory-aware assistant."},
            {"role": "user", "content": prompt},
        ],
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    start = time.perf_counter()

    with urllib.request.urlopen(request, timeout=args.timeout_seconds) as response:
        data = json.loads(response.read().decode("utf-8"))

    generation_time_ms = round((time.perf_counter() - start) * 1000)

    answer = data["choices"][0]["message"]["content"].strip()

    usage = data.get("usage") or {}
    prompt_tokens = usage.get("prompt_tokens")
    completion_tokens = usage.get("completion_tokens")
    total_tokens = usage.get("total_tokens")

    if not isinstance(total_tokens, int):
        prompt_tokens = estimate_tokens(prompt)
        completion_tokens = estimate_tokens(answer)
        total_tokens = prompt_tokens + completion_tokens

    return {
        "answer": answer,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "generation_time_ms": generation_time_ms,
        "selected_memory_ids": [item["id"] for item in memory_items],
        "memory_items_used": len(memory_items),
    }


def answer_looks_weak(answer_text):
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

    return any(phrase in lowered for phrase in weak_phrases)


def run_strategy(strategy, question, memory, args):
    if strategy == "full":
        selected = full_history(memory)

    elif strategy == "recent":
        selected = recent_history(memory, args.recent_count)

    elif strategy == "adaptive":
        selected = adaptive_memory(memory, question, args.adaptive_count)

    elif strategy == "safe":
        selected = adaptive_memory(memory, question, args.adaptive_count)
        first = call_llm(question, selected, args)

        if not answer_looks_weak(first["answer"]):
            first["fallback_used"] = False
            return first

        second_selected = full_history(memory)
        second = call_llm(question, second_selected, args)

        second["prompt_tokens"] += first["prompt_tokens"]
        second["completion_tokens"] += first["completion_tokens"]
        second["total_tokens"] += first["total_tokens"]
        second["generation_time_ms"] += first["generation_time_ms"]
        second["fallback_used"] = True
        second["selected_memory_ids"] = [item["id"] for item in second_selected]
        second["memory_items_used"] = len(second_selected)

        return second

    else:
        raise ValueError(f"Unknown strategy: {strategy}")

    result = call_llm(question, selected, args)
    result["fallback_used"] = False
    return result


def print_result(strategy, result):
    print()
    print("=" * 70)
    print(strategy.upper())
    print("=" * 70)
    print("Memory items used:", result["memory_items_used"])
    print("Selected memory:", ", ".join(result["selected_memory_ids"]))
    print("Tokens:", result["total_tokens"])
    print("Time:", result["generation_time_ms"], "ms")
    print("Fallback used:", result["fallback_used"])
    print()
    print(result["answer"])
    print()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "meta-llama/Llama-3.1-8B-Instruct"))
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.berget.ai/v1"))
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--timeout-seconds", type=int, default=300)

    parser.add_argument("--strategy", choices=["full", "recent", "adaptive", "safe", "all"], default="all")
    parser.add_argument("--recent-count", type=int, default=4)
    parser.add_argument("--adaptive-count", type=int, default=4)
    parser.add_argument("--max-tokens", type=int, default=180)

    args = parser.parse_args()

    memory = []
    turn_id = 1

    print()
    print("Interactive Adaptive Memory Chat")
    print("--------------------------------")
    print("Type normal messages to add them to memory.")
    print("Ask questions with: /ask your question")
    print("Show memory with: /show")
    print("Quit with: /quit")
    print()
    print("Current strategy:", args.strategy)
    print()

    while True:
        user_input = input("You: ").strip()

        if not user_input:
            continue

        if user_input == "/quit":
            break

        if user_input == "/show":
            print()
            print("Current memory:")
            for item in memory:
                print(f"{item['id']}: {item['text']}")
            print()
            continue

        if user_input.startswith("/ask "):
            question = user_input[len("/ask "):].strip()

            if not memory:
                print("No memory yet. Add some messages first.")
                continue

            strategies = ["full", "recent", "adaptive", "safe"] if args.strategy == "all" else [args.strategy]

            for strategy in strategies:
                result = run_strategy(strategy, question, memory, args)
                print_result(strategy, result)

            memory.append({
                "id": f"turn_{turn_id:03d}",
                "text": f"User asked: {question}",
            })
            turn_id += 1

            continue

        memory.append({
            "id": f"turn_{turn_id:03d}",
            "text": f"User: {user_input}",
        })
        turn_id += 1

        print("Stored in memory.")


if __name__ == "__main__":
    main()
