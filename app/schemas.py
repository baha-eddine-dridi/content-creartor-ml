from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class AnalyzeContentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    language: str = "fr"
    courseTitle: str | None = None
    lessonTitle: str | None = None


class QuizCandidate(BaseModel):
    question: str
    options: list[str]
    correctIndex: int = 0
    score: int = 1
    explanation: str | None = None


class AnalyzeContentResponse(BaseModel):
    suggestedBlocks: list[str]
    tags: list[str]
    difficulty: int
    estimatedTime: int
    hasQuizPotential: bool
    quizCandidates: list[QuizCandidate]
    qualityWarnings: list[str]
    confidence: dict[str, float]
    source: str = "heuristic"


class GenerateLessonRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=180)
    language: str = "fr"
    level: str = "beginner"
    duration: int = Field(default=10, ge=3, le=90)
    courseTitle: str | None = None
    lessonTitle: str | None = None
    requirements: list[str] = Field(default_factory=list)
    preferredBlocks: list[str] = Field(default_factory=list)


class GeneratedLessonResponse(BaseModel):
    lessonContent: dict[str, Any]
    quizCandidates: list[QuizCandidate]
    modelInfo: dict[str, Any]
    qualityWarnings: list[str]
    source: str = "ml-generative"
