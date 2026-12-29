# 🧭 AI Learning Roadmap Assistant
**Your Personal AI Learning Planner** — A single-agent **CrewAI** web application powered by **Google Gemini**, **Tavily Search API**, and **Streamlit**.

---

## 🏗️ Architecture Overview

This application implements a genuine **Single-Agent CrewAI Architecture**:

- **Agent Name:** `LearningRoadmapAgent`
- **Role:** Intelligent Learning and Skill Development Assistant
- **LLM:** Google Gemini API (`gemini/gemini-2.5-flash` by default)
- **Conversational Memory:** Streamlit Session State (retains active roadmap, recent conversation turns, preferences, and progress)
- **Tools (genuine CrewAI `BaseTool` with Pydantic input schemas):**
  1. **`LearningResourceSearchTool`** *(Tavily Search API)* — Searches live web sources for online courses, official documentation, tutorials, YouTube resources, and certifications. Never invents URLs.
  2. **`LearningRoadmapGeneratorTool`** *(Python)* — Generates structured, phased, realistically sequenced learning roadmaps with weekly schedules, exercises, projects, assessments, and outcomes.
  3. **`RoadmapModificationTool`** *(Python)* — Updates an existing JSON roadmap (duration, weekly hours, difficulty level, adding/removing topics, extra projects) and automatically rebuilds the weekly schedule.

---

## 📁 Project Structure

```text
ai_learning_roadmap_assistant/
├── app.py                   # Streamlit frontend & ChatGPT-style UI
├── agent.py                 # Single CrewAI agent orchestration
├── tools.py                 # 3 CrewAI tools (Pydantic-validated)
├── requirements.txt         # Compatible Python 3.11 dependencies
├── runtime.txt              # Python 3.11 runtime specification
├── .env.example             # API configuration template
├── .gitignore               # Protects credentials & temp files
├── .streamlit/
│   └── config.toml          # Streamlit theme & server config
├── tests/
│   └── test_tools.py        # Local unit tests (no API keys needed)
└── README.md                # Documentation & deployment guide
```

---

## 🔑 Obtaining API Keys

1. **Google Gemini API Key (Required):**
   - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Click **Create API Key** and copy your key.
2. **Tavily Search API Key (Optional):**
   - Visit [Tavily](https://app.tavily.com/)
   - Sign up and copy your API key to enable live web learning-resource search.

---

## 💻 Local Setup & Running

### 1. Prerequisites
- Python **3.11** installed.

### 2. Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your keys:
```bash
cp .env.example .env
```
Edit `.env`:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
GEMINI_MODEL=gemini/gemini-2.5-flash
```
*(You can also leave `.env` empty and enter keys directly in the app's left sidebar.)*

### 4. Run the Application
```bash
streamlit run app.py
```

### 5. Run Local Unit Tests (No API Keys Required)
```bash
python tests/test_tools.py
```

---

## ☁️ Deploying to GitHub + Streamlit Community Cloud

1. **Push to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit: AI Learning Roadmap Assistant"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
   *(Make sure `.env` and `.streamlit/secrets.toml` are NOT committed — `.gitignore` protects them.)*

2. **Deploy on Streamlit Community Cloud:**
   - Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
   - Click **New app** and select your repository, branch (`main`), and main file path (`app.py`).
   - Open **Advanced settings** → **Secrets** and add:
     ```toml
     GOOGLE_API_KEY = "your_gemini_api_key_here"
     TAVILY_API_KEY = "your_tavily_api_key_here"
     GEMINI_MODEL = "gemini/gemini-2.5-flash"
     ```
   - Click **Deploy**.

3. **Updating After Deployment:**
   - Commit and push changes to your GitHub `main` branch; Streamlit Community Cloud automatically redeploys the updated app.
