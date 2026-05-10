<div align="center">
  <img src="frontend/public/logo.png" alt="NewsCelestia Logo" width="120" />
  <h1>🌌 NewsCelestia</h1>
  <p><strong>AI-Powered News Intelligence Platform</strong></p>
  
  <p>
    <a href="https://reactjs.org/"><img src="https://img.shields.io/badge/Frontend-React.js-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" /></a>
    <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" /></a>
    <a href="https://deepmind.google/technologies/gemini/"><img src="https://img.shields.io/badge/AI-Google%20Gemini-8E75B2?style=flat-square&logo=google&logoColor=white" alt="Gemini" /></a>
    <a href="https://newsdata.io/"><img src="https://img.shields.io/badge/Data-NewsData.io-FF4500?style=flat-square" alt="NewsData" /></a>
  </p>
</div>

---

## 📖 Overview

**NewsCelestia** is a premium, full-stack intelligence dashboard that completely automates news curation and analysis. Instead of just aggregating links, NewsCelestia uses **Google Gemini 2.5 Flash** to read, analyze, and digest global news into highly actionable insights in real-time.

Featuring a breathtaking glassmorphic UI, real-time background processing pipelines, and a dual-fetcher engine, this platform is designed for analysts, executives, and tech enthusiasts who want signal over noise.

## ✨ Key Features

*   **🧠 Deep Cognitive AI Processing:** Every article is autonomously read by Google Gemini to extract:
    *   *Concise Summaries* (Bypassing clickbait)
    *   *Sentiment Analysis* (Positive/Negative/Neutral with confidence scoring)
    *   *Key Bullet Insights* (Top 3-5 factual takeaways)
    *   *SEO Keywords* (For rapid categorization)
*   **🔗 Dual-API Ingestion Engine:** Merges real-time premium data from `NewsData.io` with a robust, zero-key custom RSS scraper targeting top-tier global publishers (NYT, BBC, TechCrunch, etc.).
*   **⚡ Real-Time Pipeline:** Advanced background tasks built with Python & FastAPI process AI rate limits gracefully and push updates to the UI dynamically.
*   **💎 Premium Glassmorphism UI:** Built in React with an obsessive focus on aesthetics—frosted glass sidebars, glowing gradients, floating semantic badges, and micro-animations.

## 🏗️ Architecture

```mermaid
graph LR
    A[NewsData API] -->|Raw Data| C(FastAPI Backend)
    B[RSS Feeds] -->|Raw XML| C
    C -->|Text Prompt| D[Google Gemini]
    D -->|JSON Intelligence| C
    C -->|Commits| E[(SQLite DB)]
    E -->|REST API| F[React Dashboard]
```

## 🚀 Quick Start

### 1. Backend Setup (FastAPI)
Open a terminal and start the Python API:
```bash
cd backend
python -m venv venv
source venv/Scripts/activate  # Or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
```

**Create a `.env` file in the `backend/` directory:**
```env
NEWSDATA_API_KEY=your_newsdata_key_here
GEMINI_API_KEY=your_google_gemini_key_here
DATABASE_URL=sqlite:///./news_intelligence.db
```

**Run the server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*(The backend will automatically start fetching and analyzing news in the background!)*

### 2. Frontend Setup (React)
Open a **second** terminal and start the UI:
```bash
cd frontend
npm install
npm start
```
The stunning dashboard will immediately open at `http://localhost:3000`.

## ⚙️ Built With
*   **Frontend:** React.js, Custom Vanilla CSS (Glassmorphism), Context API
*   **Backend:** FastAPI, SQLAlchemy, SQLite, BackgroundTasks
*   **AI SDK:** `google-genai` (Google Gemini 2.5 Flash)
*   **Data Sources:** NewsData.io REST API + `feedparser` (RSS)

<div align="center">
  <i>Developed by Drishya Tomar</i>
</div>