#!/usr/bin/env python3

# Main file for the AI agent assignment.
#
# It runs four agents on the same question:
# - Full History Agent
# - Recent History Agent
# - Adaptive Memory Agent
# - Safe Adaptive Memory Agent

import argparse
import os

from agents import adaptive_memory_agent
from agents import full_history_agent
from agents import recent_history_agent
from agents import safe_adaptive_memory_agent
from memory import QUESTION
from metrics import add_comparison_numbers, save_csv, save_markdown


def print_results(rows):
    print("Question:")
    print(QUESTION)

    for row in rows:
        print()
        print(row["agent"])
        print("-" * len(row["agent"]))
        print("Memory items:", row["memory_items_used"])
        print("Selected memory:", row["selected_memory_ids"])
        print("Tokens:", row["total_tokens"], f"({row['token_reduction_vs_full']} vs full)")
        print("Time:", row["generation_time_ms"], "ms", f"({row['time_reduction_vs_full']} vs full)")
        print("F1:", row["answer_f1"], f"({row['f1_retained_vs_full']} vs full)")
        print("Fallback used:", row["fallback_used"])
        print("Answer:", row["answer"])


def main():
    parser = argparse.ArgumentParser()

    # API/model settings.
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "meta-llama/Llama-3.1-8B-Instruct"))
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.berget.ai/v1"))
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--timeout-seconds", type=int, default=300)

    # Agent settings.
    parser.add_argument("--recent-count", type=int, default=4)
    parser.add_argument("--adaptive-count", type=int, default=4)
    parser.add_argument("--output-dir", default="outputs")
    parser.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()

    rows = [
        full_history_agent.answer(args),
        recent_history_agent.answer(args),
        adaptive_memory_agent.answer(args),
        safe_adaptive_memory_agent.answer(args),
    ]

    rows = add_comparison_numbers(rows)

    save_csv(os.path.join(args.output_dir, "agent_results.csv"), rows)
    save_markdown(os.path.join(args.output_dir, "agent_results.md"), rows)

    print_results(rows)
    print()
    print("Wrote results to:", args.output_dir)


if __name__ == "__main__":
    main()
