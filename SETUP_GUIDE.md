# Step-by-Step Setup & Deployment Guide

This guide walks you through everything — from first run on your laptop to deploying as a service.

---

## STEP 1: Prerequisites

Make sure you have these installed:

```bash
# Check Python (need 3.10+)
python --version

# Check pip
pip --version

# (Optional) Check Docker — only needed for containerized deployment
docker --version
docker compose version
```

If you don't have Python 3.10+, install it from [python.org](https://python.org) or via pyenv:
```bash
# Using pyenv (Linux/Mac)
curl https://pyenv.run | bash
pyenv install 3.11.9
pyenv local 3.11.9
```

---

## STEP 2: Project Setup

```bash
# 1. Navigate to the project
cd tag-intelligence-agent

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt
```

---

## STEP 3: Get a Free LLM API Key

You need ONE of these (Groq recommended for development):

### Option A: Groq (Recommended)
1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (free, no credit card)
3. Click "API Keys" in the left sidebar
4. Click "Create API Key"
5. Copy the key (starts with `gsk_...`)

### Option B: Google Gemini
1. Go to [aistudio.google.com](https://aistudio.google.com)
2. Sign in with Google
3. Click "Get API Key" → "Create API Key"
4. Copy the key

### Option C: Ollama (Local, no internet needed)
1. Install from [ollama.com](https://ollama.com)
2. Pull a model:
   ```bash
   ollama pull llama3.1:8b
   ```
3. Ollama runs at `http://localhost:11434` — no API key needed

---

## STEP 4: Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your key
# On Linux/Mac:
nano .env
# On Windows:
notepad .env
```

Set your chosen provider and API key in `.env`:
```
GROQ_API_KEY=gsk_your_actual_key_here
LLM_PROVIDER=groq
```

---

## STEP 5: Test with Sample Data

```bash
# Generate the 500-tag test dataset
python generate_test_data.py
# Output: data/sample_tags_500.csv

# Run parse-only first (no LLM, instant, verifies setup)
python pipeline.py data/sample_tags_500.csv --skip-llm
# Output: output/tag_dictionary.xlsx, tag_dictionary.json, analysis_report.txt

# Run full pipeline with LLM enrichment
python pipeline.py data/sample_tags_500.csv \
    --provider groq \
    --api-key gsk_your_key_here
# Output: enriched outputs with descriptions, equipment mappings, groupings
```

Check the output:
- Open `output/tag_dictionary.xlsx` in Excel
- Open `output/analysis_report.txt` in any text editor
- The JSON at `output/tag_dictionary.json` is for programmatic use

---

## STEP 6: Test with YOUR Data

Prepare a CSV file with your real tag names. Minimum format:

```csv
tag_name
FIC-2301A_PV
TT-4105B.EU
BM1_ZONE3_TEMP
```

Or with descriptions (optional):
```csv
tag_name,description
FIC-2301A_PV,Flow controller area 23
TT-4105B.EU,Temperature transmitter
```

The agent auto-detects:
- Column names (`tag_name`, `tagname`, `tag`, `name`, `point_name`, etc.)
- File delimiters (comma, semicolon, tab, pipe)
- Tag naming conventions (ISA, equipment-based, DCS-dot, PLC, mixed)

Run it:
```bash
python pipeline.py your_tags.csv --provider groq --api-key gsk_your_key
```

---

## STEP 7: Run the Streamlit Web UI

This gives you a browser-based interface — upload CSV, configure, run, download results.

```bash
streamlit run streamlit_app.py
```

Opens at: http://localhost:8501

What you'll see:
1. Upload your CSV on the main page
2. Configure LLM provider and API key in the sidebar
3. Preview discovered patterns before running
4. Click "Run Full Analysis"
5. View results in tables and charts
6. Download everything as a ZIP

---

## STEP 8: Run the FastAPI Service

This gives you a REST API endpoint for programmatic access.

```bash
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

Opens at: http://localhost:8000

### API Usage

**Health check:**
```bash
curl http://localhost:8000/health
```

**Analyze tags (returns JSON):**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@your_tags.csv" \
  -F "provider=groq" \
  -F "api_key=gsk_your_key"
```

**Analyze tags (returns Excel):**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@your_tags.csv" \
  -F "provider=groq" \
  -F "api_key=gsk_your_key" \
  -F "output_format=excel" \
  --output tag_dictionary.xlsx
```

**Parse only (no LLM, instant):**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@your_tags.csv" \
  -F "skip_llm=true"
```

**Interactive API docs:**
Open http://localhost:8000/docs in your browser — FastAPI generates Swagger UI automatically.

---

## STEP 9: Deploy with Docker

For deploying on a server, VM, or plant-side machine.

### Build and run

```bash
# 1. Make sure your .env file is configured
cat .env

# 2. Build and start both API + UI
docker compose up -d --build

# 3. Check they're running
docker compose ps

# 4. View logs
docker compose logs -f
```

This starts:
- **API** at http://your-server:8000
- **Streamlit UI** at http://your-server:8501

### Run with Ollama (on-premises, no internet)

If deploying at a plant where data can't leave the network:

```bash
# 1. Install Ollama on the server
curl -fsSL https://ollama.com/install.sh | sh

# 2. Pull model
ollama pull llama3.1:8b

# 3. Update .env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434/v1

# 4. Start
docker compose up -d --build
```

### Stop / Restart

```bash
docker compose down       # stop
docker compose up -d      # restart
docker compose up -d --build  # rebuild after code changes
```

---

## STEP 10: Deploy on a Cloud VM (Production)

For a persistent deployment accessible to your team.

### On AWS EC2 / Azure VM / GCP Compute:

```bash
# 1. SSH into your VM
ssh user@your-vm-ip

# 2. Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Log out and back in

# 3. Clone or copy your project
git clone https://github.com/your-org/tag-intelligence-agent.git
# OR scp the zip
scp tag-intelligence-agent.zip user@your-vm-ip:~/
ssh user@your-vm-ip "cd ~ && unzip tag-intelligence-agent.zip"

# 4. Configure
cd tag-intelligence-agent
cp .env.example .env
nano .env  # add your API key

# 5. Start
docker compose up -d --build

# 6. Open firewall (if needed)
# AWS: add inbound rules for ports 8000, 8501 in Security Group
# Azure: add inbound rules in NSG
# GCP: add firewall rules
```

Your team can now access:
- `http://your-vm-ip:8501` — Streamlit UI
- `http://your-vm-ip:8000/docs` — API docs

### (Optional) Add HTTPS with Nginx

```bash
sudo apt install nginx certbot python3-certbot-nginx

# Create nginx config
sudo nano /etc/nginx/sites-available/tag-intel
```

```nginx
server {
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }

    location /api/ {
        proxy_pass http://localhost:8000/;
        proxy_set_header Host $host;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/tag-intel /etc/nginx/sites-enabled/
sudo certbot --nginx -d your-domain.com
sudo systemctl restart nginx
```

---

## STEP 11: Push to GitHub

```bash
cd tag-intelligence-agent

git init
git add .
git commit -m "Initial commit: Tag Intelligence Agent MVP"

# Create repo on GitHub, then:
git remote add origin https://github.com/your-org/tag-intelligence-agent.git
git branch -M main
git push -u origin main
```

**Important:** Make sure `.env` is in `.gitignore` so your API keys don't leak.

---

## What to Do After Deployment

### Immediate (this week)

1. **Test on real tags.** Pull 200-500 tags from an actual historian/DCS you have access to. Run the pipeline. Compare LLM descriptions with what the tag actually is. Note where it's wrong.

2. **Iterate on prompts.** Open `llm_enricher.py`, find `SYSTEM_PROMPT`. Tweak it based on where the LLM got confused. Re-run. This is the fastest way to improve accuracy.

3. **Try different LLM models.** Groq offers several:
   - `llama-3.3-70b-versatile` — best quality, slower
   - `llama-3.1-8b-instant` — faster, less accurate
   - `mixtral-8x7b-32768` — good middle ground

### Next sprint (V1 features)

4. **Add time-series statistical profiling.** When users upload Parquet/CSV with actual data, compute per-tag fingerprints (mean/std/min/max, distribution shape, stationarity, update frequency). This fills the `stats` section of the schema and helps the LLM make better guesses.

5. **Add correlation-based relationship discovery.** Pairwise Spearman correlation + mutual information across all tags. Tags that correlate strongly likely belong to the same equipment/unit operation. This dramatically improves grouping accuracy.

6. **Add the interactive relationship graph.** Use `networkx` + `pyvis` to generate an HTML network graph showing tag relationships. Filterable by group, equipment, measurement type.

### Future (V2)

7. **Cumulative knowledge store.** Save tag dictionaries from past projects to a database. When running on a new plant, check if similar tags have been seen before. Over time, the agent gets smarter across engagements.

8. **P&ID image parsing.** Accept P&ID scans/images. Use a vision model to extract tag references from piping diagrams and cross-reference with the tag list.

---

## Troubleshooting

**"Connection refused" from Groq/Gemini:**
- Check your API key is correct
- Check internet connectivity
- Try: `curl https://api.groq.com/openai/v1/models -H "Authorization: Bearer YOUR_KEY"`

**"Rate limit exceeded" from Groq:**
- Reduce `BATCH_SIZE` to 10 in `.env` or sidebar
- Groq free tier allows ~30 requests/minute
- The pipeline auto-retries with backoff

**Streamlit won't start:**
- Check port 8501 isn't already in use: `lsof -i :8501`
- Try a different port: `streamlit run streamlit_app.py --server.port 8502`

**Docker build fails:**
- Make sure Docker daemon is running: `docker info`
- Try: `docker compose build --no-cache`

**Ollama model too slow:**
- Use a smaller model: `ollama pull qwen2.5:3b`
- Or use Groq for development (cloud, fast) and Ollama only for production deployment

**CSV not loading / wrong column detected:**
- Make sure first row has headers
- Rename your tag column to `tag_name` to be safe
- Check encoding: save as UTF-8
