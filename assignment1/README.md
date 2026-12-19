# MongoDB Basics & Data Preparation

**Student:** Dhruv Singh  
**Roll number:** 075023  
**Course:** Big Data Management & Analytics (BDMA)  
**Assignment:** 1 — MongoDB Basics & Data Preparation

> **Dataset notice:** Every member, book and loan record in this submission is synthetic. The dataset was generated for this assignment and does not describe a real library or real people.

## 1. Domain and what a document represents

This example models a small library's circulation activity. One document in `loans` represents one checkout of one book by one member. There are three collections: `members`, `books` and `loans`. A deterministic generator creates 12 members, 15 books and 60 valid loan events over 2025. It also introduces six documented data quality issue rows into the raw loan file so the validation and cleaning steps are observable. The generator uses the fixed seed `75023` and the reporting date `2025-12-31`.

## 2. How to reproduce the data

From this folder, run:

```sh
python3 scripts/prepare_data.py
```

The script writes raw inputs under `data/raw/`, cleaned import-ready JSON arrays under `data/clean/`, and a generated audit summary at `data/clean/audit.json`. It uses only Python's standard library. The cleaned files are the reproducible dataset; the raw files preserve the synthetic issues before cleaning.

MongoDB import and execution steps are in [`scripts/load_data.md`](scripts/load_data.md). That file uses a local MongoDB server and contains no credentials. The queries are in [`scripts/queries.js`](scripts/queries.js); recommended indexes are in [`scripts/indexes.js`](scripts/indexes.js).

## 3. Entities and relationships

| Entity | Identifier | Relationship |
|---|---|---|
| Member | `member_id` | One member can have many loans |
| Book | `book_id` | One book can appear in many loans over time |
| Loan | `loan_id` | Each loan references exactly one member and one book |

```mermaid
erDiagram
    MEMBERS ||--o{ LOANS : borrows
    BOOKS ||--o{ LOANS : appears_in
    MEMBERS {
      string member_id PK
      string name
      string joined_on
      string membership_type
      boolean active
    }
    BOOKS {
      string book_id PK
      string title
      string author
      string genre
      int publication_year
      int replacement_cost_inr
    }
    LOANS {
      string loan_id PK
      string member_id FK
      string book_id FK
      string checkout_date
      string due_date
      string return_date
    }
```

Standalone relationship diagram: [`data_model.svg`](data_model.svg).

Member and book details are referenced from `loans` rather than copied into each loan. Members and books are reused across many checkouts, so references avoid repeating names, author/title, or membership fields and allow one catalogue correction to apply to every query. The transaction dates belong to the loan event and stay in the loan document. No member or book is embedded in the loan.

### Illustrative documents

```json
{
  "member_id": "M002",
  "name": "Diya Shah",
  "joined_on": "2024-02-03",
  "membership_type": "student",
  "active": true
}
```

```json
{
  "book_id": "B015",
  "title": "The Gene",
  "author": "Siddhartha Mukherjee",
  "genre": "Science",
  "publication_year": 2016,
  "replacement_cost_inr": 699
}
```

```json
{
  "loan_id": "L0002",
  "member_id": "M002",
  "book_id": "B015",
  "checkout_date": "2025-09-05",
  "due_date": "2025-09-12",
  "return_date": "2025-09-13"
}
```

The full field meanings, BSON types, units/allowed values and missing-value rules are in [`data_dictionary.csv`](data_dictionary.csv). All dates are ISO `YYYY-MM-DD` strings so they can be inspected in JSON and compared lexicographically; the date fields are consistently formatted.

## 4. Cleaning and validation

The generator starts with 12 member rows, 15 book rows and 66 raw loan rows. The reproducible cleaning log is [`cleaning_log.md`](cleaning_log.md). In summary:

- One repeated `loan_id` is deduplicated, keeping the first row.
- A loan with an unmatched member ID, one with an unmatched book ID, one with an inconsistent date type, one with an invalid date string, and one with a due date before checkout are excluded. No replacement entities or dates are invented.
- Two book genre labels with extra whitespace or inconsistent case are normalized; the source labels remain visible in `data/raw/books.json`.
- Null `return_date` is allowed and retained for an open loan. No valid overdue or late-return record is removed.
- The post-clean checks report zero duplicate loan IDs and zero unmatched member or book references.

| Collection | Raw rows | Clean rows |
|---|---:|---:|
| Members | 12 | 12 |
| Books | 15 | 15 |
| Loans | 66 | 60 |

These numbers and the issue counts are generated in `data/clean/audit.json` when the preparation script runs.

## 5. MongoDB basics and query results

The runnable script [`scripts/queries.js`](scripts/queries.js) demonstrates:

- **Q01:** filter open overdue loans, project selected fields, and sort by due date.
- **Q02:** use `$lookup`, `$unwind`, `$group` and `$sort` to count loans by member type.
- **Q03:** classify and count returned-on-time, returned-late, overdue-open and not-yet-due-open loans at the fixed reporting date.
- **Q04:** join loans to books, group by book, sort and limit the most borrowed titles.
- **Q05:** join loan documents to both members and books and project readable details.
- **Q06:** reconcile collection totals and count duplicate keys and broken references.

The outcomes below were captured by running `scripts/queries.js` in MongoDB after importing the cleaned JSON files. Full console output is in [`data/clean/mongosh_results.txt`](data/clean/mongosh_results.txt). The temporary review database was removed after capturing the output; the import and query steps are documented for reproduction.

| Query | Reference result |
|---|---|
| Q01 open overdue loans as of 2025-12-31 | 11 loans. First sorted row: `L0055`, `M012`, `B007`, due `2025-01-29`; `return_date` is null. |
| Q02 loans by membership type | student: 29; community: 19; faculty: 12. Total: 60. |
| Q03 loan status | returned late: 26; returned on time: 22; open overdue: 11; open not yet due: 1. Total: 60. |
| Q04 most borrowed books | The Gene: 8; Pride and Prejudice: 6; The Blue Umbrella: 6; Ikigai: 5; The Guide: 5; The Martian: 5; The Discovery of India: 4; Wings of Fire: 4; A Brief History of Time: 3; Cosmos: 3. |
| Q05 joined sample | `L0001`: Tara Bose (student), Wings of Fire (Biography); `L0002`: Diya Shah (student), The Gene (Science); `L0003`: Diya Shah (student), The Martian (Science Fiction). |
| Q06 cleaned counts and reference checks | 12 members; 15 books; 60 loans; 0 duplicate loan IDs; 0 orphan member references; 0 orphan book references. |

Q03 separates current open loans from returned loans. For open loans, `due_date < 2025-12-31` is classified as overdue; a due date equal to the reporting date remains not yet overdue for that day. For returned loans, a return date later than the due date is classified as late. The reported counts sum to all 60 cleaned loans.

## 6. Limitations

This is a small artificial dataset generated by simple rules. It is suitable for demonstrating a document model, cleaning checks and MongoDB query patterns; it cannot establish real patron preferences, real library operations, or causal relationships. Its sample names and book list are illustrative, the reporting date is fixed for repeatability, and the synthetic return patterns should not be treated as empirical rates.

## 7. AI assistance disclosure

AI assistance was used to plan the schema, generate the synthetic data-preparation and MongoDB query scripts, and draft the documentation. The student should review each file, run the import and queries in their MongoDB environment, and be ready to explain the model, cleaning rules and query stages.
