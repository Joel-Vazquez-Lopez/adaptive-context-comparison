# API Budget Plan

This file explains how to use the API credits carefully.

The goal is:

```text
Build everything for free first.
Spend credits only to produce final proof/results.
```

## What We Want To Prove

We do not only want to show that the system is cheap.

We want to show that it is useful:

```text
Full history:
  remembers, but expensive

Recent history:
  cheap, but forgets

Adaptive memory:
  retrieves the useful old context and keeps quality with fewer tokens
```

The capability we want to demonstrate is:

```text
The adaptive agent can remember the right old information without sending the
entire conversation to the model.
```

## Model Prices From Berget Screenshots

| Model | Input Price | Output Price | Best Use |
| --- | ---: | ---: | --- |
| `meta-llama/Llama-3.1-8B-Instruct` | 0.2 EUR/MT | 0.2 EUR/MT | cheap API test |
| `google/gemma-4-31b-it` | 0.25 EUR/MT | 0.5 EUR/MT | best value final demo |
| `meta-llama/Llama-3.3-70B-Instruct` | 0.9 EUR/MT | 0.9 EUR/MT | one stronger proof run |
| `moonshotai/Kimi-K2.6` | 0.75 EUR/MT | 3.5 EUR/MT | avoid unless needed |

`MT` means one million tokens.

## Updated Budget Split

We now have three credit pools:

```text
Small account:
  about 5 USD
  use this first for the AI assignment

Main account:
  about 25 EUR
  save this for the larger adaptive-context research project

Backup account:
  about 25 USD
  keep this for stronger validation, reruns, or final polish
```

Recommended split:

| Purpose | Account | Budget | Model |
| --- | --- | ---: | --- |
| AI assignment demo | Small account | about 5 USD | 8B test, 31B final |
| Main research project | Main account | about 25 EUR | 31B main proof, optional 70B |
| Backup / final polish | Backup account | about 25 USD | 70B validation or reruns |

This is better because the assignment only needs one clean working demo.

The main research project needs the stronger evidence.

The backup account should not be used first. It is there in case:

```text
- an API run fails
- we need to rerun a final table
- the 31B result is promising and we want a 70B confirmation
- we want one cleaner model result for the final presentation
```

## Spending Strategy

Use this order:

```text
1. Dry-run
2. Ollama/local test
3. Cheap 8B API test on the small account
4. 31B assignment final result on the small account
5. Save the 25 EUR account for the big project
```

Do not start with expensive models.

## Small Account Plan For The AI Assignment

Use the small 5 USD account only for this assignment/demo.

Goal:

```text
Get one clean real-model result that proves the adaptive memory agent works.
```

Run order:

```text
1. Dry-run locally
2. One 8B API test
3. One 31B final demo run
4. Stop
```

Do not run repeated experiments on this account.

## For This Adaptive-Memory Demo

First run for free:

```bash
python3 app.py --dry-run
```

Then run the cheapest API test:

```bash
export OPENAI_API_KEY="your_key_here"

python3 app.py \
  --model meta-llama/Llama-3.1-8B-Instruct \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_llama_8b
```

Then run the better final demo:

```bash
python3 app.py \
  --model google/gemma-4-31b-it \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_gemma_31b
```

Optional stronger proof:

```bash
python3 app.py \
  --model meta-llama/Llama-3.3-70B-Instruct \
  --base-url https://api.berget.ai/v1 \
  --output-dir outputs/berget_llama_70b
```

For the AI assignment, only run the 70B model if the 31B result fails or if the
small account still has enough credit and we want an extra screenshot/table.

## How To Show Capability

The best capability demo is not a huge benchmark.

It is a clear failure/success case:

```text
Important detail appears early.
Many unrelated turns happen.
Later question needs the old detail.
Recent-only agent misses it.
Adaptive-memory agent retrieves it.
```

That shows the system is doing something useful:

```text
It is not only using fewer tokens.
It is selecting better context.
```

## Final Table To Show

Use this table:

| Model | Agent | Tokens | Token Reduction | F1 | F1 Retained | Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gemma-4-31b-it | Full History | ... | 0.0% | ... | 100.0% | ... |
| gemma-4-31b-it | Recent History | ... | ... | ... | ... | ... |
| gemma-4-31b-it | Adaptive Memory | ... | ... | ... | ... | ... |
| gemma-4-31b-it | Safe Adaptive Memory | ... | ... | ... | ... | ... |

## For The Big Research Project

Save the full 25 EUR account for the main project.

Do not run every old mode on paid API.

Use only the most important comparison:

```text
Full context baseline
Recent/basic baseline
Our adaptive system
```

Use small samples first:

```text
20-50 examples
```

Main project paid-run plan:

```text
1. Use Ollama/local runs for debugging.
2. Use 31B for the final main comparison.
3. Use one 70B run only for the most important final proof.
4. Avoid Kimi unless there is a specific reason.
```

If the main 25 EUR account gets low, use the backup 25 USD account only for:

```text
final reruns
one strong 70B validation
presentation-quality proof
```

The main project should spend credits on showing capability:

```text
Full context baseline
Simple baseline
Our adaptive system
```

The goal is a clean table that shows:

```text
quality retained
tokens reduced
latency reduced
fallback behavior
```

## Main Rule

```text
Free/local runs are for development.
Paid API runs are for final evidence.
```
