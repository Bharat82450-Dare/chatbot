from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from backend.retriever import Retriever
from backend.admin import router as admin_router  # ✅ REQUIRED
import re
import os
from datetime import datetime

try:
    from google import genai as _google_genai  # type: ignore[import]
    _GEMINI_AVAILABLE = True
except ImportError:
    _google_genai = None  # type: ignore[assignment]
    _GEMINI_AVAILABLE = False

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-lite")

GEMINI_SYSTEM_PROMPT = (
    "You are Campus Companion AI — a helpful assistant built into a college student portal "
    "for engineering students in India.\n"
    "You help students with:\n"
    "- Career guidance based on their academic strengths and interests\n"
    "- Study tips and brief concept explanations (DSA, DBMS, OS, CN, etc.)\n"
    "- Internship and project advice aligned with their goals\n"
    "- General college life, placement prep, and skill-building guidance\n\n"
    "Guidelines:\n"
    "- Keep responses concise: 3-5 sentences unless the student asks for detail.\n"
    "- Be encouraging, practical, and friendly.\n"
    "- Use simple language; avoid corporate jargon.\n"
)

_gemini_client = None

def _get_gemini_client():
    global _gemini_client
    if _gemini_client is not None:
        return _gemini_client
    if not _GEMINI_AVAILABLE:
        return None
    if not GEMINI_API_KEY:
        return None
    try:
        _gemini_client = _google_genai.Client(api_key=GEMINI_API_KEY)
    except Exception:
        return None
    return _gemini_client

def gemini_reply(query: str) -> str:
    client = _get_gemini_client()
    if client is None:
        return (
            "The AI assistant is not available right now. "
            "Please set the GEMINI_API_KEY environment variable and ensure "
            "google-genai is installed."
        )

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=query,
            config=_google_genai.types.GenerateContentConfig(
                system_instruction=GEMINI_SYSTEM_PROMPT,
                temperature=0.7,
                max_output_tokens=512,
            ),
        )
        return response.text.strip()
    except Exception as exc:
        return f"AI assistant encountered an error: {exc}"

app = FastAPI(title="Campus Companion AI – Structured Chatbot")

# ✅ INCLUDE ADMIN ROUTES (THIS FIXES 404)
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

retriever = Retriever()


# ================= REQUEST MODEL ================= #

class ChatRequest(BaseModel):
    user_id: str | None = None
    query: str


# ================= INTENT DETECTION ================= #

_TIMETABLE_KEYWORDS = {
    "timetable", "schedule", "class", "lecture", "lab", "slot", "room",
    "when is", "what time", "period", "practicals", "tutorial", "theory",
}
_GENERAL_KEYWORDS = {
    "career", "skill", "study", "tip", "advice", "recommend", "explain",
    "help me", "how to", "what is", "what are", "learn", "job", "intern",
    "internship", "project", "resume", "cgpa", "placement", "roadmap",
    "interview", "prepare", "focus", "weak", "strong", "improve", "suggest",
    "which language", "which technology", "should i", "good at", "best way",
}

def detect_intent(query: str):
    q = query.lower()

    if "bus" in q:
        return "bus"

    if any(kw in q for kw in ["event", "hackathon", "gaming", "sih", "prom", "fest"]):
        return "event"

    if any(kw in q for kw in _TIMETABLE_KEYWORDS):
        return "timetable"
        
    if any(kw in q for kw in _GENERAL_KEYWORDS):
        return "general"

    return "timetable"


# ================= SLOT EXTRACTION ================= #

YEARS = ["fy", "sy", "ty", "ly"]

def extract_slots(query: str):
    q = query.lower()

    slots = {
        "branch": None,
        "year": None,
        "division": None,
        "section": None,
        "subject": None,
        "type": None
    }

    # Branch — match longest first so "cse" doesn't get overwritten by "se"
    for b in ["cse", "aids", "civil", "entc", "se"]:
        if re.search(rf"\b{b}\b", q):
            slots["branch"] = b.upper()
            break

    # Year
    for y in YEARS:
        if re.search(rf"\b{y}\b", q):
            slots["year"] = y.upper()

    # Section (B4 etc)
    sec_match = re.search(r"\b([abcd][1-4])\b", q)
    if sec_match:
        slots["section"] = sec_match.group(1).upper()
        slots["division"] = sec_match.group(1)[0].upper()

    # Division only
    else:
        div_match = re.search(r"\bdivision\s*([abcd])\b", q)
        if div_match:
            slots["division"] = div_match.group(1).upper()

    # Type
    if "lab" in q:
        slots["type"] = "lab"
    if "theory" in q:
        slots["type"] = "theory"

    # Subject
    for sub in ["dbms", "math", "se", "daa", "ecd"]:
        if re.search(rf"\b{sub}\b", q):
            slots["subject"] = sub.lower()

    return slots


# ================= CHAT ENDPOINT ================= #

@app.post("/chat")
async def chat(req: ChatRequest):

    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Empty query")

    query = req.query.strip()
    intent = detect_intent(query)

    # ================= BUS ================= #

    if intent == "bus":
        buses = retriever.find_bus()

        if not buses:
            return {"answer": "No bus schedule available.", "sources": []}

        bus = buses[0]
        return {
            "answer": bus["content"],
            "sources": [bus["doc_id"]]
        }

    # ================= EVENT ================= #

    if intent == "event":
        events = retriever.events

        if not events:
            return {"answer": "No events available.", "sources": []}

        q = query.lower()

        # Next event
        if "next" in q:
            today = datetime.today().strftime("%Y-%m-%d")

            upcoming = [
                e for e in events
                if e.get("date") and e["date"] >= today
            ]

            if not upcoming:
                return {"answer": "No upcoming events found.", "sources": []}

            upcoming.sort(key=lambda x: x["date"])
            e = upcoming[0]

            return {
                "answer": e["content"],
                "sources": [e["doc_id"]]
            }

        # Smart keyword match
        query_words = q.split()

        for e in events:
            title = e["title"].lower()

            if title == q:
                return {
                    "answer": e["content"],
                    "sources": [e["doc_id"]]
                }

            if any(word in title for word in query_words):
                return {
                    "answer": e["content"],
                    "sources": [e["doc_id"]]
                }

        return {"answer": "No matching event found.", "sources": []}

    # ================= GENERAL (AI) ================= #

    if intent == "general":
        answer = gemini_reply(query)
        return {
            "answer": answer,
            "sources": [],
            "ai": True
        }

    # ================= TIMETABLE ================= #

    slots = extract_slots(query)

    if slots["type"] == "lab" and not slots["year"]:
        return {
            "answer": "Please specify your year (FY / SY / TY / LY).",
            "sources": []
        }

    if slots["type"] == "lab" and not (slots["division"] or slots["section"]):
        return {
            "answer": "Please specify your division or section (e.g., B, C2, A4).",
            "sources": []
        }

    results = retriever.find_timetable(slots)

    if not results:
        answer = gemini_reply(query)
        return {
            "answer": answer,
            "sources": [],
            "ai": True
        }

    if len(results) > 1:
        return {
            "answer": "Multiple results found. Please specify more clearly.",
            "sources": []
        }

    row = results[0]

    answer = (
        f"{row['subject']} {row['type']} for {row['year']} "
        f"{row['branch']} Division {row['division']} "
        f"Section {row['section']} on {row['day']} "
        f"{row['time']} in {row['room']}."
    )

    return {
        "answer": answer,
        "sources": [row["doc_id"]]
    }


# ================= RUN ================= #

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
