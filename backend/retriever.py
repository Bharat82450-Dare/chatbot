import csv
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
TIMETABLE_FILE = BASE_DIR / "data" / "timetables.csv"
EVENT_FILE = BASE_DIR / "data" / "events.csv"
BUS_FILE = BASE_DIR / "data" / "bus_schedule.csv"


class Retriever:
    def __init__(self):
        self.index = None
        self.docs = []
        self.timetables = []
        self.events = []
        self.buses = []
        self.reload()

    def reload(self):
        self.timetables = self._load_csv(TIMETABLE_FILE)
        self.events = self._load_csv(EVENT_FILE)
        self.buses = self._load_csv(BUS_FILE)
        self.docs = self.timetables + self.events + self.buses
        self.index = {"doc_count": len(self.docs)}
        return self.docs

    def _load_csv(self, path: Path):
        if not path.exists():
            return []
        with path.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def build_index_from_csvs(self, paths):
        docs = []
        for raw_path in paths:
            path = Path(raw_path)
            if not path.is_absolute():
                path = BASE_DIR.parent / raw_path
            docs.extend(self._load_csv(path))
        self.docs = docs
        self.index = {"doc_count": len(docs), "rebuilt_at": datetime.now().isoformat(timespec="seconds")}
        return self.index

    def find_timetable(self, query_slots):
        results = []
        for row in self.timetables:
            matched = True
            for key, value in query_slots.items():
                if value and row.get(key, "").lower() != value.lower():
                    matched = False
                    break
            if matched:
                results.append(row)
        return results

    def find_next_event(self):
        today = datetime.now().date()
        future_events = []
        for row in self.events:
            try:
                event_date = datetime.strptime(row["date"], "%Y-%m-%d").date()
            except (KeyError, ValueError):
                continue
            if event_date >= today:
                future_events.append((event_date, row))

        if not future_events:
            return None
        future_events.sort(key=lambda item: item[0])
        return future_events[0][1]

    def find_event_by_title(self, query):
        normalized = query.lower().strip()
        for row in self.events:
            title = row.get("title", "").lower()
            if title == normalized or normalized in title:
                return row
        return None

    def find_bus(self):
        return self.buses
