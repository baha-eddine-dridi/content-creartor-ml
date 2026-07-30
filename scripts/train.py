from __future__ import annotations

import argparse
import json
from pathlib import Path


def row_text(row: dict) -> str:
    if "text" in row:
        return str(row["text"])
    input_payload = row.get("input", {})
    return " ".join([
        str(input_payload.get("topic", "")),
        str(input_payload.get("level", "")),
        " ".join(input_payload.get("requirements", [])),
        " ".join(input_payload.get("preferredBlocks", [])),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Train local free ML models for Opus Lab content generation.")
    parser.add_argument("--dataset", default="data/generated_content_dataset_15k.jsonl")
    parser.add_argument("--model-dir", default="models")
    args = parser.parse_args()

    try:
        import joblib
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.multiclass import OneVsRestClassifier
        from sklearn.preprocessing import MultiLabelBinarizer
        from sklearn.pipeline import make_pipeline
    except Exception as exc:
        print("scikit-learn/joblib are required for training. Install requirements.txt first.")
        raise SystemExit(1) from exc

    dataset_path = Path(args.dataset)
    rows = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) < 100:
        print("Dataset too small for useful training.")
        raise SystemExit(1)

    texts = [row_text(row) for row in rows]
    topic_labels = [row.get("topicLabel", "python.variables") for row in rows]
    difficulty_labels = [int(row.get("difficulty", row.get("output", {}).get("metadata", {}).get("difficulty", 1))) for row in rows]
    block_labels = [row.get("blockLabels", row.get("input", {}).get("preferredBlocks", ["text"])) for row in rows]

    topic_model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2), LogisticRegression(max_iter=1200))
    difficulty_model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2), LogisticRegression(max_iter=1200))

    mlb = MultiLabelBinarizer()
    block_matrix = mlb.fit_transform(block_labels)
    block_model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2),
        OneVsRestClassifier(LogisticRegression(max_iter=1200)),
    )

    topic_model.fit(texts, topic_labels)
    difficulty_model.fit(texts, difficulty_labels)
    block_model.fit(texts, block_matrix)

    retrieval_vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2)
    retrieval_matrix = retrieval_vectorizer.fit_transform(texts)

    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(topic_model, model_dir / "topic_classifier.joblib")
    joblib.dump(difficulty_model, model_dir / "difficulty_classifier.joblib")
    joblib.dump((block_model, mlb), model_dir / "block_multilabel.joblib")
    joblib.dump((retrieval_vectorizer, retrieval_matrix), model_dir / "retrieval_vectorizer.joblib")
    joblib.dump(rows[:2000], model_dir / "retrieval_examples.joblib")
    print(f"Trained on {len(rows)} rows. Models written to {model_dir}")


if __name__ == "__main__":
    main()
