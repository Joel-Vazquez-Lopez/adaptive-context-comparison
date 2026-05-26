# Adaptive Memory Agent: Report Draft

## Introduction

This project implements a small AI agent with adaptive memory retrieval. The
goal is to improve the agent's context management using Information Retrieval.
Instead of sending the full conversation history to the language model, the
agent retrieves the memory turns that are most relevant to the current question.

## Method

The system compares four agents:

1. Full History Agent: sends all previous conversation turns.
2. Recent History Agent: sends only the latest turns.
3. Adaptive Memory Agent: retrieves the most relevant old turns.
4. Safe Adaptive Memory Agent: starts with adaptive memory and expands if the
   answer looks weak.

The adaptive agent uses a lightweight lexical relevance score. Each memory item
is compared with the current question, and the highest-scoring memories are sent
to the LLM.

## Relation To Information Retrieval

The project extends an AI agent with an IR-based context tool. The agent is not
only generating text; it retrieves useful memory before answering. This is a
memory retrieval problem where previous conversation turns are treated as
retrievable context items.

## Preliminary Result

In an earlier local Mistral run, adaptive memory selection reduced tokens by
68.6% while retaining 88.0% of full-history F1. It also achieved more than
double the F1 of recent-only memory while using fewer tokens.

This suggests that adaptive memory is not only shortening the prompt. It is
selecting better context.

## Reflection On AI Coding Tools

AI coding tools were useful for quickly creating the experiment structure,
generating commented code, and comparing possible designs. However, the results
and code still needed to be checked manually. The most important part was not
just accepting generated code, but understanding what each component does:
memory storage, context selection, LLM calling, and metrics.

## Limitations

The current system is a small prototype. It uses simple lexical scoring rather
than transformer embeddings or cross-encoder reranking. The evaluation is also
small and should be expanded with stronger models and more conversations.

## Future Work

Future versions could add:

- transformer embeddings for better semantic memory retrieval
- memory summarization
- prompt caching
- larger benchmark evaluation
- tool actions such as document search or memory update

The broader idea is adaptive context allocation: the agent should decide which
information deserves space in the LLM prompt.
