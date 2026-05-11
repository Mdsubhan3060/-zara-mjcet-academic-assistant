# 🎓 Zara – Intelligent Academic Assistant for MJCET

> An AI-powered multi-agent chatbot that gives MJCET students instant answers about their syllabus, academic records, and career opportunities — all in one place.

**Source:** [github.com/Mdsubhan3060/-zara-mjcet-academic-assistant](https://github.com/Mdsubhan3060/-zara-mjcet-academic-assistant)

---

## 💡 What is Zara?

Students at MJCET constantly juggle multiple sources of information — PDFs for syllabus, spreadsheets for marks, websites for internships. **Zara eliminates that friction.**

Ask Zara anything in plain English:
- *"What are the subjects in CSE 5th semester?"*
- *"Who is the topper in ECE department?"*
- *"Are there any scholarships for engineering students right now?"*

Zara understands the question, routes it to the right engine, and responds instantly — no login, no navigation, no digging through files.

---

## 🏗️ Architecture

Zara is built on a **multi-agent architecture** where a central LLM-powered router classifies each query and dispatches it to the most appropriate specialist agent.

```
User Question
      │
      ▼
 ┌─────────────┐
 │   Router    │  ← GPT-4o classifies intent
 └──────┬──────┘
        │
   ┌────┴─────────────────────┐
   │                          │
   ▼          ▼               ▼               ▼
SQL Agent   RAG Agent     News Agent     General (inline)
(Records)  (Syllabus)   (Live Web)     (router.py)
```

Greeting and general university questions are answered directly in **`router.py`** (no separate agent module). The SQL, RAG, and news paths each use a dedicated agent module.

| Agent | Handles | Technology |
|---|---|---|
| **Router** | Classifies intent into sql / rag / news / general / greeting; handles general + greeting replies | Azure OpenAI GPT-4o |
| **SQL Agent** | Student records, CGPA, attendance, toppers, pass/fail | GPT-4o + SQLite |
| **RAG Agent** | Syllabus, subjects, curriculum, course content, faculty | FAISS + HuggingFace Embeddings + GPT-4o |
| **News Agent** | Scholarships, internships, hackathons, placements | Tavily Web Search API |
| **Cache Layer** | Avoids repeated API calls for identical questions | SQLite hash cache |

---

## ✨ Key Features

- 🧠 **Smart Routing** — GPT-4o reads the intent and picks the right agent every time, even for follow-up questions with conversation history
- 📄 **RAG over Syllabus PDFs** — Department-wise PDF ingestion with semester-aware chunking so students get precise subject lists per semester
- 📊 **Natural Language to SQL** — Ask about marks or attendance in plain English; GPT-4o generates the SQL query and formats the result conversationally
- 🌐 **Live Opportunity Search** — Tavily-powered real-time search for internships, scholarships, and hackathons relevant to Indian engineering students
- ⚡ **Response Caching** — Exact-match SQLite cache cuts repeat query latency to near zero
- 💬 **Conversation Memory** — Last 10 messages passed as history so follow-up questions resolve correctly
- 🎨 **Polished UI** — Custom Streamlit interface with glassmorphism design, animated messages, and source badges

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **LLM** | Azure OpenAI GPT-4o |
| **Orchestration** | LangChain |
| **Vector Store** | FAISS (local) |
| **Embeddings** | HuggingFace `all-MiniLM-L6-v2` |
| **Web Search** | Tavily API |
| **Database** | SQLite |
| **Frontend** | Streamlit |
| **Deployment** | Azure App Service |

---

## 📁 Project Structure

Repository root (e.g. `zara-mjcet-academic-assistant/` if you clone with the directory name shown below):

```
.
├── agents/
│   ├── router.py         # LLM-powered intent classifier + dispatcher
│   ├── rag_agent.py      # PDF ingestion, FAISS search, GPT-4o answer
│   ├── sql_agent.py      # Text-to-SQL + result formatting
│   └── news_agent.py     # Tavily live web search
├── ui/
│   └── streamlit_app.py  # Chat interface
├── utils/
│   ├── cache.py          # SQLite response cache
│   └── db_loaer.py       # Excel → SQLite loader
├── data/
│   ├── vectorstore/      # FAISS index (pre-built)
│   ├── sql/              # mjcet.db + cache.db
│   ├── cse/              # Syllabus PDFs
│   ├── ece/
│   ├── it/
│   └── civil/
├── requirements.txt
└── .env                  # create locally; never commit secrets
```

---

## 🚀 Running Locally

**1. Clone the repo**
```bash
git clone https://github.com/Mdsubhan3060/-zara-mjcet-academic-assistant.git zara-mjcet-academic-assistant
cd zara-mjcet-academic-assistant
```

The extra argument sets a local folder name without a leading hyphen so `cd` behaves predictably in all shells. To use the default folder name instead: `cd -- -zara-mjcet-academic-assistant`.

**2. Create a virtual environment**
```bash
python -m venv venv
source venv/bin/activate       # Mac/Linux
venv\Scripts\activate          # Windows
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Set up environment variables**

Copy the template and edit (this file is safe to commit; **never** commit `.env`):

```bash
cp .env.example .env
```

Edit `.env` in the **repository root** (same folder as `requirements.txt`):
```
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-endpoint.cognitiveservices.azure.com/
AZURE_OPENAI_API_VERSION=2024-12-01-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
# Optional: separate Azure deployment for routing only (defaults to gpt-4o)
AZURE_OPENAI_DEPLOYMENT_NAME_ROUTER=gpt-4o
TAVILY_API_KEY=your_tavily_key_here
```

**5. Load student data into SQLite** *(first time only)*

From the repository root:
```bash
python utils/db_loaer.py
```

**6. Run the app**

From the repository root:
```bash
streamlit run ui/streamlit_app.py
```

---

## 🔒 Secrets and Git

- **`.env` is listed in `.gitignore`** so it is not committed. Only **`.env.example`** (placeholders, no secrets) belongs in the repo.
- If `.env` was ever committed or pushed before, **rotate every exposed API key** in Azure and Tavily, then remove the file from Git history or delete the leaked commit on GitHub.

### Push to GitHub (first time from this folder)

```bash
git init
git add .
git status   # confirm .env and venv/ are NOT listed
git commit -m "Initial commit: Zara academic assistant"
git branch -M main
git remote add origin https://github.com/Mdsubhan3060/-zara-mjcet-academic-assistant.git
git push -u origin main
```

If the GitHub repo already has commits, use `git pull origin main --allow-unrelated-histories` (resolve any conflicts), then `git push`.

---

## ☁️ Deployment (Azure App Service)

1. Push code + `data/` folder to GitHub. Confirm **`.env` does not appear** on GitHub (only `.env.example`).
2. Create an **Azure App Service** — **Python 3.12**, **Linux**. The repo includes `runtime.txt` so the runtime version is explicit.
3. Under **Configuration → Application settings**, add each variable from `.env.example` with your **real** values (same names as in `.env`). Azure injects them as environment variables; you do **not** upload `.env` to the server as a file.
4. Add **`WEBSITES_PORT`** = `8000` so the platform matches the Streamlit port below.
5. Connect the app to your repo (**Deployment Center → GitHub**) and deploy the `main` branch.
6. **Startup command** (repository root as the app folder):

```
python -m streamlit run ui/streamlit_app.py --server.port 8000 --server.address 0.0.0.0
```

7. After deploy, open the app URL from **Overview**. If the build fails, check **Deployment Center → Logs** and **Log stream** under Monitoring.

> **Note:** First cold start takes ~2 minutes as the HuggingFace embedding model (`all-MiniLM-L6-v2`) is downloaded. Subsequent requests are fast.

---

## 🙋 About

Built for **Muffakham Jah College of Engineering and Technology (MJCET)**, Hyderabad.

Zara was designed to reduce the information gap for students — making academic data accessible through conversation rather than manual lookup.
