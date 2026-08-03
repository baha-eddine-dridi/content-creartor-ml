from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from .schemas import RevisionRecommendationRequest, RevisionRecommendationResponse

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

PRIORITIES = ["low", "medium", "high"]


class RevisionRecommendationEngine:
    def __init__(self, model_dir: str) -> None:
        self.model_dir = Path(model_dir)
        self.model_path = self.model_dir / "revision_recommender.joblib"
        self.bundle: dict[str, Any] | None = None
        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path.exists():
            self.bundle = None
            return
        try:
            loaded = joblib.load(self.model_path)
            self.bundle = loaded if isinstance(loaded, dict) else {"model": loaded}
        except Exception:
            self.bundle = None

    def predict(self, request: RevisionRecommendationRequest) -> RevisionRecommendationResponse:
        if self.bundle is None:
            recommendations = [self._heuristic(candidate) for candidate in request.candidates]
            return RevisionRecommendationResponse(
                recommendations=recommendations,
                modelInfo={"loaded": False, "source": "heuristic-fallback", "modelPath": str(self.model_path)},
            )

        model = self.bundle["model"]
        rows = [self._features(candidate) for candidate in request.candidates]
        classes = list(getattr(model, "classes_", PRIORITIES))
        predictions = model.predict(rows)
        probabilities = model.predict_proba(rows) if hasattr(model, "predict_proba") else None

        recommendations = []
        for index, candidate in enumerate(request.candidates):
            priority = str(predictions[index])
            confidence = 0.7
            if probabilities is not None:
                class_index = classes.index(priority) if priority in classes else int(probabilities[index].argmax())
                confidence = float(probabilities[index][class_index])
            recommendations.append(
                {
                    "lessonId": candidate.lessonId,
                    "priority": priority,
                    "confidence": round(max(0.5, min(confidence, 0.99)), 4),
                    "source": "random-forest-revision-v1",
                }
            )

        return RevisionRecommendationResponse(
            recommendations=recommendations,
            modelInfo={
                "loaded": True,
                "source": "random-forest-revision-v1",
                "modelPath": str(self.model_path),
                "metrics": self.bundle.get("metrics", {}),
                "featureNames": self.bundle.get("feature_names", FEATURE_NAMES),
            },
        )

    def _heuristic(self, candidate: Any) -> dict[str, Any]:
        pressure = (
            candidate.wrongAnswersCount * 0.34
            + candidate.questionDifficulty * 0.16
            + (1 - candidate.lessonProgressRate) * 0.22
            - min(candidate.daysSinceLastWrongAnswer, 14) * 0.01
        )
        priority = "high" if pressure >= 0.85 else "medium" if pressure >= 0.48 else "low"
        return {
            "lessonId": candidate.lessonId,
            "priority": priority,
            "confidence": round(max(0.55, min(pressure, 0.93)), 4),
            "source": "heuristic-fallback",
        }

    def _features(self, candidate: Any) -> list[float]:
        concepts = [concept.lower() for concept in candidate.concepts]
        return [
            float(candidate.wrongAnswersCount),
            float(candidate.attemptCount),
            float(candidate.questionDifficulty),
            float(candidate.lessonProgressRate),
            float(candidate.daysSinceLastWrongAnswer),
            float(len(concepts)),
            1.0 if any(concept.startswith("python") for concept in concepts) else 0.0,
            1.0 if any(concept.startswith("css") or concept.startswith("web") for concept in concepts) else 0.0,
            1.0 if any(concept.startswith("ux") for concept in concepts) else 0.0,
        ]
