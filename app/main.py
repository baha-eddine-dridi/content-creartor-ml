from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .analyzer import ContentAnalyzer
from .generator import LessonGenerator
from .schemas import AnalyzeContentRequest, AnalyzeContentResponse, GenerateLessonRequest, GeneratedLessonResponse, RevisionRecommendationRequest, RevisionRecommendationResponse
from .transformer_generator import TransformerLessonGenerator
from .recommendation_engine import RevisionRecommendationEngine

load_dotenv()

app = FastAPI(title="Learning Platform ML Content Assistant", version="0.3.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3003", "http://localhost:3001", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

model_dir = os.getenv("ML_MODEL_DIR", "./models")
analyzer = ContentAnalyzer(model_dir)
generator = LessonGenerator(model_dir)
transformer_generator = TransformerLessonGenerator(model_dir, generator)
revision_recommender = RevisionRecommendationEngine(model_dir)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/content/analyze", response_model=AnalyzeContentResponse)
def analyze_content(request: AnalyzeContentRequest) -> AnalyzeContentResponse:
    return analyzer.analyze(
        text=request.text,
        language=request.language,
        course_title=request.courseTitle,
        lesson_title=request.lessonTitle,
    )


@app.post("/content/generate", response_model=GeneratedLessonResponse)
def generate_lesson(request: GenerateLessonRequest) -> GeneratedLessonResponse:
    return generator.generate(request)


@app.post("/content/generate-transformer", response_model=GeneratedLessonResponse)
def generate_lesson_transformer(request: GenerateLessonRequest) -> GeneratedLessonResponse:
    return transformer_generator.generate(request)


@app.post("/recommendations/predict", response_model=RevisionRecommendationResponse)
def predict_revision_recommendations(request: RevisionRecommendationRequest) -> RevisionRecommendationResponse:
    return revision_recommender.predict(request)
