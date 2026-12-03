# Yui

Personal AI companion for study, tasks and Japanese practice.

## Setup (Windows)
1. `python -m venv venv`
2. `source venv/Scripts/activate` (Git Bash)
3. `pip install -r requirements.txt`
4. Widget only: `pip install -r requirements_widget.txt`
5. `cp .env.example .env`, then fill in `GEMINI_API_KEY`

## Run
- Terminal chat: `python chat.py`
- Desktop widget: `python yui_widget.py`

## Notes
- Gemini is the main provider. Groq is an optional fallback (set `ENABLE_PROVIDERS=gemini,groq`).
- Data is stored in `yui.db` (SQLite, WAL mode).