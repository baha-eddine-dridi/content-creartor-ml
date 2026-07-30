from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def clean_inline(value: Any) -> str:
    text = str("" if value is None else value).replace("\r", " ").replace("\n", "\\n")
    return " ".join(text.split())[:900]


def child_text(value: Any) -> str:
    if isinstance(value, dict):
        children = value.get("children")
        if isinstance(children, list):
            return clean_inline(" ".join(str(child.get("text", "")) for child in children if isinstance(child, dict)))
    if isinstance(value, list):
        return clean_inline(" ".join(str(item.get("text", "")) for item in value if isinstance(item, dict)))
    return clean_inline(value)


def element_to_line(element: dict[str, Any]) -> str | None:
    kind = str(element.get("kind") or "").strip()
    if kind == "text":
        return f"BLOCK_TEXT: {child_text(element.get('text'))}"
    if kind == "quote":
        return f"BLOCK_QUOTE: {child_text(element.get('quote'))}"
    if kind == "tip":
        tip = element.get("tip") if isinstance(element.get("tip"), dict) else {}
        return f"BLOCK_TIP: {child_text(tip.get('description'))}"
    if kind == "codeExample":
        code = element.get("codeExample") if isinstance(element.get("codeExample"), dict) else {}
        language = clean_inline(code.get("language") or "python")
        return f"BLOCK_CODE: {language} | {clean_inline(code.get('code'))}"
    if kind == "list":
        payload = element.get("list") if isinstance(element.get("list"), dict) else {}
        items = payload.get("elements") if isinstance(payload.get("elements"), list) else []
        return "BLOCK_LIST: " + " | ".join(clean_inline(item.get("text")) for item in items if isinstance(item, dict) and item.get("text"))
    if kind == "mermaidDiagram":
        diagram = element.get("mermaidDiagram") if isinstance(element.get("mermaidDiagram"), dict) else {}
        return f"BLOCK_MERMAID: {clean_inline(diagram.get('code'))}"
    if kind == "table":
        table = element.get("table") if isinstance(element.get("table"), dict) else {}
        body = table.get("body") if isinstance(table.get("body"), list) else []
        rows: list[str] = []
        for row in body[:4]:
            cells = row.get("cells") if isinstance(row, dict) else []
            if isinstance(cells, list) and len(cells) >= 2:
                rows.append(f"{child_text(cells[0])} => {child_text(cells[1])}")
        return "BLOCK_TABLE: " + " | ".join(rows)
    return None


def build_prompt(row: dict[str, Any]) -> str:
    data = row.get("input", {})
    requirements = ", ".join(data.get("requirements", [])) or "aucune contrainte specifique"
    blocks = ", ".join(data.get("preferredBlocks", [])) or "text, codeExample, tip"
    return (
        "Generate an Opus Lab lesson in OPUS_LESSON_V1 line format. "
        "Return only lines, no markdown, no JSON braces.\n"
        "Required line keys: TITLE, DESCRIPTION, DIFFICULTY, TIME, TAGS, then BLOCK_* lines and QUIZ_* lines.\n"
        f"Topic: {data.get('topic', '')}\n"
        f"Language: {data.get('language', 'fr')}\n"
        f"Level: {data.get('level', 'beginner')}\n"
        f"Duration minutes: {data.get('duration', 10)}\n"
        f"Preferred blocks: {blocks}\n"
        f"Requirements: {requirements}"
    )


def output_to_lines(output: dict[str, Any]) -> str:
    metadata = output.get("metadata") if isinstance(output.get("metadata"), dict) else {}
    content = output.get("content") if isinstance(output.get("content"), dict) else {}
    lines = [
        f"TITLE: {clean_inline(metadata.get('title') or content.get('heading') or 'Lecon')}",
        f"DESCRIPTION: {clean_inline(metadata.get('description') or 'Lecon generee pour Opus Lab.')}",
        f"DIFFICULTY: {clean_inline(metadata.get('difficulty') or 1)}",
        f"TIME: {clean_inline(metadata.get('estimatedTime') or 10)}",
        "TAGS: " + ", ".join(clean_inline(tag) for tag in metadata.get("tags", [])[:8]) if isinstance(metadata.get("tags"), list) else "TAGS: cours",
    ]
    elements = content.get("elements") if isinstance(content.get("elements"), list) else []
    for element in elements[:8]:
        if isinstance(element, dict):
            line = element_to_line(element)
            if line and line.strip().split(":", 1)[-1].strip():
                lines.append(line)
    quiz = output.get("quiz") if isinstance(output.get("quiz"), list) else []
    if quiz and isinstance(quiz[0], dict):
        first = quiz[0]
        options = first.get("options") if isinstance(first.get("options"), list) else []
        lines.append(f"QUIZ_Q: {clean_inline(first.get('question'))}")
        lines.append("QUIZ_A: " + " | ".join(clean_inline(option) for option in options[:4]))
        lines.append(f"QUIZ_CORRECT: {clean_inline(first.get('correctIndex') or 0)}")
    return "\n".join(line for line in lines if line.strip())


def convert(input_path: Path, output_path: Path, limit: int | None) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with input_path.open("r", encoding="utf-8") as source, output_path.open("w", encoding="utf-8") as target:
        for line in source:
            if limit is not None and count >= limit:
                break
            if not line.strip():
                continue
            row = json.loads(line)
            output = row.get("output")
            if not isinstance(output, dict):
                continue
            target.write(json.dumps({"input": build_prompt(row), "output": output_to_lines(output)}, ensure_ascii=False) + "\n")
            count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare JSONL instruction dataset for robust FLAN-T5 lesson generation.")
    parser.add_argument("--input", default="data/generated_content_dataset_15k.jsonl")
    parser.add_argument("--output", default="data/transformer_train_1k.jsonl")
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    count = convert(Path(args.input), Path(args.output), args.limit)
    print(f"Prepared {count} transformer examples -> {args.output}")


if __name__ == "__main__":
    main()

