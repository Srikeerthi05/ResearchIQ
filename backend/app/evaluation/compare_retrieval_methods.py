
import json
from pathlib import Path


# Locate evaluation directory
EVALUATION_DIR = Path(__file__).resolve().parent

DENSE_FILE = EVALUATION_DIR / "dense_retrieval_results.json"
HYBRID_FILE = EVALUATION_DIR / "hybrid_evaluation_summary.json"

OUTPUT_FILE = EVALUATION_DIR / "retrieval_comparison_report.json"


# Load dense retrieval results
with open(DENSE_FILE, "r", encoding="utf-8") as file:
    dense_data = json.load(file)


# Load hybrid retrieval results
with open(HYBRID_FILE, "r", encoding="utf-8") as file:
    hybrid_data = json.load(file)


# Select the best dense configuration
dense_config = next(
    item for item in dense_data
    if item["configuration"] == "100_20"
)

dense_questions = {
    item["question_number"]: item
    for item in dense_config["question_results"]
}

hybrid_questions = {
    item["question_number"]: item
    for item in hybrid_data["per_question_results"]
}


# Validate question coverage
if set(dense_questions) != set(hybrid_questions):
    raise ValueError(
        "Dense and hybrid results do not contain the same questions."
    )


# Compare individual questions
question_comparisons = []

precision_improved = 0
precision_declined = 0
precision_same = 0

mrr_improved = 0
mrr_declined = 0
mrr_same = 0


for question_number in sorted(dense_questions):

    dense = dense_questions[question_number]
    hybrid = hybrid_questions[question_number]

    dense_precision = dense["precision_at_5"]
    hybrid_precision = hybrid["precision_at_5"]

    dense_mrr = dense["mrr_at_5"]
    hybrid_mrr = hybrid["mrr_at_5"]

    # Precision comparison
    if hybrid_precision > dense_precision:
        precision_status = "Improved"
        precision_improved += 1

    elif hybrid_precision < dense_precision:
        precision_status = "Declined"
        precision_declined += 1

    else:
        precision_status = "Same"
        precision_same += 1

    # MRR comparison
    if hybrid_mrr > dense_mrr:
        mrr_status = "Improved"
        mrr_improved += 1

    elif hybrid_mrr < dense_mrr:
        mrr_status = "Declined"
        mrr_declined += 1

    else:
        mrr_status = "Same"
        mrr_same += 1

    question_comparisons.append({
        "question_number": question_number,
        "question": dense["question"],

        "dense_precision_at_5": dense_precision,
        "hybrid_precision_at_5": hybrid_precision,
        "precision_difference": round(
            hybrid_precision - dense_precision, 4
        ),
        "precision_status": precision_status,

        "dense_mrr_at_5": dense_mrr,
        "hybrid_mrr_at_5": hybrid_mrr,
        "mrr_difference": round(
            hybrid_mrr - dense_mrr, 4
        ),
        "mrr_status": mrr_status
    })


# Overall metrics
dense_precision = dense_config["precision_at_5"]
hybrid_precision = hybrid_data["precision_at_5"]

dense_mrr = dense_config["mrr_at_5"]
hybrid_mrr = hybrid_data["mrr_at_5"]


# Build final report
comparison_report = {
    "dense_retrieval": {
        "configuration": "100_20",
        "total_chunks": dense_config["total_chunks"],
        "precision_at_5": dense_precision,
        "mrr_at_5": dense_mrr
    },

    "hybrid_retrieval": {
        "retrieval_method": hybrid_data["retrieval_method"],
        "precision_at_5": hybrid_precision,
        "mrr_at_5": hybrid_mrr
    },

    "overall_comparison": {
        "precision_difference": round(
            hybrid_precision - dense_precision, 4
        ),
        "mrr_difference": round(
            hybrid_mrr - dense_mrr, 4
        ),
        "precision_improved_questions": precision_improved,
        "precision_declined_questions": precision_declined,
        "precision_unchanged_questions": precision_same,
        "mrr_improved_questions": mrr_improved,
        "mrr_declined_questions": mrr_declined,
        "mrr_unchanged_questions": mrr_same
    },

    "per_question_comparison": question_comparisons
}


# Save report
with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(comparison_report, file, indent=4)


# Display results
print("\nDENSE VS HYBRID RETRIEVAL COMPARISON")
print("=" * 55)

print(f"Dense Precision@5:  {dense_precision:.4f}")
print(f"Hybrid Precision@5: {hybrid_precision:.4f}")

print(f"\nDense MRR@5:        {dense_mrr:.4f}")
print(f"Hybrid MRR@5:       {hybrid_mrr:.4f}")

print("\nQUESTION-LEVEL COMPARISON")
print("-" * 55)

print(
    f"Precision - Improved: {precision_improved}, "
    f"Declined: {precision_declined}, "
    f"Same: {precision_same}"
)

print(
    f"MRR       - Improved: {mrr_improved}, "
    f"Declined: {mrr_declined}, "
    f"Same: {mrr_same}"
)

print("\nPER-QUESTION RESULTS")
print("-" * 55)

for result in question_comparisons:
    print(
        f"Q{result['question_number']:02d} | "
        f"Precision: {result['precision_status']:8s} | "
        f"MRR: {result['mrr_status']}"
    )

print("\nComparison report saved successfully!")
print(f"Location: {OUTPUT_FILE}")
