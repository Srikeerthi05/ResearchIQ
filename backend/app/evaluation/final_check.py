import datetime
import json
import sys
from pathlib import Path

d = Path(__file__).resolve().parent
files = sorted(d.glob("answer_generation_*.json"), key=lambda p: p.stat().st_mtime)
path = Path(sys.argv[1]) if len(sys.argv) > 1 else files[-1]
ts = datetime.datetime.fromtimestamp

print("results file:", path.name, ts(path.stat().st_mtime))
print("numeric_grounding.py edited:", ts((d.parent / "numeric_grounding.py").stat().st_mtime))

records = json.loads(path.read_text(encoding="utf-8"))
for q in (8, 10):
    r = records[q - 1]
    print(f"\nQ{q}: {r['question']}\n{r['answer']}")

ctx = records[9]["context"]
print()
for term in ["36M", "4.5 million", "French", "German", "byte-pair", "word-piece"]:
    print(f"Q10 context contains {term!r}:", term in ctx)