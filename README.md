# Voice Assistant (LiveKit + Gemini)

This project is a simple voice assistant with:

- **Backend**: FastAPI, LiveKit Python SDK, Google Generative AI (Gemini).
- **Frontend**: React + TypeScript, Material UI, browser Web Speech API, browser speech synthesis.

You can speak to the assistant in your browser and hear spoken responses.

---

## 1. Prerequisites

- **Python**: 3.10+ (you are currently using a `myenv` virtualenv)
- **Node.js**: 16+ (with npm or yarn)
- **Google Generative AI API key** (for Gemini)
- A modern browser (Chrome recommended) for Web Speech API support.

Project layout:

- `backend/` – FastAPI app and services
- `frontend/` – React app
- `myenv/` – Python virtual environment (optional but recommended)

---

## 2. Backend Setup

### 2.1. Create & activate virtualenv (if not already)

From project root:

```bash
python -m venv myenv
source myenv/bin/activate  # macOS / Linux
# .\\myenv\\Scripts\\activate  # Windows (PowerShell)
```

### 2.2. Install Python dependencies

From the **`backend/`** directory:

```bash
cd backend
pip install -r requirements.txt
```

This installs FastAPI, Uvicorn, google-generativeai, LiveKit, SpeechRecognition, etc.

### 2.3. Configure environment variables

Create `backend/.env` (same directory as `requirements.txt`) with at least:

```env
GEMINI_API_KEY=your_google_generative_ai_api_key_here
LIVEKIT_API_KEY=your_livekit_api_key_here
LIVEKIT_API_SECRET=your_livekit_api_secret_here
LIVEKIT_WS_URL=wss://your-instance.livekit.cloud

# Optional
DEBUG=True
```

Notes:

- `GEMINI_API_KEY` must be a valid Google Generative AI key with access to **Gemini 2.5**.
- LiveKit credentials are currently used for joining a room only; the core voice interaction uses browser audio.

### 2.4. Run the backend server

From `backend/` (with virtualenv activated):

```bash
uvicorn app.main:app --reload
```

The server will start at:

- `http://127.0.0.1:8000`

Quick tests:

- Health check:
  ```bash
  curl http://127.0.0.1:8000/
  ```
- Text chat check:
  ```bash
  curl -X POST http://127.0.0.1:8000/chat \
    -H "Content-Type: application/json" \
    -d '{"message": "Hello, how are you?"}'
  ```
  You should get a natural language `response` from Gemini.

---

## 3. Frontend Setup

### 3.1. Install Node dependencies

From the **`frontend/`** directory:

```bash
cd frontend
npm install
# or
# yarn
```

### 3.2. Run the React dev server

From `frontend/`:

```bash
npm start
# or
# yarn start
```

You should see output like:

- Local: `http://localhost:3000`

Open `http://localhost:3000` in your browser.

> Note: This is a development build. For production, use `npm run build`.

---

## 4. Using the Voice Assistant

1. Make sure **backend** is running at `http://127.0.0.1:8000`.
2. Make sure **frontend** is running at `http://localhost:3000`.
3. In the browser:
   - Open `http://localhost:3000`.
   - Enter a room name and your name (defaults are fine).
   - Click **Connect**.
4. Click the **microphone button**:
   - The browser will ask for microphone permission (allow it).
   - Speak a sentence (e.g., "What can you do?").
5. Flow:
   - Browser uses **Web Speech API** to transcribe your speech to text.
   - Frontend sends text to `POST /chat` on the backend.
   - Backend uses **Gemini** (via `GeminiService`) to generate a reply.
   - Frontend displays the reply in the chat UI.
   - Browser uses **speechSynthesis** to speak the reply aloud.

You should see:

- Your spoken text as a **user** message bubble.
- The assistant's text as an **assistant** bubble.
- The assistant's voice response played through your speakers.

---

## 5. Common Issues & Tips

- **Gemini model errors (404 model not found)**
  - Usually caused by a mismatch between `google-generativeai` version and model name.
  - Ensure you’re using a supported model (`gemini-2.5-flash` in `GeminiService`) and a recent `google-generativeai` version.
- **`GEMINI_API_KEY` errors**
  - Double-check the key in `backend/.env`.
  - Make sure the key is enabled for the Generative Language API.
- **CORS / network errors**
  - Backend assumes frontend origin `http://localhost:3000` (see `ALLOWED_ORIGINS` in `app/config.py`).
  - If you change the frontend host/port, update `ALLOWED_ORIGINS` accordingly.
- **Browser speech recognition not working**
  - Web Speech API is best supported in Chrome.
  - If `SpeechRecognition` / `webkitSpeechRecognition` is undefined, try a different browser.

---

## 6. Useful Commands Summary

From project root:

```bash
# Activate virtualenv
source myenv/bin/activate

# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (in another terminal window/tab)
cd frontend
npm install
npm start
```

Then visit `http://localhost:3000`, connect, tap the mic, and talk to your assistant.
