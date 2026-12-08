import os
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


def _ollama(prompt):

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

class LLMBusy(Exception):
    """All configured cloud providers failed."""
    pass


PROVIDERS = {
    "groq": {
        "base": os.getenv(
            "GROQ_BASE_URL",
            "https://api.groq.com/openai/v1"
        ),
        "key": "GROQ_API_KEY",
        "model": os.getenv("GROQ_MODEL", ""),
        "seed": True,
    },
    "gemini": {
        "base": os.getenv(
            "GEMINI_BASE_URL",
            "https://generativelanguage.googleapis.com/v1beta/openai"
        ),
        "key": "GEMINI_API_KEY",
        "model": os.getenv("GEMINI_MODEL", ""),
        "seed": False,
    },
    "cerebras": {
        "base": os.getenv(
            "CEREBRAS_BASE_URL",
            "https://api.cerebras.ai/v1"
        ),
        "key": "CEREBRAS_API_KEY",
        "model": os.getenv("CEREBRAS_MODEL", ""),
        "seed": False,
    },
}


def _openai_compat(name, prompt, max_tokens=150):

    cfg = PROVIDERS.get(name)

    if cfg is None:
        raise LLMBusy("Unknown provider")

    key = os.getenv(cfg["key"])

    if not key or not cfg["model"]:
        raise LLMBusy(f"{name} not configured")

    body = {
        "model": cfg["model"],
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0,
        "max_tokens": 512 if name == "groq" else max_tokens,
    }

    if cfg["seed"]:
        body["seed"] = 42
    if name == "groq" and "gpt-oss" in cfg["model"]:
        body["reasoning_effort"] = "low"
    response = httpx.post(
        f"{cfg['base'].rstrip('/')}/chat/completions",
        headers={
            "Authorization": f"Bearer {key}"
        },
        json=body,
        timeout=30.0
    )

    if response.status_code == 429:
        raise LLMBusy(f"{name} rate-limited")

    if response.is_error:
        print(
            f"{name} HTTP status: {response.status_code}",
            flush=True
    )
    
    response.raise_for_status()

    result = response.json()

    answer = result["choices"][0]["message"]["content"]

    if not answer or not answer.strip():
        raise LLMBusy(f"{name} returned an empty answer")

    return answer.strip()


def generate_answer(prompt):

    backend = os.getenv(
        "LLM_BACKEND",
        "ollama"
    ).lower()

    if backend == "ollama":
        return _ollama(prompt)

    if backend != "openai_compat":
        raise ValueError("Invalid LLM_BACKEND")

    providers = os.getenv(
        "LLM_PROVIDERS",
        "groq,gemini"
    ).split(",")

    errors = []

    for name in providers:

        name = name.strip()

        try:

            answer = _openai_compat(
                name,
                prompt,
                max_tokens=NUM_PREDICT
            )

            print(
                f"LLM provider: {name}",
                flush=True
            )

            return answer

        except (
            LLMBusy,
            httpx.HTTPError,
            KeyError,
            IndexError,
            ValueError,
            TypeError
        ) as e:

            errors.append(name)

            print(
                f"Provider {name} failed: "
                f"{type(e).__name__}: {e}",
                flush=True
            )

    raise LLMBusy(
        "All configured providers unavailable"
    )
if __name__ == "__main__":

    question = "Explain the Transformer architecture in simple terms."

    answer = _ollama(question)

    print("\nQwen's Answer:\n")
    print(answer)