# ⚡ VECTOR — Personal AI Assistant

> A full-featured, Jarvis-inspired personal AI assistant built with **FastAPI**, **Google Gemini**, **SQLite**, and a custom **interactive web UI**.

---

## ✨ Features

- **💬 Intelligent Conversation & Voice**
  - Natural, context-aware chat powered by Google Gemini (`gemini-3.5-flash-lite`)
  - Built-in **Voice Input** (Web Speech API) and **Voice Replies** (Text-to-Speech)
  - Saved chat history with **Pin**, **Inline Rename**, and **Delete**
  - Copyable code blocks with language headers and auto-expanding multi-line input

- **🧠 Long-Term Memory**
  - Persists user preferences, ongoing projects, and past conversations in SQLite (`data/assistant.db`)
  - Automatically retrieves relevant past context when answering

- **✅ Personal Task Management**
  - Create and manage **to-do lists**, **reminders**, and **study schedules** via natural language

- **🌐 Live Internet Research**
  - Real-time web search (`ddgs`) and webpage content extraction (`BeautifulSoup`)
  - Compare sources, summarize articles, and generate research reports

- **📄 File & Document Intelligence**
  - Upload **Images, PDF, Word (`.docx`), Excel (`.xlsx`), and CSV** files directly in chat
  - Read, summarize, and analyze documents & images
  - **Edit PDF, Word, and Excel files** while preserving original formatting, with instant download links
  - Generate **bar, line, and scatter charts** from datasets (`pandas` + `matplotlib`)

- **💻 Coding & GitHub Assistant**
  - Generate, debug, and explain code in Python, Java, C++, JavaScript, and more
  - Execute and test Python snippets directly
  - Inspect public GitHub repositories

---

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, Google GenAI SDK (`google-genai`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, HTML5 Canvas (magnetic constellation background)
- **Database:** SQLite
- **Documents & Data:** PyMuPDF (`fitz`), `pypdf`, `python-docx`, `openpyxl`, `pandas`, `matplotlib`
- **Research:** `ddgs`, `beautifulsoup4`, `requests`

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/Personal-AI-Assistant-.git
cd Personal-AI-Assistant-
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your Gemini API key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
APP_HOST=127.0.0.1
APP_PORT=8000
```

### 4. Run VECTOR
Double-click `start_vector.bat` (Windows) **or** run:
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Open **http://127.0.0.1:8000/** in your browser.

---

## 📁 Project Structure

```text
Personal-AI-Assistant-/
├── backend/
│   ├── main.py          # FastAPI app & REST endpoints
│   ├── brain.py         # Gemini LLM orchestrator & tool calling
│   ├── memory.py        # Long-term memory & chat session persistence (SQLite)
│   ├── tasks.py         # To-do lists, reminders & study schedules
│   ├── research.py      # Web search & webpage reader
│   ├── documents.py     # PDF, Word, Excel, CSV & chart tools
│   ├── coding.py        # Python runner & GitHub repo inspector
│   └── config.py        # Environment & path configuration
├── frontend/
│   └── index.html       # Interactive Chat + Voice + File Upload UI
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## 🔮 Future Enhancements

- **🎨 Image Editing:** AI-powered image generation and in-chat image editing
- **🧭 Semantic Vector Memory:** Upgrade long-term memory with vector embeddings (e.g., ChromaDB / FAISS) for deeper semantic recall
- **🔔 Live Notifications & Scheduler:** Background reminder alerts and calendar sync
- **🐙 Full GitHub Actions:** Create/review pull requests, manage issues, and commit changes directly from chat
- **📱 Mobile & Desktop App:** Responsive PWA or desktop wrapper for quick voice access anywhere

---

## 📄 License

This project is licensed under the terms of the [LICENSE](LICENSE) file.
