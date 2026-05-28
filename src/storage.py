from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


FIELDNAMES = [
    "order_id",
    "created_at",
    "raw_text",
    "summary",
    "category_id",
    "category",
    "urgency",
    "urgency_score",
    "team",
    "location",
    "reporter",
    "contact",
    "status",
    "matched_keywords",
    "missing_fields",
    "risk_note",
    "suggestion",
    "follow_up",
    "feishu_text",
]


def append_order(path: str | Path, order: dict[str, object]) -> None:
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    exists = csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        if not exists:
            writer.writeheader()
        writer.writerow({field: order.get(field, "") for field in FIELDNAMES})


def load_orders(path: str | Path) -> list[dict[str, str]]:
    csv_path = Path(path)
    if not csv_path.exists():
        return []
    with csv_path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_orders(path: str | Path, rows: Iterable[dict[str, object]]) -> None:
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in FIELDNAMES})


def load_raw_tickets(path: str | Path) -> list[dict[str, str]]:
    csv_path = Path(path)
    with csv_path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))

