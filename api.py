"""
Tag Intelligence Agent — FastAPI Service
==========================================
POST /analyze with a CSV file → get enriched tag dictionary back.
"""

import os
import tempfile
import json
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from pipeline import run_pipeline
from llm_enricher import LLMConfig

app = FastAPI(
    title="Tag Intelligence Agent",
    description="Upload industrial tag names CSV → get enriched tag dictionary",
    version="0.1.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze_tags(
    file: UploadFile = File(..., description="CSV file with tag names"),
    provider: str = Form("groq", description="LLM provider: groq, ollama, gemini"),
    api_key: str = Form("", description="API key for groq/gemini"),
    model: str = Form("", description="Model name override"),
    batch_size: int = Form(25, description="Tags per LLM call"),
    skip_llm: bool = Form(False, description="Skip LLM enrichment"),
    output_format: str = Form("json", description="json or excel"),
):
    """Analyze a CSV of industrial tag names and return enriched dictionary."""

    # Save uploaded file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="wb") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # Configure LLM
        if provider == "groq":
            key = api_key or os.environ.get("GROQ_API_KEY", "")
            llm_config = LLMConfig.for_groq(key)
        elif provider == "ollama":
            llm_config = LLMConfig.for_ollama(model or "llama3.1:8b")
        elif provider == "gemini":
            key = api_key or os.environ.get("GEMINI_API_KEY", "")
            llm_config = LLMConfig.for_gemini(key)
        else:
            raise HTTPException(400, f"Unknown provider: {provider}")

        if model:
            llm_config.model = model
        llm_config.batch_size = batch_size

        # Run pipeline
        with tempfile.TemporaryDirectory() as out_dir:
            result = run_pipeline(
                input_file=tmp_path,
                llm_config=llm_config,
                output_dir=out_dir,
                skip_llm=skip_llm,
            )

            if output_format == "excel":
                excel_path = str(Path(out_dir) / "tag_dictionary.xlsx")
                return FileResponse(
                    excel_path,
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    filename="tag_dictionary.xlsx",
                )
            else:
                json_path = str(Path(out_dir) / "tag_dictionary.json")
                with open(json_path, "r") as f:
                    data = json.load(f)
                return JSONResponse(content=data)

    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
