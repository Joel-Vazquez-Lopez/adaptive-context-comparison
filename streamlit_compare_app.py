import json
import math
import os
import re
import time
import urllib.request
from datetime import datetime

import streamlit as st


# ============================================================
# Basic lexical IR memory selection
# ============================================================

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "why",
    "with", "did", "do", "does", "my", "me", "you", "your", "i", "we",
    "our", "can", "could", "would", "should", "have", "has", "had",
    "about", "just", "also", "really", "very", "then", "than", "into",
    "there", "their", "them", "they", "his", "her", "him", "she", "he",
    "its", "it's", "am", "isn", "wasn", "were", "been", "being"
}


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def useful_words(text: str) -> set[str]:
    return {
        word
        for word in tokenize(text)
        if len(word) > 2 and word not in STOPWORDS
    }


def estimate_tokens(text: str) -> int:
    """
    Rough fallback estimator when the API does not return usage.
    It is not exact, but useful for local comparison.
    """
    return max(1, math.ceil(len(tokenize(text)) * 1.3))


def relevance_score(query: str, memory_text: str) -> float:
    """
    Simple transparent IR scoring:
    - overlap between useful query words and memory words
    - small bonus for repeated direct lexical matches
    """
    q_words = useful_words(query)
    m_words = useful_words(memory_text)

    if not q_words or not m_words:
        return 0.0

    overlap_score = len(q_words & m_words) / len(q_words)

    memory_lower = memory_text.lower()
    bonus = 0.0

    for word in q_words:
        if word in memory_lower:
            bonus += 0.02

    return overlap_score + min(bonus, 0.2)


def select_memory(
    memory: list[dict],
    user_message: str,
    strategy: str,
    recent_count: int,
    adaptive_count: int,
) -> list[dict]:
    """
    Four memory strategies:

    full:
        Send all stored memory.

    recent:
        Send only the last N memory items.

    adaptive:
        Retrieve the most relevant old memory items using lexical IR.

    safe:
        First behaves like adaptive.
        The fallback to full memory happens later if the answer looks weak.
    """

    if strategy == "full":
        return memory

    if strategy == "recent":
        return memory[-recent_count:]

    if strategy in {"adaptive", "safe"}:
        scored = []

        for item in memory:
            score = relevance_score(user_message, item["text"])
            scored.append((score, item))

        scored.sort(reverse=True, key=lambda pair: pair[0])

        selected = [item for score, item in scored if score > 0]

        if selected:
            return selected[:adaptive_count]

        return memory[-recent_count:]

    raise ValueError(f"Unknown strategy: {strategy}")


def format_memory(memory_items: list[dict]) -> str:
    if not memory_items:
        return "No previous memory."

    blocks = []

    for item in memory_items:
        blocks.append(f"[{item['id']}]\n{item['text']}")

    return "\n\n".join(blocks)


# ============================================================
# LLM prompt and API call
# ============================================================

def make_messages(user_message: str, selected_memory: list[dict]) -> list[dict]:
    memory_context = format_memory(selected_memory)

    system_prompt = (
        "You are a helpful daily-use assistant with an external adaptive memory system.\n"
        "Use the selected memory when it is relevant.\n"
        "If the selected memory is not relevant, answer normally.\n"
        "If the user asks about something earlier and the memory does not contain it, "
        "say that you do not have enough memory context.\n"
        "Do not invent personal details that are not in the memory.\n"
        "Be natural, concise, warm, and useful."
    )

    user_prompt = (
        "Selected memory context:\n"
        f"{memory_context}\n\n"
        "Current user message:\n"
        f"{user_message}"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def call_llm(
    user_message: str,
    selected_memory: list[dict],
    model: str,
    base_url: str,
    api_key: str,
    temperature: float,
    max_tokens: int,
    timeout_seconds: int = 300,
) -> dict:
    messages = make_messages(user_message, selected_memory)

    url = base_url.rstrip("/") + "/chat/completions"

    body = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": messages,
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

    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
        data = json.loads(response.read().decode("utf-8"))

    generation_time_ms = round((time.perf_counter() - start) * 1000)

    answer = data["choices"][0]["message"]["content"].strip()

    usage = data.get("usage") or {}

    prompt_tokens = usage.get("prompt_tokens")
    completion_tokens = usage.get("completion_tokens")
    total_tokens = usage.get("total_tokens")

    if not isinstance(total_tokens, int):
        joined_prompt = json.dumps(messages, ensure_ascii=False)
        prompt_tokens = estimate_tokens(joined_prompt)
        completion_tokens = estimate_tokens(answer)
        total_tokens = prompt_tokens + completion_tokens

    return {
        "answer": answer,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "generation_time_ms": generation_time_ms,
        "raw_usage": usage,
    }


def answer_looks_weak(answer_text: str) -> bool:
    """
    Heuristic for Safe Adaptive:
    if adaptive answer admits insufficient memory, retry with full memory.
    """
    weak_phrases = [
        "not enough memory",
        "do not have enough memory",
        "don't have enough memory",
        "insufficient memory",
        "not mentioned",
        "not provided",
        "cannot determine",
        "can't determine",
        "unclear",
        "unknown",
        "i don't know",
        "i do not know",
    ]

    lowered = answer_text.lower()

    if len(lowered.split()) < 5:
        return True

    return any(phrase in lowered for phrase in weak_phrases)


def run_one_method(
    strategy: str,
    user_message: str,
    memory: list[dict],
    recent_count: int,
    adaptive_count: int,
    model: str,
    base_url: str,
    api_key: str,
    temperature: float,
    max_tokens: int,
) -> tuple[str, dict]:
    """
    Runs one memory strategy for the same user message.

    This is the key experimental unit:
    same user message, different memory-construction method.
    """

    selected_memory = select_memory(
        memory=memory,
        user_message=user_message,
        strategy=strategy,
        recent_count=recent_count,
        adaptive_count=adaptive_count,
    )

    fallback_used = False

    result = call_llm(
        user_message=user_message,
        selected_memory=selected_memory,
        model=model,
        base_url=base_url,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout_seconds=300,
    )

    # Safe adaptive fallback:
    # try adaptive first; if weak, call again with full memory.
    if strategy == "safe" and answer_looks_weak(result["answer"]):
        fallback_used = True

        full_memory = select_memory(
            memory=memory,
            user_message=user_message,
            strategy="full",
            recent_count=recent_count,
            adaptive_count=adaptive_count,
        )

        second_result = call_llm(
            user_message=user_message,
            selected_memory=full_memory,
            model=model,
            base_url=base_url,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=300,
        )

        # Count both calls because safe fallback really spent both.
        second_result["prompt_tokens"] += result["prompt_tokens"]
        second_result["completion_tokens"] += result["completion_tokens"]
        second_result["total_tokens"] += result["total_tokens"]
        second_result["generation_time_ms"] += result["generation_time_ms"]

        result = second_result
        selected_memory = full_memory

    metadata = {
        "strategy": strategy,
        "selected_memory_ids": [item["id"] for item in selected_memory],
        "selected_memory_texts": [item["text"] for item in selected_memory],
        "memory_items_used": len(selected_memory),
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "total_tokens": result["total_tokens"],
        "generation_time_ms": result["generation_time_ms"],
        "fallback_used": fallback_used,
    }

    return result["answer"], metadata


# ============================================================
# Session state and logging
# ============================================================

def reset_state() -> None:
    st.session_state.messages = []
    st.session_state.memory = []
    st.session_state.log_rows = []
    st.session_state.turn_number = 1


def save_log() -> str:
    os.makedirs("outputs", exist_ok=True)

    path = "outputs/streamlit_side_by_side_chat_log.json"

    with open(path, "w", encoding="utf-8") as file:
        json.dump(st.session_state.log_rows, file, indent=2, ensure_ascii=False)

    return path


def add_memory_item(role: str, text: str) -> None:
    item = {
        "id": f"turn_{st.session_state.turn_number:04d}_{role}",
        "text": f"{role.capitalize()}: {text}",
    }

    st.session_state.turn_number += 1
    st.session_state.memory.append(item)


def render_method_card(label: str, answer: str, metadata: dict) -> None:
    st.markdown(f"### {label}")
    st.markdown(answer)

    with st.expander("Memory and token details"):
        st.write(f"Strategy: {metadata['strategy']}")
        st.write(f"Memory items used: {metadata['memory_items_used']}")
        st.write(f"Selected memory IDs: {', '.join(metadata['selected_memory_ids'])}")
        st.write(f"Prompt tokens: {metadata['prompt_tokens']}")
        st.write(f"Completion tokens: {metadata['completion_tokens']}")
        st.write(f"Total tokens: {metadata['total_tokens']}")
        st.write(f"Generation time: {metadata['generation_time_ms']} ms")
        st.write(f"Fallback used: {metadata['fallback_used']}")

        st.markdown("#### Selected memory text")
        if metadata["selected_memory_texts"]:
            for memory_id, memory_text in zip(
                metadata["selected_memory_ids"],
                metadata["selected_memory_texts"],
            ):
                st.markdown(f"**{memory_id}**")
                st.write(memory_text)
        else:
            st.write("No memory selected.")


def token_comparison_text(method_a: str, meta_a: dict, method_b: str, meta_b: dict) -> str:
    tokens_a = meta_a["total_tokens"]
    tokens_b = meta_b["total_tokens"]

    diff = tokens_a - tokens_b

    if tokens_a > 0:
        reduction_b_vs_a = 100 * diff / tokens_a
    else:
        reduction_b_vs_a = 0.0

    if diff > 0:
        return (
            f"**{method_b}** used **{abs(diff)} fewer tokens** than **{method_a}** "
            f"({reduction_b_vs_a:.1f}% reduction relative to {method_a})."
        )

    if diff < 0:
        return (
            f"**{method_b}** used **{abs(diff)} more tokens** than **{method_a}** "
            f"({abs(reduction_b_vs_a):.1f}% increase relative to {method_a})."
        )

    return f"Both methods used the same number of tokens: **{tokens_a}**."


# ============================================================
# Streamlit UI
# ============================================================

st.set_page_config(
    page_title="Adaptive Memory Agent",
    page_icon="🧠",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    h1 {
        font-size: 2.2rem !important;
        margin-bottom: 0.2rem !important;
    }

    h2, h3 {
        margin-top: 0.5rem !important;
    }

    .app-subtitle {
        color: #A0A0A0;
        font-size: 1rem;
        margin-bottom: 1.5rem;
    }

    .method-card {
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 18px;
        padding: 1.1rem;
        background: rgba(255,255,255,0.035);
        min-height: 220px;
    }

    .metric-row {
        display: flex;
        gap: 0.5rem;
        flex-wrap: wrap;
        margin-top: 0.8rem;
    }

    .metric-pill {
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 999px;
        padding: 0.25rem 0.65rem;
        font-size: 0.82rem;
        color: #D0D0D0;
        background: rgba(255,255,255,0.04);
    }

    .comparison-box {
        border-radius: 14px;
        padding: 0.8rem 1rem;
        background: rgba(70, 130, 180, 0.12);
        border: 1px solid rgba(70, 130, 180, 0.25);
        margin-top: 0.75rem;
    }

    section[data-testid="stSidebar"] {
        width: 330px !important;
    }

    div[data-testid="stChatInput"] {
        margin-top: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


if "messages" not in st.session_state:
    reset_state()


with st.sidebar:
    st.markdown("## ⚙️ Settings")

    method_a = st.selectbox(
        "Left method",
        ["full", "recent", "adaptive", "safe"],
        index=0,
    )

    method_b = st.selectbox(
        "Right method",
        ["full", "recent", "adaptive", "safe"],
        index=2,
    )

    st.divider()

    model = st.selectbox(
        "Model",
        [
            "meta-llama/Llama-3.1-8B-Instruct",
            "google/gemma-4-31b-it",
            "meta-llama/Llama-3.3-70B-Instruct",
        ],
        index=0,
    )

    base_url = st.text_input(
        "Base URL",
        value="https://api.berget.ai/v1",
    )

    api_key_from_env = os.environ.get("OPENAI_API_KEY", "")

    api_key = st.text_input(
        "API key",
        value=api_key_from_env,
        type="password",
    )

    st.divider()

    recent_count = st.slider("Recent memory items", 2, 30, 6)
    adaptive_count = st.slider("Adaptive memory items", 2, 30, 6)
    temperature = st.slider("Temperature", 0.0, 1.0, 0.3, 0.1)
    max_tokens = st.slider("Max answer tokens", 50, 1000, 250, 50)

    st.divider()

    col_reset, col_save = st.columns(2)

    with col_reset:
        if st.button("Reset", use_container_width=True):
            reset_state()
            st.rerun()

    with col_save:
        if st.button("Save", use_container_width=True):
            path = save_log()
            st.success("Saved")

    st.divider()

    st.markdown("### Memory")
    st.caption(f"{len(st.session_state.memory)} stored memory items")

    with st.expander("Inspect memory"):
        if st.session_state.memory:
            for item in st.session_state.memory:
                st.markdown(f"**{item['id']}**")
                st.write(item["text"])
        else:
            st.write("No memory yet.")


st.markdown("# Adaptive Memory Agent")
st.markdown(
    '<div class="app-subtitle">Compare two memory strategies on the same user message, with answer quality and token usage shown side by side.</div>',
    unsafe_allow_html=True,
)

with st.expander("How to test this demo"):
    st.markdown(
        """
        A good test:

        1. Tell the assistant an important fact early.
        2. Send several unrelated messages.
        3. Ask about the early fact later.
        4. Compare whether **full**, **recent**, **adaptive**, or **safe adaptive** remembers it.

        Recommended comparison:

        **Left:** `full`  
        **Right:** `adaptive` or `safe`
        """
    )


def render_compact_method_card(label: str, answer: str, metadata: dict) -> None:
    st.markdown(f"### {label}")

    st.markdown(
        f"""
        <div class="method-card">
            <div>{answer}</div>
            <div class="metric-row">
                <span class="metric-pill">tokens: {metadata['total_tokens']}</span>
                <span class="metric-pill">memory: {metadata['memory_items_used']}</span>
                <span class="metric-pill">time: {metadata['generation_time_ms']} ms</span>
                <span class="metric-pill">fallback: {metadata['fallback_used']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Details"):
        st.write(f"Strategy: {metadata['strategy']}")
        st.write(f"Selected memory IDs: {', '.join(metadata['selected_memory_ids'])}")
        st.write(f"Prompt tokens: {metadata['prompt_tokens']}")
        st.write(f"Completion tokens: {metadata['completion_tokens']}")
        st.write(f"Total tokens: {metadata['total_tokens']}")
        st.write(f"Fallback used: {metadata['fallback_used']}")

        st.markdown("#### Selected memory")
        if metadata["selected_memory_texts"]:
            for memory_id, memory_text in zip(
                metadata["selected_memory_ids"],
                metadata["selected_memory_texts"],
            ):
                st.markdown(f"**{memory_id}**")
                st.write(memory_text)
        else:
            st.write("No memory selected.")


for message in st.session_state.messages:
    if message["role"] == "user":
        with st.chat_message("user"):
            st.markdown(message["content"])

    elif message["role"] == "assistant_comparison":
        with st.chat_message("assistant"):
            st.markdown(f"**Comparison for:** {message['user_message']}")

            col_a, col_b = st.columns(2)

            with col_a:
                render_compact_method_card(
                    label=f"Method A: {message['method_a']}",
                    answer=message["answer_a"],
                    metadata=message["metadata_a"],
                )

            with col_b:
                render_compact_method_card(
                    label=f"Method B: {message['method_b']}",
                    answer=message["answer_b"],
                    metadata=message["metadata_b"],
                )

            st.markdown(
                f"""
                <div class="comparison-box">
                {token_comparison_text(
                    message["method_a"],
                    message["metadata_a"],
                    message["method_b"],
                    message["metadata_b"],
                )}
                </div>
                """,
                unsafe_allow_html=True,
            )


user_message = st.chat_input("Type your message...")

if user_message:
    if not api_key:
        st.error("Missing API key. Paste it in the sidebar or set OPENAI_API_KEY in the terminal.")
        st.stop()

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_message,
        }
    )

    with st.chat_message("user"):
        st.markdown(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Running both memory strategies..."):
            try:
                answer_a, metadata_a = run_one_method(
                    strategy=method_a,
                    user_message=user_message,
                    memory=st.session_state.memory,
                    recent_count=recent_count,
                    adaptive_count=adaptive_count,
                    model=model,
                    base_url=base_url,
                    api_key=api_key,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

                answer_b, metadata_b = run_one_method(
                    strategy=method_b,
                    user_message=user_message,
                    memory=st.session_state.memory,
                    recent_count=recent_count,
                    adaptive_count=adaptive_count,
                    model=model,
                    base_url=base_url,
                    api_key=api_key,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

            except Exception as exc:
                st.error(f"LLM call failed: {exc}")
                st.stop()

        st.markdown(f"**Comparison for:** {user_message}")

        col_a, col_b = st.columns(2)

        with col_a:
            render_compact_method_card(
                label=f"Method A: {method_a}",
                answer=answer_a,
                metadata=metadata_a,
            )

        with col_b:
            render_compact_method_card(
                label=f"Method B: {method_b}",
                answer=answer_b,
                metadata=metadata_b,
            )

        st.markdown(
            f"""
            <div class="comparison-box">
            {token_comparison_text(
                method_a,
                metadata_a,
                method_b,
                metadata_b,
            )}
            </div>
            """,
            unsafe_allow_html=True,
        )

    comparison_message = {
        "role": "assistant_comparison",
        "user_message": user_message,
        "method_a": method_a,
        "method_b": method_b,
        "answer_a": answer_a,
        "answer_b": answer_b,
        "metadata_a": metadata_a,
        "metadata_b": metadata_b,
    }

    st.session_state.messages.append(comparison_message)

    add_memory_item("user", user_message)
    add_memory_item(method_a, answer_a)
    add_memory_item(method_b, answer_b)

    log_row = {
        "timestamp": datetime.now().isoformat(),
        "user_message": user_message,
        "method_a": method_a,
        "method_b": method_b,
        "answer_a": answer_a,
        "answer_b": answer_b,
        "metadata_a": metadata_a,
        "metadata_b": metadata_b,
        "token_difference_a_minus_b": metadata_a["total_tokens"] - metadata_b["total_tokens"],
    }

    st.session_state.log_rows.append(log_row)
    save_log()