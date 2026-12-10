# llm-coding-bench
Execution-verified Python micro-benchmark evaluating coding LLMs on concurrency, parsing, and structured output edge cases via automated pytest suites.
# llm-coding-bench

An execution-verified micro-benchmark for evaluating coding LLMs on the subtle edge cases where standard autocomplete and chat benchmarks fall short.

Instead of relying on static string matching or LLM-as-a-judge heuristics, `llm-coding-bench` executes generated code in isolated temporary directories against real `pytest` suites—measuring functional correctness, latency, and token efficiency.

## Quickstart

```bash
export OPENROUTER_API_KEY="sk-or-..."
uv run bench.py
