from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:
    import joblib
except Exception:  # pragma: no cover - optional runtime dependency
    joblib = None

from .schemas import AnalyzeContentResponse, QuizCandidate


CONCEPT_KEYWORDS: dict[str, list[str]] = {
    "python": ["python", "pip", "venv", "interpreteur", "interpreter", "script", "repl"],
    "javascript": ["javascript", "js", "node", "npm", "react", "tanstack", "typescript"],
    "html": ["html", "balise", "tag", "dom"],
    "css": ["css", "flex", "grid", "responsive", "style"],
    "backend": ["backend", "api", "endpoint", "nestjs", "fastapi", "server"],
    "database": ["mongodb", "database", "schema", "collection", "query", "redis"],
    "azure": ["azure", "blob", "storage", "container", "sas", "presigned"],
    "docker": ["docker", "compose", "image", "container", "swarm", "traefik"],
    "rag": ["rag", "qdrant", "embedding", "vector", "chunk", "semantic cache"],
    "ml": ["machine learning", "ml", "nlp", "dataset", "model", "classification"],
    "variables": ["variable", "affectation", "valeur", "type"],
    "conditions": ["if", "else", "elif", "condition", "booleen", "boolean"],
    "loops": ["for", "while", "boucle", "iteration"],
    "functions": ["fonction", "function", "def ", "return"],
    "input-output": ["input", "print", "sortie", "entree", "terminal"],
}

ADVANCED_KEYWORDS = [
    "architecture", "deployment", "deploiement", "ci/cd", "security", "auth", "rag",
    "semantic cache", "qdrant", "monitoring", "observability", "observabilite", "ml",
]

CODE_PATTERNS = [
    r"\bdef\s+\w+\s*\(",
    r"\bclass\s+\w+",
    r"\bprint\s*\(",
    r"\bconst\s+\w+\s*=",
    r"\blet\s+\w+\s*=",
    r"\bfunction\s+\w+\s*\(",
    r"<\/?[a-zA-Z][^>]*>",
    r"\bdocker\s+",
    r"\bpnpm\s+",
    r"\bnpm\s+",
]


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [part.strip() for part in parts if part.strip()]


def has_code(text: str) -> bool:
    if any(re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE) for pattern in CODE_PATTERNS):
        return True
    lines = text.splitlines()
    return any(line.startswith(("    ", "\t")) for line in lines) and any(":" in line for line in lines)


def has_list(text: str) -> bool:
    return bool(re.search(r"(^|\n)\s*(-|\*|\d+[.)])\s+", text))


def has_table(text: str) -> bool:
    lowered = normalize_text(text)
    return "|" in text and "---" in text or any(word in lowered for word in ["compare", "comparaison", "difference", "vs", "avantage", "inconvenient"])


def has_diagram_potential(text: str) -> bool:
    lowered = normalize_text(text)
    return any(word in lowered for word in ["flow", "processus", "etape", "architecture", "pipeline", "cycle", "diagramme", "decision"])


def keyword_tags(text: str) -> list[str]:
    lowered = normalize_text(text)
    tags = []
    for tag, keywords in CONCEPT_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            tags.append(tag)
    return tags[:8]


def suggested_blocks(text: str) -> list[str]:
    blocks = ["text"]
    if has_code(text):
        blocks.append("codeExample")
    if has_list(text):
        blocks.append("list")
    if has_table(text):
        blocks.append("table")
    if has_diagram_potential(text):
        blocks.append("mermaid")
    if len(text.split()) > 45 or any(word in normalize_text(text) for word in ["astuce", "conseil", "bonne pratique"]):
        blocks.append("tip")
    return blocks


def estimate_difficulty(text: str, tags: list[str]) -> int:
    lowered = normalize_text(text)
    score = 1
    if has_code(text) or len(text.split()) > 120:
        score = 2
    if any(keyword in lowered for keyword in ADVANCED_KEYWORDS) or len(tags) >= 5:
        score = 3
    return score


def estimate_time_minutes(text: str, blocks: list[str]) -> int:
    words = len(text.split())
    minutes = max(3, math.ceil(words / 90))
    minutes += 2 if "codeExample" in blocks else 0
    minutes += 2 if "mermaid" in blocks else 0
    minutes += 1 if "table" in blocks else 0
    return min(45, minutes)


def quality_warnings(text: str, tags: list[str], blocks: list[str]) -> list[str]:
    warnings: list[str] = []
    words = len(text.split())
    if words < 25:
        warnings.append("Le contenu est court; ajoute une explication ou un exemple avant publication.")
    if not tags:
        warnings.append("Aucun tag clair detecte; ajoute des mots-cles pour ameliorer la recherche et le RAG.")
    if "codeExample" in blocks and "text" not in blocks:
        warnings.append("Ajoute un bloc texte pour contextualiser l'exemple de code.")
    if "mermaid" in blocks and len(split_sentences(text)) < 2:
        warnings.append("Un diagramme est utile seulement si le processus est explique autour.")
    return warnings[:4]


def dominant_topic(tags: list[str], lesson_title: str | None) -> str:
    if tags:
        return tags[0]
    if lesson_title:
        return lesson_title
    return "la notion principale"


def quiz_candidates(text: str, tags: list[str], lesson_title: str | None) -> list[QuizCandidate]:
    if len(text.split()) < 18:
        return []
    topic = dominant_topic(tags, lesson_title)
    sentences = split_sentences(text)
    answer = sentences[0][:130] if sentences else f"Comprendre {topic} et savoir l'utiliser."
    return [
        QuizCandidate(
            question=f"Quel est l'objectif principal lie a {topic} ?",
            options=[
                answer,
                "Memoriser uniquement la syntaxe sans comprendre le contexte.",
                "Ignorer les exemples pratiques.",
            ],
            correctIndex=0,
            score=1,
            explanation="Question generee automatiquement a partir du contenu analyse.",
        )
    ]


@dataclass
class OptionalModelBundle:
    block_model: object | None = None
    difficulty_model: object | None = None


class ContentAnalyzer:
    def __init__(self, model_dir: str | Path = "models") -> None:
        self.model_dir = Path(model_dir)
        self.models = self._load_models()

    def _load_models(self) -> OptionalModelBundle:
        if joblib is None:
            return OptionalModelBundle()
        block_path = self.model_dir / "block_classifier.joblib"
        difficulty_path = self.model_dir / "difficulty_classifier.joblib"
        return OptionalModelBundle(
            block_model=joblib.load(block_path) if block_path.exists() else None,
            difficulty_model=joblib.load(difficulty_path) if difficulty_path.exists() else None,
        )

    def analyze(self, text: str, language: str = "fr", course_title: str | None = None, lesson_title: str | None = None) -> AnalyzeContentResponse:
        clean_text = text.strip()
        tags = keyword_tags(clean_text)
        blocks = suggested_blocks(clean_text)
        difficulty = estimate_difficulty(clean_text, tags)
        estimated_time = estimate_time_minutes(clean_text, blocks)
        warnings = quality_warnings(clean_text, tags, blocks)
        candidates = quiz_candidates(clean_text, tags, lesson_title)

        source = "heuristic"
        confidence = {
            "blocks": 0.72 if len(blocks) > 1 else 0.58,
            "tags": min(0.9, 0.45 + len(tags) * 0.08),
            "difficulty": 0.68,
            "estimatedTime": 0.62,
            "quiz": 0.66 if candidates else 0.35,
        }

        return AnalyzeContentResponse(
            suggestedBlocks=blocks,
            tags=tags,
            difficulty=difficulty,
            estimatedTime=estimated_time,
            hasQuizPotential=bool(candidates),
            quizCandidates=candidates,
            qualityWarnings=warnings,
            confidence=confidence,
            source=source,
        )
