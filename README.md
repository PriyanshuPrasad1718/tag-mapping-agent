# 🏷️ Tag Intelligence Agent

**Upload any industrial tag list → get an enriched tag dictionary in minutes, not days.**

An AI agent that automatically discovers naming patterns, parses tag structure, and generates human-readable descriptions, equipment mappings, and process groupings from arbitrary industrial tag lists. Works with any plant, any DCS/PLC vendor, any industry.

---

## The Problem

Every new plant engagement starts with a historian/SCADA export containing 500–5000 tags named like `FIC-2301A_PV`, `BM1_ZONE3_TEMP`, `U2.STM.BLR1.TEMP`. The first 1–2 weeks are spent in Excel manually figuring out what each tag means. This agent does 80% of that work in 10 minutes.

## How It Works

```
Upload CSV (any plant, any industry)
       │
       ▼
┌─────────────────────────┐
│ 1. Pattern Discovery    │  ← Mines naming conventions from the tag list itself
│    (no hardcoded rules) │     Detects delimiters, positional structure, ISA codes
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ 2. Tag Parsing          │  ← Splits tags into tokens, identifies instrument codes,
│                         │     signal types, area codes, loop numbers
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ 3. LLM Enrichment       │  ← Reasons about what each tag measures, which equipment
│    (Groq/Ollama/Gemini) │     it belongs to, and how important it is
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ 4. Grouping & Output    │  ← Clusters tags by unit operation/area,
│                         │     generates Excel + JSON + summary report
└─────────────────────────┘
```

## Quick Start

### 1. Install

```bash
cd tag-intelligence-agent
pip install -r requirements.txt
```

### 2. Get a Free LLM API Key

Pick one:

| Provider | Model | Free Tier | Get Key |
|----------|-------|-----------|---------|
| **Groq** (recommended) | Llama 3.3 70B | ~30 req/min | [console.groq.com](https://console.groq.com) |
| **Ollama** (local) | Llama 3.1 8B | Unlimited | [ollama.com](https://ollama.com) |
| **Google Gemini** | Gemini 2.0 Flash | Generous | [aistudio.google.com](https://aistudio.google.com) |

### 3. Generate Test Data

```bash
python generate_test_data.py
# Creates data/sample_tags_500.csv with 500 synthetic tags
```

### 4. Run

**Option A: Command Line**
```bash
# With Groq
python pipeline.py data/sample_tags_500.csv --provider groq --api-key YOUR_KEY

# With Ollama (local)
python pipeline.py data/sample_tags_500.csv --provider ollama --model llama3.1:8b

# Parse only (no LLM, instant)
python pipeline.py data/sample_tags_500.csv --skip-llm
```

**Option B: Streamlit UI**
```bash
streamlit run streamlit_app.py
# Opens browser → upload CSV → configure → run → download results
```

**Option C: FastAPI**
```bash
uvicorn api:app --reload
# POST /analyze with CSV file
curl -X POST http://localhost:8000/analyze \
  -F "file=@data/sample_tags_500.csv" \
  -F "provider=groq" \
  -F "api_key=YOUR_KEY"
```

### 5. Output

The agent produces three files in `./output/`:

- **`tag_dictionary.xlsx`** — Formatted Excel with tag dictionary, summary, and group sheets
- **`tag_dictionary.json`** — Structured JSON for programmatic consumption
- **`analysis_report.txt`** — Text summary with pattern discovery results and breakdowns

---

## Input Format

Any CSV with a column containing tag names. The agent auto-detects:
- **Column name**: `tag_name`, `tagname`, `tag`, `name`, `point_name`, `point`, `signal`, etc.
- **Delimiter**: comma, semicolon, tab, pipe — auto-detected
- **Optional columns**: `description`, `engineering_unit`

If no standard column name is found, the first column is used.

## What It Handles

Tested with these naming styles (and mixtures of them):

| Style | Example | Industry |
|-------|---------|----------|
| ISA-5.1 | `21-FIC2301A_PV` | Oil & Gas, Chemical |
| Equipment-based | `BM1_ZONE3_TEMP` | Manufacturing |
| DCS dot-notation | `U2.STM.BLR1.TEMP` | Power Plant |
| PLC flat | `RWT3_LVL_PV` | Water Treatment |
| Messy/hybrid | `COMP_K2301_DISCH_PRESS` | Any |
| Short numeric | `TI-2304` | Any |

---

## Architecture

```
tag-intelligence-agent/
├── schemas.py              # Pydantic models (output contract)
├── isa_reference.py        # ISA-5.1 tables + equipment keywords
├── pattern_discovery.py    # Pattern mining engine (core innovation)
├── llm_enricher.py         # LLM enrichment + grouping
├── output_generator.py     # Excel / JSON / summary generation
├── pipeline.py             # Main orchestrator (CLI entrypoint)
├── streamlit_app.py        # Web UI
├── api.py                  # FastAPI REST endpoint
├── generate_test_data.py   # Synthetic test data generator
├── requirements.txt
└── data/
    └── sample_tags_500.csv # Generated test dataset
```

## Configuration

### Environment Variables

```bash
export GROQ_API_KEY=gsk_...       # Groq API key
export GEMINI_API_KEY=AI...       # Gemini API key
```

### LLM Provider Switch

The agent uses the OpenAI-compatible API format. Switching providers is a one-line change:

```python
# Groq (cloud, free, fast, 70B model)
config = LLMConfig.for_groq("your-key")

# Ollama (local, private, no internet needed)
config = LLMConfig.for_ollama("llama3.1:8b")

# Gemini (cloud, free, Google)
config = LLMConfig.for_gemini("your-key")
```

---

## Roadmap

### MVP (current) ✅
- Pattern discovery from arbitrary tag lists
- ISA-5.1 aware parsing
- LLM enrichment (descriptions, equipment, grouping)
- Excel + JSON + summary output
- Streamlit UI + FastAPI

### V1 (next)
- Time-series input (Parquet/CSV) for statistical fingerprinting
- Pairwise correlation → relationship discovery
- Cross-correlation with lag → upstream/downstream inference
- Interactive tag relationship graph (pyvis)

### V2 (future)
- Cumulative knowledge store (remember past projects)
- P&ID image parsing (vision model)
- Equipment list cross-referencing
- Starter tag set recommendations per use case (PdM, optimization, quality)

---

## License

MIT
