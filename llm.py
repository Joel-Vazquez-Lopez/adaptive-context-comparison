# This file handles the LLM call.
#
# It supports:
# - dry run mode, which is free and does not call an API
# - real OpenAI-compatible APIs, such as Berget

import json
import math
import os
import re
import time
import urllib.request

from memory import QUESTION


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def estimate_tokens(text):
    # Approximate token count used only when provider usage is not returned.
    return max(1, math.ceil(len(tokenize(text)) * 1.3))


def make_prompt(context):
    # The prompt sent to the LLM.
    return (
        "You are a memory-aware assistant.\n"
        "Answer the question using only the memory context below.\n"
        "If the memory does not contain the answer, say that the memory is insufficient.\n\n"
        f"Question:\n{QUESTION}\n\n"
        f"Memory context:\n{context}\n\n"
        "Answer:"
    )


def dry_answer(prompt):
    # Free test answer.
    # It returns the first selected memory block.
    return prompt.split("Memory context:\n", 1)[1].split("\n\n")[0]


def call_llm(context, args):
    prompt = make_prompt(context)

    if args.dry_run:
        answer = dry_answer(prompt)
        prompt_tokens = estimate_tokens(prompt)
        completion_tokens = estimate_tokens(answer)
        return {
            "answer": answer,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "token_source": "estimated",
            "generation_time_ms": 0,
        }

    api_key = os.environ.get(args.api_key_env)
    if not api_key:
        raise RuntimeError(f"Missing API key. Set {args.api_key_env} first.")

    url = args.base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": args.model,
        "temperature": 0,
        "max_tokens": 180,
        "messages": [
            {"role": "system", "content": "You are a careful assistant."},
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

    if isinstance(prompt_tokens, int) and isinstance(completion_tokens, int):
        if not isinstance(total_tokens, int):
            total_tokens = prompt_tokens + completion_tokens
        token_source = "provider"
    else:
        prompt_tokens = estimate_tokens(prompt)
        completion_tokens = estimate_tokens(answer)
        total_tokens = prompt_tokens + completion_tokens
        token_source = "estimated"

    return {
        "answer": answer,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "token_source": token_source,
        "generation_time_ms": generation_time_ms,
    }
