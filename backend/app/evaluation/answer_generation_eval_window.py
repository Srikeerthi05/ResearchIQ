import json
import re
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
INSPECT = {8, 10, 13, 15}  # print full answers for these

path = EVAL_DIR / "answer_generation_results_hybrid_150_v2.json"
records = json.loads(path.read_text(encoding="utf-8"))


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def in_context(n, ctx):
    return re.search(rf"(?<![\d.]){re.escape(n)}(?!\.?\d)", ctx) is not None


def chunk_label(c):
    if isinstance(c, dict):
        return f"chunk={c.get('chunk_id', c.get('id', '?'))} page={c.get('page', '?')}"
    return repr(c)[:60]


print(path.name, "\n")
print(f"{'Q':>2} {'status':<8} numbers in answer not found in context")
for r in records:
    if r["status"] != "success":
        print(f"{r['question_number']:>2} FAILED {r.get('error')}")
        continue
    ctx = r["context"].replace(",", "")
    bad = sorted(n for n in numbers(r["answer"]) if not in_context(n, ctx))
    print(f"{r['question_number']:>2} {r['status']:<8} {bad or '-'}")

for r in records:
    if r["status"] == "success" and r["question_number"] in INSPECT:
        print("\n" + "=" * 60)
        print(f"Q{r['question_number']}: {r['question']}")
        print("Chunks:", [chunk_label(c) for c in r["retrieved_chunks"]])
        print("ANSWER:\n" + r["answer"])