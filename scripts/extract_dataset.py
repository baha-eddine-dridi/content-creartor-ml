from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def element_to_text(element: dict[str, Any]) -> str:
    kind = element.get("kind")
    if kind == "text":
        return "".join(child.get("text", "") for child in element.get("text", {}).get("children", []))
    if kind == "quote":
        return "".join(child.get("text", "") for child in element.get("quote", {}).get("children", []))
    if kind == "tip":
        return "".join(child.get("text", "") for child in element.get("tip", {}).get("description", []))
    if kind == "codeExample":
        return element.get("codeExample", {}).get("code", "")
    if kind == "mermaidDiagram":
        return element.get("mermaidDiagram", {}).get("code", "")
    if kind == "table":
        return json.dumps(element.get("table", {}), ensure_ascii=False)
    if kind == "list":
        return json.dumps(element.get("list", {}), ensure_ascii=False)
    return ""


def iter_json_files(path: Path):
    if path.is_file() and path.suffix == ".json":
        yield path
    elif path.is_dir():
        yield from path.rglob("*.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract a JSONL dataset from lesson JSON files.")
    parser.add_argument("--input", required=True, help="Lesson JSON file or folder")
    parser.add_argument("--output", default="data/content_creator_dataset.jsonl")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = 0
    with output_path.open("w", encoding="utf-8") as handle:
        for file_path in iter_json_files(input_path):
            try:
                payload = json.loads(file_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            metadata = payload.get("metadata", {})
            content = payload.get("content", {})
            for element in content.get("elements", []):
                if not isinstance(element, dict):
                    continue
                text = element_to_text(element).strip()
                if not text:
                    continue
                row = {
                    "text": text,
                    "blockType": element.get("kind", "text"),
                    "tags": metadata.get("tags", []),
                    "difficulty": metadata.get("difficulty", 1),
                    "estimatedTime": metadata.get("estimatedTime", 10),
                    "title": metadata.get("title") or content.get("heading"),
                    "sourceFile": str(file_path),
                }
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows += 1
    print(f"Extracted {rows} dataset rows to {output_path}")


if __name__ == "__main__":
    main()
