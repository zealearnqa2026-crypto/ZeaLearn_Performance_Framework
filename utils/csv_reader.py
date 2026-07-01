import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load_users_10():
    with open(ROOT / "data" / "users_10.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_course_mapping_10():
    with open(ROOT / "data" / "course_mapping_10.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    rows.sort(key=lambda row: (row["username"], int(row["course_order"])))

    mapping = defaultdict(list)
    for row in rows:
        mapping[row["username"]].append(row["course_name"])

    return dict(mapping)
