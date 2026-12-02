import json
from pathlib import Path
from backend.app.numeric_grounding import is_numeric_question

path = Path(__file__).resolve().parent / "evaluation_dataset.json"
for i, item in enumerate(json.loads(path.read_text(encoding="utf-8")), 1):
    print(i, is_numeric_question(item["question"]), item["question"][:70])