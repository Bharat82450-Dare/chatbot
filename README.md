# Standalone Campus Companion Chatbot

This folder contains a fully functional, standalone version of the Campus Companion Chatbot. It runs as a microservice independent of the main CollegeCompanion Flask application while retaining all core features.

## Features

1. **Rule-Based Slot Extraction**: Automatically handles intent detection and parses slots (e.g., branch, year, division, subject) for precise structured queries.
2. **Local Data Retrieval**: Fetches structured campus information (timetables, bus schedules, events) locally from the CSV files stored inside `backend/data/`.
3. **Google Gemini AI Integration**: Seamlessly detects "general" queries and provides intelligent, contextual advice (career guidance, study tips, project ideas) using Google Gemini 2.5 Flash Lite.
4. **Smart Fallback**: If a structured query (like a timetable lookup) misses locally, it automatically falls back to Gemini AI for a helpful contextual response.
5. **Standalone Frontend & Admin Dashboard**: Includes its own isolated chat client (`fronend/chat.html`) and an admin panel (`fronend/admin.html`) to manage schedules without needing the main application.

## Setup Instructions

To run this folder separately from the main project, follow these steps:

### 1. Install Dependencies
Make sure you have all required Python packages installed. From this directory (`chatbot/`), run:

```bash
pip install fastapi uvicorn pydantic google-genai python-dotenv
```

### 2. Configure Environment Variables
To enable the AI assistant capabilities, create a `.env` file inside this folder with your Gemini API details:

```env
GEMINI_API_KEY=your_actual_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
```
*(Note: If you run without a `.env` file or `GEMINI_API_KEY`, the chatbot will gracefully run in rule-based-only mode, and the AI features will be disabled).*

## How to Run

Because of how the Python packages are structured, you must run the server as a module from the root of this `chatbot` folder.

**Do NOT run `python backend/app.py` directly.**

Instead, start the backend server using:

```bash
python -m backend.app
```

*Alternatively, use Uvicorn for auto-reloading during development:*
```bash
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

## Accessing the Chatbot

1. Open `fronend/chat.html` directly in your web browser. 
2. The user interface will automatically connect to your local backend API running on `http://127.0.0.1:8000/chat`.
3. You can also open `fronend/admin.html` to add new timetable entries or events to the local CSVs.
