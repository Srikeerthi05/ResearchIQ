
import json
from pathlib import Path


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]
EVALUATION_DIR = PROJECT_ROOT / "backend" / "app" / "evaluation"

DENSE_REPORT = EVALUATION_DIR / "dense_answer_evaluation_report.json"
HYBRID_REPORT = EVALUATION_DIR / "hybrid_answer_evaluation_report.json"

OUTPUT_PATH = EVALUATION_DIR / "answer_generation_comparison_summary.json"


# --------------------------------------------------
# RETRIEVAL METRICS FROM PREVIOUS EXPERIMENTS
# --------------------------------------------------

RETRIEVAL_METRICS = {
    "dense": {
        "precision_at_5": 0.4933,
        "mrr_at_5": 0.8556
    },
    "hybrid": {
        "precision_at_5": 0.5467,
        "mrr_at_5": 0.8267
    }
}


# --------------------------------------------------
# LOAD EVALUATION REPORTS
# --------------------------------------------------

def load_report(path):

    if not path.exists():
        raise FileNotFoundError(f"Report not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"Expected a list of questions in {path.name}")

    return data


# --------------------------------------------------
# VALIDATE AND INDEX QUESTIONS
# --------------------------------------------------

def index_questions(report, method):

    indexed = {}

    for item in report:

        question = item.get("question")

        if not question:
            raise ValueError(f"Question missing in {method} report.")

        if question in indexed:
            raise ValueError(f"Duplicate question in {method} report: {question}")

        for score_key in ("correctness_score", "faithfulness_score"):

            score = item.get(score_key)

            if not isinstance(score, int) or score not in (0, 1, 2):
                raise ValueError(
                    f"Invalid {score_key} for {method}: {question}"
                )

        indexed[question] = item

    return indexed


# --------------------------------------------------
# CALCULATE SCORE SUMMARY
# --------------------------------------------------

def calculate_score_summary(report):

    total_questions = len(report)
    max_score = total_questions * 2

    correctness_scores = [
        item["correctness_score"] for item in report
    ]

    faithfulness_scores = [
        item["faithfulness_score"] for item in report
    ]

    correctness_total = sum(correctness_scores)
    faithfulness_total = sum(faithfulness_scores)

    return {
        "total_questions": total_questions,

        "correctness": {
            "total": correctness_total,
            "maximum": max_score,
            "percentage": round(
                correctness_total / max_score * 100, 2
            ),
            "fully_correct": correctness_scores.count(2),
            "partially_correct": correctness_scores.count(1),
            "incorrect": correctness_scores.count(0)
        },

        "faithfulness": {
            "total": faithfulness_total,
            "maximum": max_score,
            "percentage": round(
                faithfulness_total / max_score * 100, 2
            ),
            "fully_faithful": faithfulness_scores.count(2),
            "partially_faithful": faithfulness_scores.count(1),
            "unfaithful": faithfulness_scores.count(0)
        }
    }


# --------------------------------------------------
# COMPARE INDIVIDUAL QUESTIONS
# --------------------------------------------------

def compare_questions(dense_questions, hybrid_questions):

    if set(dense_questions) != set(hybrid_questions):

        missing_in_hybrid = set(dense_questions) - set(hybrid_questions)
        missing_in_dense = set(hybrid_questions) - set(dense_questions)

        raise ValueError(
            "Question mismatch between reports.\n"
            f"Missing in hybrid: {missing_in_hybrid}\n"
            f"Missing in dense: {missing_in_dense}"
        )

    results = []

    correctness = {
        "improved": 0,
        "declined": 0,
        "same": 0
    }

    faithfulness = {
        "improved": 0,
        "declined": 0,
        "same": 0
    }

    for question in dense_questions:

        dense = dense_questions[question]
        hybrid = hybrid_questions[question]

        dense_correctness = dense["correctness_score"]
        hybrid_correctness = hybrid["correctness_score"]

        dense_faithfulness = dense["faithfulness_score"]
        hybrid_faithfulness = hybrid["faithfulness_score"]

        correctness_difference = (
            hybrid_correctness - dense_correctness
        )

        faithfulness_difference = (
            hybrid_faithfulness - dense_faithfulness
        )

        def classify(difference):

            if difference > 0:
                return "improved"

            if difference < 0:
                return "declined"

            return "same"

        correctness_status = classify(correctness_difference)
        faithfulness_status = classify(faithfulness_difference)

        correctness[correctness_status] += 1
        faithfulness[faithfulness_status] += 1

        results.append({
            "question": question,

            "dense": {
                "correctness": dense_correctness,
                "faithfulness": dense_faithfulness
            },

            "hybrid": {
                "correctness": hybrid_correctness,
                "faithfulness": hybrid_faithfulness
            },

            "difference": {
                "correctness": correctness_difference,
                "faithfulness": faithfulness_difference
            }
        })

    return {
        "per_question_results": results,
        "correctness_comparison": correctness,
        "faithfulness_comparison": faithfulness
    }


# --------------------------------------------------
# MAIN COMPARISON
# --------------------------------------------------

def main():

    print("\nDENSE VS HYBRID ANSWER GENERATION COMPARISON")
    print("=" * 55)

    dense_report = load_report(DENSE_REPORT)
    hybrid_report = load_report(HYBRID_REPORT)

    dense_questions = index_questions(dense_report, "dense")
    hybrid_questions = index_questions(hybrid_report, "hybrid")

    if not dense_report:
        raise ValueError("Dense evaluation report is empty.")

    if not hybrid_report:
        raise ValueError("Hybrid evaluation report is empty.")

    if len(dense_report) != len(hybrid_report):
        raise ValueError("Dense and hybrid reports have different question counts.")

    dense_summary = calculate_score_summary(dense_report)
    hybrid_summary = calculate_score_summary(hybrid_report)

    question_comparison = compare_questions(
        dense_questions,
        hybrid_questions
    )

    correctness_improvement = (
        hybrid_summary["correctness"]["total"]
        - dense_summary["correctness"]["total"]
    )

    faithfulness_improvement = (
        hybrid_summary["faithfulness"]["total"]
        - dense_summary["faithfulness"]["total"]
    )

    # --------------------------------------------------
    # FINAL REPORT
    # --------------------------------------------------

    comparison_report = {

        "experiment": "Dense vs Hybrid Retrieval and Answer Generation",

        "total_questions": len(dense_report),

        "answer_quality": {
            "dense": dense_summary,
            "hybrid": hybrid_summary,

            "score_improvement": {
                "correctness": correctness_improvement,
                "faithfulness": faithfulness_improvement
            }
        },

        "retrieval_performance": RETRIEVAL_METRICS,

        "question_level_comparison": question_comparison,

        "conclusion": {
            "answer_correctness": (
                "Hybrid" if correctness_improvement > 0
                else "Dense" if correctness_improvement < 0
                else "Tie"
            ),

            "answer_faithfulness": (
                "Hybrid" if faithfulness_improvement > 0
                else "Dense" if faithfulness_improvement < 0
                else "Tie"
            ),

            "retrieval_precision": (
                "Hybrid"
                if RETRIEVAL_METRICS["hybrid"]["precision_at_5"]
                > RETRIEVAL_METRICS["dense"]["precision_at_5"]
                else "Dense"
            ),

            "retrieval_mrr": (
                "Hybrid"
                if RETRIEVAL_METRICS["hybrid"]["mrr_at_5"]
                > RETRIEVAL_METRICS["dense"]["mrr_at_5"]
                else "Dense"
            )
        }
    }

    # --------------------------------------------------
    # SAVE JSON REPORT
    # --------------------------------------------------

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            comparison_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------
    # PRINT RESULTS
    # --------------------------------------------------

    print("\nANSWER QUALITY")
    print("-" * 55)

    print(
        f"Dense Correctness:  "
        f"{dense_summary['correctness']['total']}/"
        f"{dense_summary['correctness']['maximum']} "
        f"({dense_summary['correctness']['percentage']}%)"
    )

    print(
        f"Hybrid Correctness: "
        f"{hybrid_summary['correctness']['total']}/"
        f"{hybrid_summary['correctness']['maximum']} "
        f"({hybrid_summary['correctness']['percentage']}%)"
    )

    print(
        f"Correctness Improvement: +{correctness_improvement} points"
    )

    print()

    print(
        f"Dense Faithfulness:  "
        f"{dense_summary['faithfulness']['total']}/"
        f"{dense_summary['faithfulness']['maximum']} "
        f"({dense_summary['faithfulness']['percentage']}%)"
    )

    print(
        f"Hybrid Faithfulness: "
        f"{hybrid_summary['faithfulness']['total']}/"
        f"{hybrid_summary['faithfulness']['maximum']} "
        f"({hybrid_summary['faithfulness']['percentage']}%)"
    )

    print(
        f"Faithfulness Improvement: +{faithfulness_improvement} points"
    )

    print("\nRETRIEVAL PERFORMANCE")
    print("-" * 55)

    for method, metrics in RETRIEVAL_METRICS.items():

        print(f"\n{method.upper()}")

        print(
            f"Precision@5: {metrics['precision_at_5']:.4f}"
        )

        print(
            f"MRR@5:       {metrics['mrr_at_5']:.4f}"
        )

    print("\nQUESTION-LEVEL COMPARISON")
    print("-" * 55)

    print(
        "Correctness - "
        f"Improved: {question_comparison['correctness_comparison']['improved']}, "
        f"Declined: {question_comparison['correctness_comparison']['declined']}, "
        f"Same: {question_comparison['correctness_comparison']['same']}"
    )

    print(
        "Faithfulness - "
        f"Improved: {question_comparison['faithfulness_comparison']['improved']}, "
        f"Declined: {question_comparison['faithfulness_comparison']['declined']}, "
        f"Same: {question_comparison['faithfulness_comparison']['same']}"
    )

    print("\nOVERALL CONCLUSION")
    print("-" * 55)

    for metric, winner in comparison_report["conclusion"].items():

        print(f"{metric.replace('_', ' ').title()}: {winner}")

    print("\nComparison report saved successfully!")
    print(f"Location: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
