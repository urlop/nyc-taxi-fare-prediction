"""One NY public holiday calendar for training, the API and the date field."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "app/map/holidays.json"
if __name__ == "__main__":
    import holidays

    dates = holidays.US(subdiv="NY", years=range(2000, 2051), observed=True)
    labels = {day.isoformat(): label.replace("; ", " / ")
              for day, label in sorted(dates.items()) if 2000 <= day.year <= 2050}
    FILE.write_text(json.dumps(labels, ensure_ascii=False, indent=2), encoding="utf-8")

CALENDAR = json.loads(FILE.read_text(encoding="utf-8"))
