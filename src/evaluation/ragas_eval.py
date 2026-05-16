import json
import os
from datetime import datetime
from typing import List, Dict, Any


def run_ragas_evaluation(
    chain,
    llm,
    test_questions_path: str = "data/test_questions.json",
    output_dir: str = "evaluation_results",
) -> Dict[str, Any]:
    """
    Run RAGAS evaluation over a test set.
    Returns dict of metric scores.
    """
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_recall,
            context_precision,
        )
    except ImportError:
        return {"error": "ragas/datasets not installed. Run: pip install ragas datasets"}

    if not os.path.exists(test_questions_path):
        return {"error": f"Test questions file not found at {test_questions_path}"}

    with open(test_questions_path, "r") as f:
        test_data = json.load(f)

    questions, answers, contexts, ground_truths = [], [], [], []

    for item in test_data:
        q = item["question"]
        gt = item.get("ground_truth", "")

        try:
            result = chain.invoke({"question": q})
            answer = result.get("answer", "")
            source_docs = result.get("source_documents", [])
            ctx = [doc.page_content for doc in source_docs]
        except Exception as e:
            answer = ""
            ctx = []

        questions.append(q)
        answers.append(answer)
        contexts.append(ctx)
        ground_truths.append(gt)

    dataset = Dataset.from_dict({
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    })

    try:
        result = evaluate(
            dataset,
            metrics=[
                faithfulness,
                answer_relevancy,
                context_recall,
                context_precision,
            ],
        )
        scores = {
            "faithfulness": round(float(result["faithfulness"]), 4),
            "answer_relevancy": round(float(result["answer_relevancy"]), 4),
            "context_recall": round(float(result["context_recall"]), 4),
            "context_precision": round(float(result["context_precision"]), 4),
            "evaluated_at": datetime.utcnow().isoformat(),
            "num_questions": len(questions),
        }
    except Exception as e:
        scores = {"error": str(e)}

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"ragas_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w") as f:
        json.dump(scores, f, indent=2)

    return scores
