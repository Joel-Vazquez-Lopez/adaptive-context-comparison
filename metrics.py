# This file has the simple scoring and output helpers.

import csv
import os
import re

from memory import REFERENCE_ANSWER


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def token_f1(answer, reference):
    # Simple answer-quality metric.
    # It measures word overlap between the model answer and the reference answer.
    answer_tokens = tokenize(answer)
    reference_tokens = tokenize(reference)
    if not answer_tokens or not reference_tokens:
        return 0

    answer_counts = {}
    reference_counts = {}

    for token in answer_tokens:
        answer_counts[token] = answer_counts.get(token, 0) + 1

    for token in reference_tokens:
        reference_counts[token] = reference_counts.get(token, 0) + 1

    overlap = 0
    for token, count in answer_counts.items():
        overlap += min(count, reference_counts.get(token, 0))

    if overlap == 0:
        return 0

    precision = overlap / len(answer_tokens)
    recall = overlap / len(reference_tokens)
    return (2 * precision * recall) / (precision + recall)


def answer_score(answer):
    return round(token_f1(answer, REFERENCE_ANSWER), 6)


def percent(value):
    return f"{value * 100:.1f}%"


def add_comparison_numbers(rows):
    # Compare every agent with the Full History Agent.
    full = rows[0]
    full_tokens = full["total_tokens"]
    full_time = full["generation_time_ms"]
    full_f1 = full["answer_f1"]

    for row in rows:
        row["token_reduction_vs_full"] = percent(1 - row["total_tokens"] / full_tokens)

        if full_time > 0:
            row["time_reduction_vs_full"] = percent(1 - row["generation_time_ms"] / full_time)
        else:
            row["time_reduction_vs_full"] = "0.0%"

        if full_f1 > 0:
            row["f1_retained_vs_full"] = percent(row["answer_f1"] / full_f1)
        else:
            row["f1_retained_vs_full"] = "0.0%"

    return rows


def save_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def save_markdown(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    headers = list(rows[0].keys())
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(row[header]) for header in headers) + " |")

    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
