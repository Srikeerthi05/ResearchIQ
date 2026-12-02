import httpx

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:1.5b"

# Context window, set explicitly. If a prompt is longer than the window,
# Ollama silently drops the START of it (our instructions and numeric
# evidence). Our longest prompts are roughly 2,000-2,600 tokens, so 4096 leaves
# room for the answer. For this model the KV cache costs roughly 30 KB per
# token, i.e. about 120 MB at 4096 - cheap even on an 8 GB laptop.
NUM_CTX = 4096

# Upper bound on the answer length in tokens. Answers should be one or two
# sentences; this only stops a runaway generation from hitting the timeout.
NUM_PREDICT = 150

# Prefill of a long prompt on a CPU laptop can take well over a minute.
TIMEOUT = httpx.Timeout(300.0, connect=10.0)


def _seconds(nanoseconds):
    return (nanoseconds or 0) / 1e9


def _log_stats(result):
    """One line per call showing where the time went."""
    prompt_tokens = result.get("prompt_eval_count") or 0
    gen_tokens = result.get("eval_count") or 0

    notes = []

    if prompt_tokens + gen_tokens > NUM_CTX * 0.9:
        notes.append("prompt near num_ctx: may be truncated")

    if result.get("done_reason") == "length":
        notes.append("stopped by num_predict limit")

    print(
        f"LLM  prompt_tokens={prompt_tokens} "
        f"prefill={_seconds(result.get('prompt_eval_duration')):.1f}s | "
        f"gen_tokens={gen_tokens} "
        f"gen={_seconds(result.get('eval_duration')):.1f}s | "
        f"load={_seconds(result.get('load_duration')):.1f}s | "
        f"total={_seconds(result.get('total_duration')):.1f}s"
        + (f"   <-- {'; '.join(notes)}" if notes else ""),
        flush=True
    )


def generate_answer(prompt):

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": NUM_CTX,
            "num_predict": 150,
            "num_thread":6
        }
    }

    response = httpx.post(
        OLLAMA_URL,
        json=payload,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    result = response.json()

    try:
        _log_stats(result)
    except Exception:
        pass        # diagnostics must never break an answer

    return result["response"]


if __name__ == "__main__":

    question = "Explain the Transformer architecture in simple terms."

    answer = generate_answer(question)

    print("\nQwen's Answer:\n")
    print(answer)