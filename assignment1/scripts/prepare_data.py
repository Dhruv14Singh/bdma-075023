#!/usr/bin/env python3
"""Create and clean a deterministic synthetic library-loans dataset.

Usage from the assignment1-library-loans folder:
    python3 scripts/prepare_data.py
All records are fictional. The fixed seed makes outputs reproducible.
"""
from __future__ import annotations
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
AS_OF = date(2025, 12, 31)

members = [
    {"member_id": f"M{i:03d}", "name": name, "joined_on": joined, "membership_type": kind, "active": True}
    for i, (name, joined, kind) in enumerate([
        ("Aarav Mehta", "2024-01-12", "student"), ("Diya Shah", "2024-02-03", "student"),
        ("Kabir Nair", "2024-03-18", "faculty"), ("Mira Iyer", "2024-04-22", "community"),
        ("Arjun Rao", "2024-05-09", "student"), ("Anaya Das", "2024-06-14", "student"),
        ("Ishaan Sen", "2024-07-01", "faculty"), ("Sara Khan", "2024-08-11", "community"),
        ("Vihaan Patel", "2024-09-25", "student"), ("Tara Bose", "2024-10-05", "student"),
        ("Neil Kapoor", "2024-11-17", "faculty"), ("Riya Menon", "2024-12-02", "community"),
    ], start=1)
]

books = [
    {"book_id": f"B{i:03d}", "title": title, "author": author, "genre": genre, "publication_year": year, "replacement_cost_inr": cost}
    for i, (title, author, genre, year, cost) in enumerate([
        ("The Blue Umbrella", "Ruskin Bond", "Fiction", 1980, 299),
        ("The Guide", "R. K. Narayan", "Fiction", 1958, 399),
        ("Wings of Fire", "A. P. J. Abdul Kalam", "Biography", 1999, 450),
        ("The Discovery of India", "Jawaharlal Nehru", "History", 1946, 599),
        ("A Brief History of Time", "Stephen Hawking", "Science", 1988, 699),
        ("The Hobbit", "J. R. R. Tolkien", "Fantasy", 1937, 499),
        ("Pride and Prejudice", "Jane Austen", "Fiction", 1813, 349),
        ("The Alchemist", "Paulo Coelho", "Fiction", 1988, 399),
        ("Cosmos", "Carl Sagan", "Science", 1980, 549),
        ("The Martian", "Andy Weir", "  science fiction ", 2011, 499),
        ("Train to Pakistan", "Khushwant Singh", "History", 1956, 399),
        ("Ikigai", "Héctor García", "Self-help", 2016, 450),
        ("The White Tiger", "Aravind Adiga", "Fiction", 2008, 399),
        ("A Suitable Boy", "Vikram Seth", "Fiction", 1993, 799),
        ("The Gene", "Siddhartha Mukherjee", "Science", 2016, 699),
    ], start=1)
]

rng = random.Random(75023)
loans = []
start = date(2025, 1, 1)
for n in range(1, 61):
    checkout = start + timedelta(days=rng.randrange(0, 350))
    member = members[rng.randrange(len(members))]
    book = books[rng.randrange(len(books))]
    duration = rng.choice([7, 10, 14, 21, 28])
    due = checkout + timedelta(days=duration)
    # About one in five loans is left open so the status queries have examples.
    candidate_return = due + timedelta(days=rng.choice([0, 0, 1, 3, 8]))
    returned = candidate_return.isoformat() if candidate_return <= AS_OF and n % 5 != 0 else None
    loans.append({
        "loan_id": f"L{n:04d}", "member_id": member["member_id"], "book_id": book["book_id"],
        "checkout_date": checkout.isoformat(), "due_date": due.isoformat(), "return_date": returned,
    })

# Inject six documented quality issue rows so cleaning steps are reproducible.
loans.extend([
    dict(loans[0]),  # duplicate loan_id and identical record
    {"loan_id": "L9001", "member_id": "M999", "book_id": "B001", "checkout_date": "2025-10-01", "due_date": "2025-10-15", "return_date": "2025-10-12"},
    {"loan_id": "L9002", "member_id": "M001", "book_id": "B001", "checkout_date": "not-a-date", "due_date": "2025-10-15", "return_date": None},
    {"loan_id": "L9003", "member_id": "M001", "book_id": "B999", "checkout_date": "2025-10-01", "due_date": "2025-10-15", "return_date": "2025-10-12"},
    {"loan_id": "L9004", "member_id": "M001", "book_id": "B001", "checkout_date": 20251001, "due_date": "2025-10-15", "return_date": None},
    {"loan_id": "L9005", "member_id": "M001", "book_id": "B001", "checkout_date": "2025-10-20", "due_date": "2025-10-10", "return_date": None},
])


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

write_json(RAW / "members.json", members)
write_json(RAW / "books.json", books)
write_json(RAW / "loans.json", loans)

# Normalize labels and remove only records that fail the documented rules.
clean_members = members
clean_books = []
for source in books:
    item = dict(source)
    item["genre"] = " ".join(item["genre"].split()).title()
    clean_books.append(item)
member_ids = {x["member_id"] for x in clean_members}
book_ids = {x["book_id"] for x in clean_books}
seen = set()
clean_loans = []
removed = Counter()
for row in loans:
    key = row["loan_id"]
    if key in seen:
        removed["duplicate_loan_id"] += 1
        continue
    seen.add(key)
    if row["member_id"] not in member_ids:
        removed["unmatched_member_reference"] += 1
        continue
    if row["book_id"] not in book_ids:
        removed["unmatched_book_reference"] += 1
        continue
    if not all(isinstance(row.get(field), str) for field in ("checkout_date", "due_date")) or (row.get("return_date") is not None and not isinstance(row["return_date"], str)):
        removed["inconsistent_date_type"] += 1
        continue
    try:
        checkout = date.fromisoformat(row["checkout_date"])
        due = date.fromisoformat(row["due_date"])
        returned = date.fromisoformat(row["return_date"]) if row["return_date"] else None
    except (TypeError, ValueError):
        removed["invalid_date_format"] += 1
        continue
    if due < checkout or (returned and returned < checkout):
        removed["invalid_date_order"] += 1
        continue
    clean_loans.append(row)

write_json(CLEAN / "members.json", clean_members)
write_json(CLEAN / "books.json", clean_books)
write_json(CLEAN / "loans.json", clean_loans)

# Machine-readable audit counts are generated from the data above.
def type_violations(records, schema, nullable=()):
    nullable = set(nullable)
    return sum(1 for row in records for field, expected in schema.items()
               if not (field in nullable and row.get(field) is None)
               and type(row.get(field)) is not expected)


MEMBER_TYPES = {"member_id": str, "name": str, "joined_on": str, "membership_type": str, "active": bool}
BOOK_TYPES = {"book_id": str, "title": str, "author": str, "genre": str, "publication_year": int, "replacement_cost_inr": int}
LOAN_TYPES = {"loan_id": str, "member_id": str, "book_id": str, "checkout_date": str, "due_date": str, "return_date": str}


def date_format_violations(records):
    bad = 0
    for row in records:
        for field in ("checkout_date", "due_date", "return_date"):
            value = row.get(field)
            if value is None:
                continue
            if not isinstance(value, str):
                continue
            try:
                date.fromisoformat(value)
            except ValueError:
                bad += 1
    return bad


def missing_required(records, fields):
    return sum(1 for row in records for field in fields if field not in row or row[field] is None or row[field] == "")


def parsed_date_order_violations(records):
    violations = 0
    for row in records:
        try:
            checkout = date.fromisoformat(row["checkout_date"])
            due = date.fromisoformat(row["due_date"])
            returned = date.fromisoformat(row["return_date"]) if row.get("return_date") else None
        except (TypeError, ValueError):
            continue
        violations += int(due < checkout or (returned is not None and returned < checkout))
    return violations


def invalid_book_ranges(records):
    return sum(1 for row in records if not isinstance(row["publication_year"], int) or not 1400 <= row["publication_year"] <= 2025 or not isinstance(row["replacement_cost_inr"], int) or row["replacement_cost_inr"] <= 0)


audit = {
    "dataset": "Synthetic library circulation records",
    "synthetic": True,
    "seed": 75023,
    "as_of_date": AS_OF.isoformat(),
    "counts": {
        "members": {"raw": len(members), "clean": len(clean_members)},
        "books": {"raw": len(books), "clean": len(clean_books)},
        "loans": {"raw": len(loans), "clean": len(clean_loans)},
    },
    "loan_removals": dict(sorted(removed.items())),
    "validation_checks": {
        "raw": {
            "missing_required_values": missing_required(members, ["member_id", "name", "joined_on", "membership_type", "active"]) + missing_required(books, ["book_id", "title", "author", "genre", "publication_year", "replacement_cost_inr"]) + missing_required(loans, ["loan_id", "member_id", "book_id", "checkout_date", "due_date"]),
            "member_type_violations": type_violations(members, MEMBER_TYPES),
            "book_type_violations": type_violations(books, BOOK_TYPES),
            "loan_type_violations": type_violations(loans, LOAN_TYPES, nullable=("return_date",)),
            "date_format_violations": date_format_violations(loans),
            "invalid_book_numeric_ranges": invalid_book_ranges(books),
            "date_order_violations_among_parseable_rows": parsed_date_order_violations(loans),
        },
        "clean": {
            "missing_required_values": missing_required(clean_members, ["member_id", "name", "joined_on", "membership_type", "active"]) + missing_required(clean_books, ["book_id", "title", "author", "genre", "publication_year", "replacement_cost_inr"]) + missing_required(clean_loans, ["loan_id", "member_id", "book_id", "checkout_date", "due_date"]),
            "member_type_violations": type_violations(clean_members, MEMBER_TYPES),
            "book_type_violations": type_violations(clean_books, BOOK_TYPES),
            "loan_type_violations": type_violations(clean_loans, LOAN_TYPES, nullable=("return_date",)),
            "date_format_violations": date_format_violations(clean_loans),
            "invalid_book_numeric_ranges": invalid_book_ranges(clean_books),
            "date_order_violations": parsed_date_order_violations(clean_loans),
        },
    },
    "normalized_book_genres": sum(a["genre"] != b["genre"] for a, b in zip(books, clean_books)),
    "missing_return_dates_retained": sum(x["return_date"] is None for x in clean_loans),
    "clean_relationship_checks": {
        "loans_with_missing_member": sum(x["member_id"] not in member_ids for x in clean_loans),
        "loans_with_missing_book": sum(x["book_id"] not in book_ids for x in clean_loans),
        "duplicate_loan_ids": len(clean_loans) - len({x["loan_id"] for x in clean_loans}),
    },
}
write_json(CLEAN / "audit.json", audit)
print(json.dumps(audit, indent=2))
