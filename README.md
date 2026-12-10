# llm-coding-bench

An execution-verified micro-benchmark for evaluating coding LLMs on the subtle edge cases where standard autocomplete and chat benchmarks fall short.

Instead of relying on static string matching or LLM-as-a-judge heuristics, `llm-coding-bench` executes generated code in isolated temporary directories against real `pytest` suites—measuring functional correctness, latency, and token efficiency.

## Quickstart

    export OPENROUTER_API_KEY="sk-or-..."
    uv run bench.py

Or benchmark specific models:

    uv run bench.py anthropic/claude-sonnet-4.6 openai/gpt-5.2-codex

## What It Tests

- **`async-rate-limiter`**: Concurrency safety under `asyncio.gather` without burst overshoots or starvation.
- **`semver-sort-prerelease`**: Spec-compliant SemVer 2.0.0 ordering (pre-release precedence, numeric vs. lexical comparison, build metadata handling).
- **`sql-window-sessionize`**: Gap-and-island sessionization in SQLite without off-by-one boundary bugs.
- **`json-repair-extractor`**: Stateful brace-matching parser that handles nested delimiters inside escaped JSON strings.

## Field Notes & Model Routing Opinions

Based on daily production usage across agentic coding tools (Cursor, Claude Code, custom CLI agents) and benchmark runs:

1. **Multi-File Refactoring & Architecture:** Frontier reasoning models (Claude Sonnet/Opus class) remain the most reliable when editing across 5+ files because they preserve interface contracts and rarely drop existing error handling.
2. **Fast Iteration & Targeted Functions:** Lightweight/Flash-tier models deliver 80–90% of frontier accuracy at ~3–5x lower latency, making them ideal for inline edits, unit test scaffolding, and tight feedback loops.
3. **Common Failure Modes Observed:**
   - **Instruction Drift on Output Constraints:** Even strong models occasionally wrap raw code in Markdown fences despite explicit negative constraints—requiring defensive post-processing in production pipelines.
   - **Regex Over-Reliance:** On stateful parsing tasks (`json-repair-extractor`), weaker models frequently reach for brittle regexes instead of writing a simple character-level state machine.
