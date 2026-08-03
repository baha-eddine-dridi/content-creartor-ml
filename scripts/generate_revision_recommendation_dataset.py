from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

CONCEPT_GROUPS = [
    ["python.variables", "python.data_types"],
    ["python.conditions", "python.booleans"],
    ["python.functions"],
    ["python.input_output", "python.terminal"],
    ["css.flexbox", "web.html"],
    ["css.grid", "web.html"],
    ["ux.ui", "ux.workflow"],
    ["general.revision"],
]

LESSON_TITLES = {
    "python.variables": "Variables et affectation",
    "python.conditions": "Conditions if else",
    "python.functions": "Fonctions Python",
    "python.input_output": "Entree et sortie basiques",
    "css.flexbox": "Flexbox CSS",
    "css.grid": "CSS Grid",
    "ux.ui": "Bases UX UI",
    "general.revision": "Revision generale",
}


def label(row: dict) -> str:
    wrong = row["wrongAnswersCount"]
    difficulty = row["questionDifficulty"]
    progress = row["lessonProgressRate"]
    recent = row["daysSinceLastWrongAnswer"] <= 7
    attempts = row["attemptCount"]

    score = 0.0
    score += wrong * 0.34
    score += difficulty * 0.18
    score += (1.0 - progress) * 0.34
    score += 0.18 if recent else -0.05
    score += 0.08 if attempts >= 4 else 0.0

    if wrong >= 4 or score >= 1.45:
        return "high"
    if wrong >= 2 or score >= 0.82:
        return "medium"
    return "low"


def make_row(index: int) -> dict:
    concepts = random.choice(CONCEPT_GROUPS)
    main_concept = concepts[0]
    wrong = random.choices([0, 1, 2, 3, 4, 5], weights=[7, 24, 28, 22, 13, 6])[0]
    attempts = max(wrong + random.randint(0, 4), 1)
    difficulty = random.choices([1, 2, 3], weights=[45, 38, 17])[0]
    if wrong >= 3:
        progress = round(random.uniform(0.0, 0.55), 2)
    elif wrong == 2:
        progress = round(random.uniform(0.25, 0.82), 2)
    else:
        progress = round(random.uniform(0.45, 1.0), 2)
    days = random.randint(0, 21)
    row = {
        "lessonId": f"lesson-{index:05d}",
        "lessonTitle": LESSON_TITLES.get(main_concept, "Revision generale"),
        "courseId": "course-python-demo" if main_concept.startswith("python") else "course-web-demo",
        "concepts": concepts,
        "wrongAnswersCount": wrong,
        "attemptCount": attempts,
        "questionDifficulty": difficulty,
        "lessonProgressRate": progress,
        "daysSinceLastWrongAnswer": days,
        "sourceQuestionIds": [f"question-{index:05d}-{n}" for n in range(max(wrong, 1))],
    }
    row["label"] = label(row)
    return row


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=10000)
    parser.add_argument("--output", default="data/revision_recommendation_dataset_10k.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    random.seed(args.seed)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    counts = {"high": 0, "medium": 0, "low": 0}
    with output.open("w", encoding="utf-8") as file:
        for index in range(args.rows):
            row = make_row(index)
            counts[row["label"]] += 1
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {args.rows} rows to {output}")
    print("Class distribution:", counts)


if __name__ == "__main__":
    main()
