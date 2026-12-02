import json
import re
from pathlib import Path

d = Path(__file__).resolve().parent
records = json.loads(max(d.glob("answer_generation_window0_*.json")).read_text(encoding="utf-8"))

checks = {
    11: ["12 hours", "100,000", "3.5 days", "8 P100"],
    13: ["dropout", "0.1"],
    15: ["92.7", "91.3", "semi-supervised", "Table 4"],
}

for q, terms in checks.items():
    ctx = records[q - 1]["context"]
    print(f"Q{q}:", {t: (t in ctx) for t in terms})

ctx15 = records[14]["context"]
for term in ["91.3", "92.7"]:
    for m in list(re.finditer(re.escape(term), ctx15))[:3]:
        print(f"\n[{term}] ...{ctx15[max(0, m.start() - 200): m.end() + 200]!r}")