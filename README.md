# Adaptive Memory Agent

This project is for the AI-agent assignment.

It builds a small AI agent that uses Information Retrieval to improve context.

The main idea:

```text
Do not blindly send the whole conversation to the LLM.
Retrieve the memory that is useful for the current question.
```

## Why This Matters

AI agents need context.

But too much context is expensive, slow, and noisy.

Too little context can make the agent forget important old information.

This project compares:

| Agent | Strategy |
| --- | --- |
| Full History Agent | Sends the whole conversation history. |
| Recent History Agent | Sends only the latest turns. |
| Adaptive Memory Agent | Retrieves the most relevant old turns. |
| Safe Adaptive Memory Agent | Uses adaptive memory first, then expands if the answer looks weak. |

## How It Works

The pipeline is:

```text
user question
  -> stored conversation memory
  -> IR-style relevance scoring
  -> selected useful memory
  -> LLM answer
  -> token/latency/quality metrics
```

The Information Retrieval part is the context controller.

It scores each memory item against the current question and selects the most
useful memory items.

## Demo Scenario

The important project detail appears early in the conversation:

```text
The project should be framed as adaptive context allocation.
```

Then many unrelated turns happen.

Later, the user asks:

```text
What framing did my professor want for the project?
```

The expected behavior:

```text
Full History Agent:
  remembers correctly, but uses the most tokens

Recent History Agent:
  uses fewer tokens, but may forget the old detail

Adaptive Memory Agent:
  retrieves the old useful memory and answers with fewer tokens
```

## Run A Free Dry Test

Dry-run mode does not call an API.

```bash
python3 app.py --dry-run
```

This creates:

```text
outputs/agent_results.csv
outputs/agent_results.md
```

## Run With Berget AI

Berget uses an OpenAI-compatible API.

Set your key locally:

```bash
export OPENAI_API_KEY="your_key_here"
```

Run with the cheapest useful model from the screenshots:

```bash
python3 app.py \
  --model meta-llama/Llama-3.1-8B-Instruct \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_llama_8b
```

For a stronger final demo, use:

```bash
python3 app.py \
  --model google/gemma-4-31b-it \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_gemma_31b
```

Or:

```bash
python3 app.py \
  --model meta-llama/Llama-3.3-70B-Instruct \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_llama_70b
```

## Model Cost Notes

From the screenshots:

| Model | Input Price | Output Price | Use |
| --- | ---: | ---: | --- |
| Llama-3.1-8B-Instruct | 0.2 EUR/MT | 0.2 EUR/MT | Cheapest testing |
| gemma-4-31B-it | 0.25 EUR/MT | 0.5 EUR/MT | Good final demo candidate |
| Llama-3.3-70B-Instruct | 0.9 EUR/MT | 0.9 EUR/MT | Stronger final proof |
| Kimi-K2.6 | 0.75 EUR/MT | 3.5 EUR/MT | More expensive output |

`MT` means one million tokens.

Recommended order:

```text
1. Dry run for free.
2. Llama-3.1-8B for cheap API testing.
3. gemma-4-31B-it for a stronger final demo.
4. Llama-3.3-70B only if we want an extra strong result.
```

With 25 EUR credits, this demo should be safe because it is small.

Do not run large dataset experiments on paid API until the small demo works.

For the full budget strategy, see:

```text
API_BUDGET_PLAN.md
```

## Files

```text
app.py
  runs the comparison

memory.py
  stores the demo conversation
  selects full, recent, or adaptive memory

llm.py
  calls the LLM through an OpenAI-compatible API

metrics.py
  computes answer F1 and token/time reductions

agents/full_history_agent.py
  sends the whole conversation history

agents/recent_history_agent.py
  sends only the latest conversation turns

agents/adaptive_memory_agent.py
  retrieves the most relevant old memory turns

agents/safe_adaptive_memory_agent.py
  tries adaptive memory first and falls back if the answer looks weak
```

## Main Result To Report

From our earlier local Mistral test:

| Method | Tokens | Token Reduction | F1 | F1 Retained |
| --- | ---: | ---: | ---: | ---: |
| Full Conversation History | 1884.75 | 0.0% | 0.618348 | 100.0% |
| Recent History Only | 642.75 | 65.9% | 0.264464 | 42.8% |
| Adaptive Memory Selection | 591.50 | 68.6% | 0.544248 | 88.0% |

Interpretation:

```text
Adaptive memory used fewer tokens than recent-only memory,
but achieved more than double the F1.
```

## Report Claim

This project does not try to reproduce the full internal memory system of a
production AI assistant.

Instead, it implements a small transparent prototype of adaptive context
management:

```text
select useful context
avoid unnecessary prompt growth
expand only when needed
measure quality vs tokens
```

This connects AI agents with Information Retrieval because the agent uses
retrieval to decide which memory should enter the prompt.
