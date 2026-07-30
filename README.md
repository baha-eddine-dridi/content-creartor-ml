# Learning Platform ML Content Assistant

This service is a classic ML/NLP assistant for the Admin Content Creator. It does not call an LLM and it does not use RAG.

## Goal

Given raw lesson text, the service suggests:

- lesson block types to create (`text`, `codeExample`, `tip`, `list`, `table`, `mermaid`);
- lesson tags;
- difficulty level;
- estimated reading/practice time;
- quiz candidates;
- quality warnings before publication.

The admin remains in control. The service only proposes changes; the existing content creator still saves the final lesson JSON to Azure Blob Storage.

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8100
```

Health check:

```bash
curl http://localhost:8100/health
```

Analyze content:

```bash
curl -X POST http://localhost:8100/content/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Python variables store values. Example: name = input(\"Name?\")"}'
```

## Dataset Extraction

If lesson JSON files are available locally:

```bash
python scripts/extract_dataset.py --input ../learning-platform-docs-v1/exported-lessons --output data/content_creator_dataset.jsonl
```

## Optional Training

The service works with heuristics by default. A sklearn model can be trained later from extracted lesson JSONs:

```bash
python scripts/train.py --dataset data/content_creator_dataset.jsonl --model-dir models
```

If no model is present, the API still works using deterministic NLP rules.

## Integration

Admin frontend calls this service server-side through `ML_SERVICE_URL`, defaulting to `http://localhost:8100`.

The service does not write to MongoDB, Azure, Qdrant, or course collections. It only returns suggestions.
