import csv
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.retriever import Retriever


router = APIRouter(prefix="/admin", tags=["Admin"])

BASE_DIR = Path(__file__).resolve().parent
TIMETABLE_FILE = BASE_DIR / "data" / "timetables.csv"
EVENTS_FILE = BASE_DIR / "data" / "events.csv"
BUS_FILE = BASE_DIR / "data" / "bus_schedule.csv"

TIMETABLE_HEADERS = [
    "doc_id",
    "title",
    "branch",
    "year",
    "division",
    "section",
    "subject",
    "type",
    "day",
    "time",
    "room",
    "content",
    "last_updated",
]
EVENT_HEADERS = [
    "doc_id",
    "title",
    "organized_by",
    "branches",
    "years",
    "date",
    "time",
    "description",
    "content",
    "last_updated",
]


def ensure_csv(path: Path, headers: list[str]) -> None:
    if path.exists():
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(headers)


def rebuild_index():
    try:
        retriever = Retriever()
        retriever.build_index_from_csvs([TIMETABLE_FILE, EVENTS_FILE, BUS_FILE])
    except Exception as exc:  # pragma: no cover - defensive path for optional legacy backend
        print("Index rebuild failed:", exc)


@router.post("/add-timetable")
def add_timetable(data: dict):
    try:
        ensure_csv(TIMETABLE_FILE, TIMETABLE_HEADERS)
        doc_id = f"t_{uuid.uuid4().hex[:6]}"
        now = datetime.now().strftime("%Y-%m-%d")
        content = (
            f"{data['subject']} {data['type']} for {data['year']} {data['branch']} "
            f"Division {data['division']} Section {data['section']} on {data['day']} "
            f"{data['time']} in {data['room']}"
        )
        row = {
            "doc_id": doc_id,
            "title": f"{data['subject']} {data['type']}",
            "branch": data["branch"],
            "year": data["year"],
            "division": data["division"],
            "section": data["section"],
            "subject": data["subject"],
            "type": data["type"],
            "day": data["day"],
            "time": data["time"],
            "room": data["room"],
            "content": content,
            "last_updated": now,
        }
        with TIMETABLE_FILE.open("a", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=TIMETABLE_HEADERS).writerow(row)
        rebuild_index()
        return {"status": "success", "message": "Timetable entry added successfully"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to add timetable: {exc}") from exc


@router.post("/add-event")
def add_event(data: dict):
    try:
        ensure_csv(EVENTS_FILE, EVENT_HEADERS)
        doc_id = f"e_{uuid.uuid4().hex[:6]}"
        now = datetime.now().strftime("%Y-%m-%d")
        title = data.get("title") or data.get("eventName")
        organized_by = data.get("organized_by") or data.get("organizedBy")
        branches = ",".join(data.get("branches", [])) or "ALL"
        years = ",".join(data.get("years", [])) or "ALL"
        date = data.get("date")
        time = data.get("time")
        description = data.get("description", "")
        row = {
            "doc_id": doc_id,
            "title": title,
            "organized_by": organized_by,
            "branches": branches,
            "years": years,
            "date": date,
            "time": time,
            "description": description,
            "content": f"{title} organised by {organized_by} for {years} students of {branches} on {date} at {time}. {description}",
            "last_updated": now,
        }
        with EVENTS_FILE.open("a", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=EVENT_HEADERS).writerow(row)
        rebuild_index()
        return {"status": "success", "message": "Event added successfully"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to add event: {exc}") from exc
