from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .generator import LessonGenerator, explicit_topic_key, normalize_topic_prompt
from .schemas import GenerateLessonRequest, GeneratedLessonResponse, QuizCandidate

TRANSFORMER_MODEL_DIR = "transformer-content-generator"


def build_transformer_prompt(request: GenerateLessonRequest) -> str:
    requirements = ", ".join(request.requirements) if request.requirements else "aucune contrainte specifique"
    blocks = ", ".join(request.preferredBlocks) if request.preferredBlocks else "text, codeExample, tip"
    normalized_topic = normalize_topic_prompt(request.topic) or request.topic
    return (
        "Generate an Opus Lab lesson in OPUS_LESSON_V1 line format. "
        "Return only lines, no markdown, no JSON braces.\n"
        "Required line keys: TITLE, DESCRIPTION, DIFFICULTY, TIME, TAGS, then BLOCK_* lines and QUIZ_* lines.\n"
        f"Topic: {normalized_topic}\n"
        f"Course title: {request.courseTitle or ''}\n"
        f"Lesson title: {request.lessonTitle or ''}\n"
        f"Language: {request.language}\n"
        f"Level: {request.level}\n"
        f"Duration minutes: {request.duration}\n"
        f"Preferred blocks: {blocks}\n"
        f"Requirements: {requirements}"
    )


def segment(text: str, bold: bool | None = None) -> dict[str, Any]:
    return {"text": text, "bold": bold, "italic": None, "underline": None, "lineThrough": None, "color": None, "link": None}


def base_element(kind: str) -> dict[str, Any]:
    return {"kind": kind, "text": None, "image": None, "video": None, "codeExample": None, "quote": None, "table": None, "list": None, "tip": None, "mermaidDiagram": None}


KNOWN_LINE_KEYS = ["TITLE", "DESCRIPTION", "DIFFICULTY", "TIME", "TAGS", "BLOCK_TEXT", "BLOCK_QUOTE", "BLOCK_TIP", "BLOCK_CODE", "BLOCK_LIST", "BLOCK_MERMAID", "BLOCK_TABLE", "QUIZ_Q", "QUIZ_A", "QUIZ_CORRECT"]


def clean_value(value: str) -> str:
    return " ".join(str(value or "").replace("\\n", "\n").split())


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "lesson"


def clamp_int(value: Any, minimum: int, maximum: int, fallback: int) -> int:
    try:
        number = int(str(value).strip())
    except Exception:
        number = fallback
    return max(minimum, min(maximum, number))


def normalize_tags(value: Any, topic: str) -> list[str]:
    if isinstance(value, list):
        tags = [str(item).strip().lower() for item in value if str(item).strip()]
    elif isinstance(value, str):
        tags = [part.strip().lower() for part in value.split(",") if part.strip()]
    else:
        tags = []
    for part in re.split(r"[^a-zA-Z0-9]+", topic.lower()):
        if part and part not in tags:
            tags.append(part)
    return tags[:10]


def line_tokenize(raw: str) -> list[str]:
    normalized = raw.strip()
    for key in KNOWN_LINE_KEYS:
        normalized = re.sub(rf"\s+({key})\s*:", rf"\n\1:", normalized, flags=re.IGNORECASE)
    return [line.strip() for line in normalized.splitlines() if line.strip()]


def restore_generated_newlines(value: str) -> str:
    restored = str(value or "").replace("\\n", "\n")
    restored = re.sub(r"(?<=\w)n(?=(print|if |for |while |return |def |else:|elif |import |from ))", "\n", restored)
    restored = re.sub(r"(?<=TD)n\s+", "\n  ", restored)
    restored = re.sub(r"(?<=\])n\s+", "\n  ", restored)
    return restored.strip()


def normalize_code_value(language: str, value: str) -> str:
    code = restore_generated_newlines(value)
    language = (language or "").lower()

    # FLAN sometimes learns inline newlines as a plain letter "n". Repair the
    # most common code boundaries without touching ordinary words.
    code = re.sub(r"(?<=[\)'\"\]0-9])n(?=[A-Za-z_#])", "\n", code)
    code = re.sub(r"(?<=;)n(?=[A-Za-z_#}])", "\n", code)
    code = re.sub(r"(?<=:)n\s*", "\n    ", code)

    if language == "css":
        code = code.replace("n;", ";")
        code = re.sub(r"^([\w.#-]+)\s+n\s+([^{}]+);?\s*$", r"\1 {\n  \2;\n}", code.strip())
        code = code.replace("n;", ";")
        code = re.sub(r";{2,}", ";", code)

    if language == "html":
        html_tags = "h1|h2|h3|p|a|ul|ol|li|div|span|section|article|header|footer|main|button"
        code = re.sub(r"(?<=>)n(?=[a-zA-Z])", "\n", code)
        code = re.sub(r"(?<=>)n(?=<)", "\n", code)
        code = re.sub(rf"(?<!<)/({html_tags})>", r"</\1>", code, flags=re.IGNORECASE)
        code = re.sub(rf"(?<![</])\b({html_tags})>", r"<\1>", code, flags=re.IGNORECASE)
        code = re.sub(r"\s*(</(?:h1|h2|h3|p|li|div|section|article|header|footer|main|button)>)\s*(?=<)", r"\1\n", code, flags=re.IGNORECASE)

    if "pandas" in code or "pd.DataFrame" in code or "pdndf" in code:
        code = code.replace("pdndf", "pd\ndf")
        code = re.sub(r"(?<=pd)n(?=df\s*=)", "\n", code)
        code = re.sub(r"pd\.DataFrame\('([^']+)'\s*:\s*([^\)]*)\)", r"pd.DataFrame({'\1': \2})", code)

    return code.strip()


def parse_line_format(raw: str, request: GenerateLessonRequest) -> dict[str, Any]:
    fields: dict[str, str] = {}
    blocks: list[tuple[str, str]] = []
    for raw_line in line_tokenize(raw):
        line = raw_line.strip().strip("`")
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().upper().replace(" ", "_")
        value = value.strip()
        if key.startswith("BLOCK_"):
            blocks.append((key, value))
        else:
            fields[key] = value

    title = clean_value(fields.get("TITLE") or request.lessonTitle or request.topic)
    if not title:
        raise ValueError("OPUS line output has no title")
    tags = normalize_tags(fields.get("TAGS"), request.topic)
    elements: list[dict[str, Any]] = []

    for key, value in blocks:
        value = value.strip()
        if not value:
            continue
        if key == "BLOCK_TEXT":
            item = base_element("text")
            item["text"] = {"children": [segment(clean_value(value))]}
            elements.append(item)
        elif key == "BLOCK_QUOTE":
            item = base_element("quote")
            item["quote"] = {"children": [segment(clean_value(value))]}
            elements.append(item)
        elif key == "BLOCK_TIP":
            item = base_element("tip")
            item["tip"] = {
                "backgroundColor": "--color-blue-500",
                "iconLabel": "info",
                "title": {"text": "Astuce", "bold": True},
                "description": [segment(clean_value(value))],
            }
            elements.append(item)
        elif key == "BLOCK_CODE":
            language = "python"
            code = value
            if "|" in value:
                language_part, code_part = value.split("|", 1)
                language = clean_value(language_part) or "python"
                code = normalize_code_value(language, code_part.strip())
            item = base_element("codeExample")
            item["codeExample"] = {"language": language, "code": code.strip()}
            elements.append(item)
        elif key == "BLOCK_LIST":
            parts = [clean_value(part) for part in value.split("|") if clean_value(part)]
            if parts:
                item = base_element("list")
                item["list"] = {"ordered": True, "elements": [segment(part) for part in parts[:8]]}
                elements.append(item)
        elif key == "BLOCK_MERMAID":
            code = restore_generated_newlines(value)
            if code:
                item = base_element("mermaidDiagram")
                item["mermaidDiagram"] = {
                    "title": "Diagramme de la lecon",
                    "description": "Representation visuelle generee par le modele.",
                    "code": code,
                    "alt": f"Diagramme Mermaid pour {title}",
                }
                elements.append(item)
        elif key == "BLOCK_TABLE":
            rows: list[list[str]] = []
            for part in value.split("|")[:5]:
                if "=>" in part:
                    left, right = part.split("=>", 1)
                    rows.append([clean_value(left), clean_value(right)])
            if rows:
                item = base_element("table")
                item["table"] = {
                    "title": "Resume",
                    "description": "Tableau genere automatiquement.",
                    "columns": 2,
                    "rows": len(rows),
                    "header": [
                        {"children": [segment("Point", True)], "colSpan": 1, "rowSpan": 1},
                        {"children": [segment("Explication", True)], "colSpan": 1, "rowSpan": 1},
                    ],
                    "body": [
                        {"cells": [
                            {"children": [segment(row[0])], "colSpan": 1, "rowSpan": 1},
                            {"children": [segment(row[1])], "colSpan": 1, "rowSpan": 1},
                        ]}
                        for row in rows
                    ],
                    "footer": None,
                }
                elements.append(item)

    if not elements:
        raise ValueError("OPUS line output has no content elements")

    quiz: list[dict[str, Any]] = []
    options = [clean_value(part) for part in fields.get("QUIZ_A", "").split("|") if clean_value(part)]
    question = clean_value(fields.get("QUIZ_Q", ""))
    if question and len(options) >= 2:
        quiz.append({
            "question": question,
            "options": options[:4],
            "correctIndex": clamp_int(fields.get("QUIZ_CORRECT"), 0, len(options[:4]) - 1, 0),
            "score": 1,
            "explanation": "Question generee depuis le modele transformer.",
        })

    return {
        "metadata": {
            "description": clean_value(fields.get("DESCRIPTION") or f"Lecon generee sur {title}."),
            "difficulty": clamp_int(fields.get("DIFFICULTY"), 1, 3, 2),
            "estimatedTime": clamp_int(fields.get("TIME"), 3, 90, request.duration),
            "language": request.language or "fr",
            "slug": slugify(title),
            "tags": tags,
            "title": title,
        },
        "content": {"heading": title, "elements": elements},
        "quiz": quiz,
    }


def extract_json_object(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise
        parsed = json.loads(cleaned[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Transformer output is not a JSON object")
    return parsed


def normalize_transformer_lesson(parsed: dict[str, Any], request: GenerateLessonRequest) -> dict[str, Any]:
    metadata = parsed.get("metadata") if isinstance(parsed.get("metadata"), dict) else {}
    content = parsed.get("content") if isinstance(parsed.get("content"), dict) else {}
    quiz = parsed.get("quiz") if isinstance(parsed.get("quiz"), list) else []
    title = str(metadata.get("title") or request.topic).strip() or request.topic
    elements = content.get("elements") if isinstance(content.get("elements"), list) else []
    if not elements:
        raise ValueError("Transformer output has no content elements")
    return {
        "metadata": {
            "description": str(metadata.get("description") or f"Lecon generee sur {title}."),
            "difficulty": clamp_int(metadata.get("difficulty"), 1, 3, 2),
            "estimatedTime": clamp_int(metadata.get("estimatedTime"), 3, 90, request.duration),
            "language": str(metadata.get("language") or request.language or "fr"),
            "slug": str(metadata.get("slug") or slugify(title)).strip() or slugify(title),
            "tags": normalize_tags(metadata.get("tags"), request.topic),
            "title": title,
        },
        "content": {"heading": str(content.get("heading") or title), "elements": elements},
        "quiz": quiz,
    }


def parse_transformer_output(raw: str, request: GenerateLessonRequest) -> dict[str, Any]:
    if re.search(r"(?im)^TITLE\s*:", raw) or re.search(r"(?im)^BLOCK_", raw):
        return parse_line_format(raw, request)
    parsed = extract_json_object(raw)
    return normalize_transformer_lesson(parsed, request)


def requested_kind(block: str) -> str:
    mapping = {"mermaid": "mermaidDiagram", "code": "codeExample", "codeexample": "codeExample"}
    normalized = block.strip()
    return mapping.get(normalized.lower(), normalized)


def enrich_missing_requested_blocks(lesson: dict[str, Any], request: GenerateLessonRequest, fallback: LessonGenerator) -> tuple[dict[str, Any], list[str]]:
    requested = [requested_kind(block) for block in request.preferredBlocks]
    if not requested:
        return lesson, []
    elements = lesson.get("content", {}).get("elements")
    if not isinstance(elements, list):
        return lesson, []
    existing = {str(element.get("kind")) for element in elements if isinstance(element, dict)}
    missing = [kind for kind in requested if kind and kind not in existing]
    if not missing:
        return lesson, []

    fallback_response = fallback.generate(request)
    fallback_elements = fallback_response.lessonContent.get("content", {}).get("elements", [])
    if not isinstance(fallback_elements, list):
        return lesson, missing
    for kind in missing:
        for element in fallback_elements:
            if isinstance(element, dict) and element.get("kind") == kind:
                elements.append(element)
                existing.add(kind)
                break
    return lesson, [kind for kind in missing if kind in existing]

def lesson_code_text(lesson: dict[str, Any]) -> str:
    codes: list[str] = []
    for element in lesson.get("content", {}).get("elements", []):
        if isinstance(element, dict) and isinstance(element.get("codeExample"), dict):
            codes.append(str(element["codeExample"].get("code") or ""))
    return normalize_topic_prompt(" ".join(codes))

def lesson_code_raw(lesson: dict[str, Any]) -> str:
    codes: list[str] = []
    for element in lesson.get("content", {}).get("elements", []):
        if isinstance(element, dict) and isinstance(element.get("codeExample"), dict):
            codes.append(str(element["codeExample"].get("code") or ""))
    return "\n".join(codes)

def lesson_search_text(lesson: dict[str, Any]) -> str:
    # Validate generated pedagogical content, not only metadata. A model can put
    # the requested topic in TITLE while producing blocks about another concept.
    parts: list[str] = []
    for element in lesson.get("content", {}).get("elements", []):
        if isinstance(element, dict):
            parts.append(json.dumps(element, ensure_ascii=False))
    for item in lesson.get("quiz", []):
        if isinstance(item, dict):
            parts.append(json.dumps(item, ensure_ascii=False))
    return normalize_topic_prompt(" ".join(parts))


def is_transformer_output_on_topic(lesson: dict[str, Any], request: GenerateLessonRequest) -> bool:
    requested = normalize_topic_prompt(" ".join([request.topic, request.lessonTitle or "", request.courseTitle or "", " ".join(request.requirements)]))
    text = lesson_search_text(lesson)
    concept = explicit_topic_key(requested)

    profiles: dict[str, dict[str, Any]] = {
        "python.variables": {
            "required": ["variable", "valeur", "affectation", "nom =", "age =", "stocker", "reutiliser"],
            "forbidden": ["def ", "fonction", "return ", "input(", "display: flex", "<h1>"],
            "min": 2,
        },
        "python.input": {
            "required": ["input(", "input", "saisie", "utilisateur", "terminal", "reponse"],
            "forbidden": ["def ", "fonction", "display: flex", "<h1>"],
            "min": 2,
        },
        "python.print": {
            "required": ["print(", "print", "affiche", "terminal", "sortie"],
            "forbidden": ["def ", "input(", "display: flex", "<h1>"],
            "min": 2,
        },
        "python.loops": {
            "required": ["boucle", "for ", "while", "range", "iteration", "repete"],
            "forbidden": ["def ", "display: flex", "<h1>"],
            "min": 2,
        },
        "python.functions": {
            "required": ["def ", "fonction", "return", "parametre", "appel", "reutilisable"],
            "forbidden": ["display: flex", "<h1>", "input("],
            "min": 2,
        },
        "python.indentation": {
            "required": ["bloc", "indente", "indentation", "4 espaces", "quatre espaces", "deux points", "if ", "else"],
            "forbidden": ["input(", "saisie", "couleur preferee", "nom =", "age = 15", "conserver une valeur"],
            "min": 2,
        },
        "web.html": {
            "required": ["<h1>", "<p>", "balise", "html", "page web", "structure"],
            "forbidden": ["h1>", "/h1>", "p>", "/p>", "display: flex", "print("],
            "min": 2,
        },
        "python.conditions": {
            "required": ["condition", "if ", "if:", "else", "elif", "vrai", "faux", "bloc if", "bloc else"],
            "forbidden": ["def ", "fonction", "return ", "addition(", "saluer(", "parametre", "reutilisables sous un nom"],
            "min": 2,
        },
        "web.css": {
            "required": ["css", "selecteur", "propriete", "style", "couleur", "classe", "apparence"],
            "forbidden": ["<h1>", "print(", "def ", "input("],
            "min": 2,
        },
        "data.visualization": {
            "required": ["data", "donnees", "visualisation", "graphique", "tableau", "pandas", "dataset"],
            "forbidden": ["<h1>", "display: flex", "def saluer", "input("],
            "min": 2,
        },
        "web.flexbox": {
            "required": ["flexbox", "display flex", "display: flex", "justify-content", "align-items", "gap", "axe principal", "conteneur flex"],
            "forbidden": ["h1", "color: blue", "background", "border-radius", "padding: 16px"],
            "min": 2,
        },
        "web.grid": {
            "required": ["display grid", "display: grid", "grid-template-columns", "colonnes", "grille", "gap"],
            "forbidden": ["display: flex", "justify-content", "h1", "color: blue"],
            "min": 2,
        },
        "web.responsive": {
            "required": ["responsive", "media query", "@media", "mobile", "breakpoint", "ecran"],
            "forbidden": ["h1", "color: blue"],
            "min": 2,
        },
        "ux.ui": {
            "required": ["utilisateur", "interface", "parcours", "wireframe", "prototype", "ux", "ui"],
            "forbidden": ["print(", "display: flex", "h1", "input("],
            "min": 2,
        },
        "ux.accessibility": {
            "required": ["accessibilite", "contraste", "clavier", "aria", "lecteur d ecran", "focus", "label"],
            "forbidden": ["print(", "h1", "display: flex"],
            "min": 2,
        },
    }

    if not concept or concept not in profiles:
        return True
    code_text = lesson_code_text(lesson)
    code_raw = lesson_code_raw(lesson).lower()
    if concept == "web.html":
        broken_html = "<h1>n</h1>" in code_raw or code_raw.count("</h1>") > 1 or code_raw.count("<h1>") > 1
        if broken_html:
            return False
    if concept == "python.conditions" and "else" in requested and "else" not in code_text:
        return False
    profile = profiles[concept]
    required_score = sum(1 for term in profile["required"] if term in text)
    forbidden_score = sum(1 for marker in profile["forbidden"] if marker in text)
    return required_score >= int(profile["min"]) and forbidden_score == 0


def quiz_from_payload(payload: dict[str, Any]) -> list[QuizCandidate]:
    result: list[QuizCandidate] = []
    for item in payload.get("quiz", []):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or "").strip()
        options = item.get("options") if isinstance(item.get("options"), list) else []
        options = [str(option) for option in options if str(option).strip()]
        if question and len(options) >= 2:
            result.append(
                QuizCandidate(
                    question=question,
                    options=options[:4],
                    correctIndex=clamp_int(item.get("correctIndex"), 0, len(options[:4]) - 1, 0),
                    score=clamp_int(item.get("score"), 1, 10, 1),
                    explanation=item.get("explanation") if isinstance(item.get("explanation"), str) else None,
                )
            )
    return result


class TransformerLessonGenerator:
    def __init__(self, model_dir: str | Path, fallback: LessonGenerator):
        self.model_root = Path(model_dir)
        self.model_path = self.model_root / TRANSFORMER_MODEL_DIR
        self.fallback = fallback
        self._tokenizer = None
        self._model = None
        self._load_error: str | None = None

    def generate(self, request: GenerateLessonRequest) -> GeneratedLessonResponse:
        if not self.model_path.exists():
            return self._fallback_response(request, "transformer_model_missing")
        raw = ""
        try:
            self._ensure_loaded()
            prompt = build_transformer_prompt(request)
            raw = self._generate_text(prompt)
            lesson = parse_transformer_output(raw, request)
            if not is_transformer_output_on_topic(lesson, request):
                return self._fallback_response(request, "transformer_off_topic", raw)
            lesson, enriched_blocks = enrich_missing_requested_blocks(lesson, request, self.fallback)
            quiz = quiz_from_payload(lesson)
            if not quiz:
                quiz = self.fallback.generate(request).quizCandidates[:1]
            return GeneratedLessonResponse(
                lessonContent={"metadata": lesson["metadata"], "content": lesson["content"]},
                quizCandidates=quiz,
                modelInfo={
                    "baseModel": "google/flan-t5-small",
                    "mode": "fine-tuned-transformer-line-format",
                    "modelDir": str(self.model_path),
                    "promptVersion": "opus-lab-transformer-line-v2",
                    "rawOutputPreview": raw[:500],
                    "enrichedMissingBlocks": enriched_blocks,
                    "topic": request.topic,
                    "confidence": 0.85,
                },
                qualityWarnings=["Contenu genere par transformer fine-tune: relis et valide le contenu pedagogique avant publication Azure."],
                source="fine-tuned-flan-t5-small",
            )
        except Exception as err:
            return self._fallback_response(request, f"transformer_failed:{err}", raw)

    def _ensure_loaded(self) -> None:
        if self._tokenizer is not None and self._model is not None:
            return
        try:
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except Exception as err:  # pragma: no cover
            self._load_error = str(err)
            raise RuntimeError("transformers_not_installed") from err
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self._model = AutoModelForSeq2SeqLM.from_pretrained(self.model_path)
        self._model.eval()

    def _generate_text(self, prompt: str) -> str:
        import torch

        inputs = self._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            output_ids = self._model.generate(
                **inputs,
                max_new_tokens=700,
                num_beams=2,
                do_sample=False,
                repetition_penalty=1.05,
            )
        return self._tokenizer.decode(output_ids[0], skip_special_tokens=True)

    def _fallback_response(self, request: GenerateLessonRequest, reason: str, raw_output: str = "") -> GeneratedLessonResponse:
        response = self.fallback.generate(request)
        response.source = "transformer-fallback-v2"
        response.modelInfo = {
            **response.modelInfo,
            "transformerFallbackReason": reason,
            "transformerModelDir": str(self.model_path),
            "fallbackSource": "trained-hybrid-generator-v2",
            "rawOutputPreview": raw_output[:500],
        }
        response.qualityWarnings = [
            *response.qualityWarnings,
            "Le transformer fine-tune n'a pas ete utilise; fallback automatique vers le generateur hybride V2.",
        ]
        return response














