import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[3]

REPORT_PATH = (
    PROJECT_ROOT
    / "backend"
    / "app"
    / "evaluation"
    / "answer_evaluation_report.json"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "backend"
    / "app"
    / "evaluation"
    / "evaluation_summary.json"
)


def calculate_metrics(records, score_field):
    scores = [record[score_field] for record in records]

    total = sum(scores)
    maximum = len(scores) * 2

    return {
        "total_score": total,
        "maximum_score": maximum,
        "percentage": round((total / maximum) * 100, 2),
        "fully_correct": scores.count(2),
        "partially_correct": scores.count(1),
        "incorrect": scores.count(0)
    }


def main():
    with open(REPORT_PATH, "r", encoding="utf-8") as file:
        report = json.load(file)

    correctness = calculate_metrics(report, "correctness_score")
    faithfulness = calculate_metrics(report, "faithfulness_score")

    question_results = []

    for record in report:
        question_results.append({
            "question": record["question"],
            "correctness_score": record["correctness_score"],
            "faithfulness_score": record["faithfulness_score"],
            "evaluation_notes": record.get("evaluation_notes", "")
        })

    summary = {
        "total_questions": len(report),
        "scoring_rubric": {
            "0": "Incorrect or unsupported",
            "1": "Partially correct or partially supported",
            "2": "Correct or fully supported"
        },
        "overall_metrics": {
            "correctness": correctness,
            "faithfulness": faithfulness
        },
        "question_results": question_results,
        "evaluation_findings": {
            "correctness_issues": [
                item["question"]
                for item in question_results
                if item["correctness_score"] < 2
            ],
            "faithfulness_issues": [
                item["question"]
                for item in question_results
                if item["faithfulness_score"] < 2
            ]
        }
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, ensure_ascii=False)

    print("\nEvaluation summary generated!")
    print("Total questions:", len(report))
    print(
        f"Correctness: {correctness['total_score']}/"
        f"{correctness['maximum_score']} "
        f"({correctness['percentage']}%)"
    )
    print(
        f"Faithfulness: {faithfulness['total_score']}/"
        f"{faithfulness['maximum_score']} "
        f"({faithfulness['percentage']}%)"
    )
    print("Saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()