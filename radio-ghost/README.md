# Radio Ghost — An AI-Powered Haunted Radio Station

Radio Ghost is an immersive, interactive web application that simulates tuning into mysterious radio broadcasts from different historical eras. Powered by local AI models via Ollama and local TTS engines.

## Features
- **Vintage Radio Interface**: Authentic vintage controls, frequency dials, station indicators, and static volume.
- **5 Unique Stations**:
  - The Lost Frequency (103.7 FM) - Supernatural mysteries
  - Midnight Archives (88.9 FM) - Forgotten historical stories
  - The Séance Hour (66.6 AM) - Interactive supernatural drama
  - Día de los Muertos (11.02 FM) - Remembrance & family history
  - The Haunted Terminal (404 AM) - Technology horror
- **Local AI & Open Source**: Ollama (Gemma 3 4B / Qwen 2.5 7B) + Local TTS fallback.
- **Interactive Transcripts**: Synchronized segment playback and clickable timeline.
- **Persistent Library**: Saved broadcasts stored in SQLite.

## Architecture
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Howler.js
- **Backend**: FastAPI, SQLModel/SQLite, Pydantic, HTTPX (Ollama client)

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.
