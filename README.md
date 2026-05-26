# Adaptive Context Comparison

This project implements a small AI agent that uses Information Retrieval (IR) to control how much conversation memory is sent to a language model.

The main idea is simple:

```text
Do not blindly send the whole conversation to the LLM.
Retrieve the memory that is useful for the current message.
```

The project compares different context-selection strategies and visualises the trade-off between answer quality, memory usage, and token cost.

## Motivation

AI agents need context to answer correctly. However, long conversations create a problem:

- Sending the full conversation history can be expensive, slow, and noisy.
- Sending only the most recent messages can make the agent forget important older information.
- Adaptive memory tries to select only the previous turns that are relevant to the current user message.

This project treats memory selection as an Information Retrieval problem: stored conversation turns are scored against the current user message, and the most relevant ones are selected as context.

## Compared Memory Strategies

| Strategy | Description |
| --- | --- |
| Full History | Sends the whole stored conversation memory to the LLM. |
| Recent History | Sends only the latest conversation turns. |
| Adaptive Memory | Retrieves the most relevant previous memory items using IR-style scoring. |
| Safe Adaptive Memory | Uses adaptive memory first, then falls back to full memory if the answer looks weak. |

The goal is not necessarily to beat full history in quality. Instead, the goal is to approach full-history performance while using fewer tokens.

## How It Works

The basic pipeline is:

```text
user message
  -> stored conversation memory
  -> IR-style relevance scoring
  -> selected memory context
  -> LLM answer
  -> token / latency / quality comparison
```

The IR component acts as a context controller. It decides which memory items should enter the prompt instead of automatically sending the whole conversation.

## Streamlit App

The main interactive demo is:

```text
streamlit_compare_app.py
```

The app sends the same user message to the LLM twice, using two different memory strategies. It then displays both answers side by side, together with memory usage, selected memory IDs, token usage, generation time, and fallback behaviour.

### 1. Selecting Memory Strategies

![Method selection](docs/images/01-method-selection.png)

The sidebar allows the user to choose two memory strategies to compare. In this example, the left method uses recent memory only, while the right method uses adaptive memory retrieval. This makes it possible to test whether retrieval-based memory can recover relevant older information better than a simple recent-history baseline.

### 2. Choosing the Model and API Endpoint

![Model and API settings](docs/images/02-model-api-settings.png)

The app connects to an OpenAI-compatible API endpoint. The model, base URL, and API key can be configured from the sidebar, allowing the same memory strategies to be tested with different LLMs.

The API key is entered locally and should never be committed to GitHub.

### 3. Controlling Memory and Generation Parameters

![Memory parameters](docs/images/03-memory-parameters.png)

The user can control how many recent memory items are available to the recent-history baseline and how many retrieved memory items are available to the adaptive method. The same panel also controls temperature and maximum answer length.

### 4. Comparing Answers Side by Side

![Side-by-side comparison](docs/images/04-side-by-side-comparison.png)

For each user message, the app sends the same message to the LLM twice:

```text
Method A:
  user message + memory selected by strategy A

Method B:
  user message + memory selected by strategy B
```

The interface then compares the generated answers, selected memory, token usage, generation time, and fallback behaviour.

## Example Demo Scenario

A useful stress test is to put an important fact early in the conversation:

```text
My professor said the project should be framed as adaptive context allocation, not just chatbot memory.
```

Then continue with several unrelated messages. Later, ask:

```text
What framing did my professor want for the project?
```

Expected behaviour:

```text
Full History:
  should answer correctly, but uses the most tokens.

Recent History:
  may forget the old detail if it is no longer recent.

Adaptive Memory:
  should retrieve the relevant old memory and answer with fewer tokens.

Safe Adaptive Memory:
  tries adaptive memory first, then falls back to full history if the answer looks weak.
```

## Installation

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Running the Streamlit App

Set your API key locally:

```bash
export OPENAI_API_KEY="your_key_here"
```

Run the app:

```bash
python -m streamlit run streamlit_compare_app.py
```

Then open the local Streamlit URL shown in the terminal.

## Running the Original Benchmark

The original fixed comparison can be run with:

```bash
python3 app.py --dry-run
```

Dry-run mode does not call an API. It creates:

```text
outputs/agent_results.csv
outputs/agent_results.md
```

To run with an OpenAI-compatible API endpoint:

```bash
python3 app.py \
  --model meta-llama/Llama-3.1-8B-Instruct \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_llama_8b
```

## Files

```text
streamlit_compare_app.py
  main browser app for side-by-side comparison

interactive_chat.py
  terminal-based daily chat interface

app.py
  original fixed benchmark runner

memory.py
  stores the demo conversation and memory-selection logic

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

docs/images/
  screenshots used in the README walkthrough

example_outputs/
  example output files from dry runs
```

## Main Result To Report

From an earlier local Mistral test:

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

This supports the idea that retrieval-based memory can preserve useful context while reducing unnecessary prompt growth.

## Project Claim

This project does not try to reproduce the full internal memory system of a production AI assistant.

Instead, it implements a small transparent prototype of adaptive context management:

```text
select useful context
avoid unnecessary prompt growth
expand only when needed
measure quality vs tokens
```

The project connects AI agents with Information Retrieval because the agent uses retrieval to decide which memory should enter the prompt.