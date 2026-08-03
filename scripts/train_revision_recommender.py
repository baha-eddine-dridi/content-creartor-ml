from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

FEATURE_NAMES = [
    "wrongAnswersCount",
    "attemptCount",
    "questionDifficulty",
    "lessonProgressRate",
    "daysSinceLastWrongAnswer",
    "conceptCount",
    "hasPythonConcept",
    "hasCssConcept",
    "hasUxConcept",
]


def features(row: dict) -> list[float]:
    concepts = [str(concept).lower() for concept in row.get("concepts", [])]
    return [
        float(row.get("wrongAnswersCount", 0)),
        float(row.get("attemptCount", 1)),
        float(row.get("questionDifficulty", 1)),
        float(row.get("lessonProgressRate", 0)),
        float(row.get("daysSinceLastWrongAnswer", 0)),
        float(len(concepts)),
        1.0 if any(concept.startswith("python") for concept in concepts) else 0.0,
        1.0 if any(concept.startswith("css") or concept.startswith("web") for concept in concepts) else 0.0,
        1.0 if any(concept.startswith("ux") for concept in concepts) else 0.0,
    ]


def load_dataset(path: Path) -> tuple[list[list[float]], list[str]]:
    x_rows: list[list[float]] = []
    y_rows: list[str] = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            row = json.loads(line)
            x_rows.append(features(row))
            y_rows.append(row["label"])
    return x_rows, y_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/revision_recommendation_dataset_10k.jsonl")
    parser.add_argument("--model-dir", default="models")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)

    x_rows, y_rows = load_dataset(dataset_path)
    x_train, x_test, y_train, y_test = train_test_split(
        x_rows,
        y_rows,
        test_size=args.test_size,
        random_state=args.seed,
        stratify=y_rows,
    )

    model = RandomForestClassifier(
        n_estimators=160,
        max_depth=8,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=args.seed,
        n_jobs=-1,
    )
    model.fit(x_train, y_train)
    y_pred = model.predict(x_test)

    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, output_dict=True)
    matrix = confusion_matrix(y_test, y_pred, labels=["low", "medium", "high"]).tolist()
    metrics = {
        "accuracy": round(float(accuracy), 4),
        "trainRows": len(x_train),
        "testRows": len(x_test),
        "labels": ["low", "medium", "high"],
        "confusionMatrix": matrix,
        "classificationReport": report,
    }

    output = model_dir / "revision_recommender.joblib"
    joblib.dump({"model": model, "feature_names": FEATURE_NAMES, "metrics": metrics}, output)
    print(f"Saved model to {output}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
