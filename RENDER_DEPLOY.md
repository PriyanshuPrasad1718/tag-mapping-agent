# Deploying on Render — Step by Step

This guide gets your Tag Intelligence Agent live on Render with credentials stored safely.

---

## How Credentials Stay Safe

Render stores environment variables as **encrypted secrets**:
- They are **never** visible in your code, logs, or build output
- They are **never** committed to GitHub
- They are only injected into the running container at runtime
- Even Render dashboard masks them by default (click to reveal)

Your API key lives ONLY in Render's secret store, not in any file.

---

## Step 1: Push to GitHub

Render deploys from a Git repo. Push your project first.

```bash
cd tag-intelligence-agent

# Initialize git
git init
git add .
git commit -m "Tag Intelligence Agent — ready for Render"

# Create a repo on GitHub (github.com/new), then:
git remote add origin https://github.com/YOUR_USERNAME/tag-intelligence-agent.git
git branch -M main
git push -u origin main
```

**Verify:** `.env` is NOT in your repo (it's in `.gitignore`). Your API key never touches GitHub.

---

## Step 2: Create a Render Account

1. Go to [render.com](https://render.com)
2. Sign up (free, connect your GitHub account)
3. Authorize Render to access your repositories

---

## Step 3: Deploy the Streamlit UI

### Option A: One-Click Blueprint (Recommended)

1. Go to [render.com/deploy](https://render.com/deploy)
2. Paste your GitHub repo URL
3. Render reads `render.yaml` and sets up everything automatically
4. It will prompt you for the secret environment variables (`GROQ_API_KEY`)
5. Paste your key — it's stored encrypted
6. Click **Deploy**

### Option B: Manual Setup

1. Go to your Render Dashboard → **New** → **Web Service**

2. Connect your GitHub repo (`tag-intelligence-agent`)

3. Fill in the settings:

   | Field | Value |
   |-------|-------|
   | **Name** | `tag-intelligence-agent` |
   | **Region** | Pick closest to you |
   | **Runtime** | `Python 3` |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `streamlit run streamlit_app.py --server.port $PORT --server.address 0.0.0.0` |
   | **Instance Type** | `Free` (or `Starter` for better performance) |

4. Click **Advanced** → **Add Environment Variable**:

   | Key | Value | Secret? |
   |-----|-------|---------|
   | `GROQ_API_KEY` | `gsk_your_key_here` | ✅ Yes (click the lock icon) |
   | `LLM_PROVIDER` | `groq` | No |
   | `LLM_MODEL` | `llama-3.3-70b-versatile` | No |
   | `PYTHON_VERSION` | `3.11.9` | No |

5. Click **Create Web Service**

6. Wait 2-3 minutes for build + deploy

7. Render gives you a URL like: `https://tag-intelligence-agent.onrender.com`

---

## Step 4: Verify It Works

1. Open your Render URL in a browser
2. You should see the Streamlit UI with "🔑 API key configured on server" in the sidebar
3. Upload `data/sample_tags_500.csv` (or any tag CSV)
4. Click **Run Full Analysis**
5. Download the results

---

## Step 5 (Optional): Deploy the FastAPI Too

If you also want the REST API endpoint:

1. Render Dashboard → **New** → **Web Service**
2. Connect the same GitHub repo
3. Settings:

   | Field | Value |
   |-------|-------|
   | **Name** | `tag-intelligence-api` |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `uvicorn api:app --host 0.0.0.0 --port $PORT` |
   | **Instance Type** | `Free` |

4. Add the same environment variables (copy from the UI service)

5. Your API will be at: `https://tag-intelligence-api.onrender.com`

Test it:
```bash
# Health check
curl https://tag-intelligence-api.onrender.com/health

# Analyze tags
curl -X POST https://tag-intelligence-api.onrender.com/analyze \
  -F "file=@your_tags.csv" \
  -F "provider=groq"

# API docs (Swagger UI)
# Open: https://tag-intelligence-api.onrender.com/docs
```

Note: the API reads `GROQ_API_KEY` from the server environment, so the caller doesn't need to send it. But if you want users to bring their own key, they can pass it via the `api_key` form field.

---

## How the Credential Flow Works

```
┌─────────────────────┐
│  Render Dashboard    │
│  (Secret Env Vars)   │
│                      │
│  GROQ_API_KEY=gsk_.. │  ← encrypted at rest, never in code
└──────────┬──────────┘
           │ injected at runtime
           ▼
┌─────────────────────┐
│  Your App Container  │
│                      │
│  os.environ[         │
│    "GROQ_API_KEY"    │  ← only exists in memory
│  ]                   │
└──────────┬──────────┘
           │ used in API call
           ▼
┌─────────────────────┐
│  Groq / Gemini API   │
│  (HTTPS encrypted)   │
└─────────────────────┘
```

At no point is your key:
- In your GitHub repo
- In build logs
- In application logs (the app never prints it)
- Visible to end users (sidebar shows "🔑 API key configured on server")

---

## Managing Environment Variables on Render

### View / Edit:
Dashboard → Your Service → **Environment** tab

### Rotate a key:
1. Get a new key from Groq/Gemini
2. Dashboard → Environment → Edit `GROQ_API_KEY` → paste new value → Save
3. Render auto-restarts the service with the new key

### Switch LLM provider:
1. Dashboard → Environment
2. Change `LLM_PROVIDER` to `gemini`
3. Add `GEMINI_API_KEY` as a new secret
4. Save → auto-restart

---

## Free Tier Limitations

Render's free tier:
- **Spins down after 15 min of inactivity** — first request after sleep takes ~30-60 seconds
- **750 hours/month** — enough for continuous use
- **Limited RAM** — fine for 500-tag batches, may struggle with 5000+

For production use, upgrade to **Starter** ($7/month):
- No spin-down
- Better RAM and CPU
- Custom domains

---

## Custom Domain (Optional)

1. Dashboard → Your Service → **Settings** → **Custom Domains**
2. Add your domain: `tags.yourcompany.com`
3. Render gives you a CNAME record
4. Add the CNAME in your DNS provider (GoDaddy, Cloudflare, etc.)
5. Render auto-provisions HTTPS (free SSL certificate)

---

## Troubleshooting

**Build fails with "No module named X":**
- Check `requirements.txt` has all packages
- Render logs show exact error: Dashboard → Your Service → **Events** tab

**App crashes on startup:**
- Check the start command matches exactly
- Look at **Logs** tab in Render dashboard

**"API key not configured" in the UI:**
- Dashboard → Environment → verify `GROQ_API_KEY` is set
- After adding/changing env vars, the service auto-restarts

**Slow first load:**
- Free tier spins down after 15 min idle
- First request after sleep takes ~30-60s to cold start
- Upgrade to Starter ($7/mo) to eliminate this

**Rate limit errors from Groq:**
- Reduce batch size to 10 in the sidebar
- Groq free tier: ~30 requests/min, ~14,400/day
- For heavy use, get a paid Groq plan or switch to Gemini
