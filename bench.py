import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_MODELS = [
    "anthropic/claude-sonnet-4.6",
    "openai/gpt-5.2-codex",
    "google/gemini-3-flash-preview",
    "deepseek/deepseek-v3.2",
]


def strip_markdown_fences(code: str) -> str:
    code = code.strip()
    match = re.search(r"```(?:python)?\n(.*?)```", code, re.DOTALL)
    return match.group(1).strip() if match else code


async def query_model(
    client: httpx.AsyncClient, api_key: str, model: str, prompt: str
) -> tuple[str, float, int]:
    start = time.perf_counter()
    resp = await client.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "temperature": 0.0,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a senior software engineer. Output clean, production-ready Python code only.",
                },
                {"role": "user", "content": prompt},
            ],
        },
        timeout=90.0,
    )
    resp.raise_for_status()
    elapsed = time.perf_counter() - start
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    tokens = data.get("usage", {}).get("completion_tokens", 0)
    return strip_markdown_fences(content), elapsed, tokens


def verify_solution(solution_code: str, test_code: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        (tmp / "solution.py").write_text(solution_code, encoding="utf-8")
        (tmp / "test_solution.py").write_text(test_code, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = str(tmp)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(tmp / "test_solution.py")],
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        passed = proc.returncode == 0
        reason = "PASS" if passed else (proc.stdout + proc.stderr).strip().splitlines()[-1]
        return passed, reason


async def run_benchmark(models: list[str], tasks: list[dict]) -> None:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENROUTER_API_KEY in your environment first.")

    rows = []
    async with httpx.AsyncClient() as client:
        for model in models:
            for task in tasks:
                try:
                    code, latency, tokens = await query_model(
                        client, api_key, model, task["prompt"]
                    )
                    passed, detail = verify_solution(code, task["test_code"])
                    status = "✅ PASS" if passed else f"❌ FAIL ({detail[:45]})"
                except Exception as exc:
                    latency, tokens, status = 0.0, 0, f"⚠️ ERROR ({exc})"

                rows.append((model, task["id"], status, f"{latency:.2f}s", tokens))
                print(f"[{model}] {task['id']}: {status} ({latency:.2f}s)")

    report = [
        "# Benchmark Results\n",
        "| Model | Task | Result | Latency | Output Tokens |",
        "| :--- | :--- | :--- | :---: | :---: |",
    ]
    for r in rows:
        report.append(f"| `{r[0]}` | `{r[1]}` | {r[2]} | {r[3]} | {r[4]} |")

    Path("RESULTS.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\nSaved full report to RESULTS.md")


if __name__ == "__main__":
    tasks_data = json.loads(Path("tasks.json").read_text(encoding="utf-8"))
    selected_models = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_MODELS
    asyncio.run(run_benchmark(selected_models, tasks_data))
