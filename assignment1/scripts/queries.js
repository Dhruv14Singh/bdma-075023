// MongoDB shell queries for Assignment 1. Run after loading data/clean/*.json.
// Reporting date for status examples: 2025-12-31 (inclusive).
const AS_OF = ISODate("2025-12-31T00:00:00Z");

print("Q01 - Basic filter, projection, sort: open loans due before the reporting date");
db.loans.find(
  { return_date: null, due_date: { $lt: "2025-12-31" } },
  { _id: 0, loan_id: 1, member_id: 1, book_id: 1, due_date: 1 }
).sort({ due_date: 1, loan_id: 1 }).forEach(printjson);

print("Q02 - Count loans by membership type (relationship-aware $lookup)");
db.loans.aggregate([
  { $lookup: { from: "members", localField: "member_id", foreignField: "member_id", as: "member" } },
  { $unwind: "$member" },
  { $group: { _id: "$member.membership_type", loan_count: { $sum: 1 } } },
  { $sort: { loan_count: -1, _id: 1 } }
]).forEach(printjson);

print("Q03 - Loan status counts as of 2025-12-31");
db.loans.aggregate([
  { $set: { status: {
    $cond: [
      { $ne: ["$return_date", null] },
      { $cond: [{ $gt: ["$return_date", "$due_date"] }, "returned_late", "returned_on_time"] },
      { $cond: [{ $lt: ["$due_date", "2025-12-31"] }, "open_overdue", "open_not_yet_due"] }
    ]
  } } },
  { $group: { _id: "$status", loan_count: { $sum: 1 } } },
  { $sort: { _id: 1 } }
]).forEach(printjson);

print("Q04 - Most borrowed books by genre, using multi-stage aggregation");
db.loans.aggregate([
  { $lookup: { from: "books", localField: "book_id", foreignField: "book_id", as: "book" } },
  { $unwind: "$book" },
  { $group: { _id: { genre: "$book.genre", book_id: "$book.book_id", title: "$book.title" }, loan_count: { $sum: 1 } } },
  { $sort: { loan_count: -1, "_id.title": 1 } },
  { $limit: 10 },
  { $project: { _id: 0, genre: "$_id.genre", book_id: "$_id.book_id", title: "$_id.title", loan_count: 1 } }
]).forEach(printjson);

print("Q05 - Example loan documents with member and book details");
db.loans.aggregate([
  { $match: { loan_id: { $in: ["L0001", "L0002", "L0003"] } } },
  { $lookup: { from: "members", localField: "member_id", foreignField: "member_id", as: "member" } },
  { $unwind: "$member" },
  { $lookup: { from: "books", localField: "book_id", foreignField: "book_id", as: "book" } },
  { $unwind: "$book" },
  { $project: { _id: 0, loan_id: 1, checkout_date: 1, due_date: 1, return_date: 1,
    member_name: "$member.name", membership_type: "$member.membership_type",
    book_title: "$book.title", genre: "$book.genre" } },
  { $sort: { loan_id: 1 } }
]).forEach(printjson);

print("Q06 - Reconciliation counts and referential-integrity checks");
printjson({
  members: db.members.countDocuments(),
  books: db.books.countDocuments(),
  loans: db.loans.countDocuments(),
  duplicate_loan_id_groups: db.loans.aggregate([
    { $group: { _id: "$loan_id", n: { $sum: 1 } } },
    { $match: { n: { $gt: 1 } } }, { $count: "count" }
  ]).toArray(),
  orphan_member_references: db.loans.aggregate([
    { $lookup: { from: "members", localField: "member_id", foreignField: "member_id", as: "m" } },
    { $match: { m: { $size: 0 } } }, { $count: "count" }
  ]).toArray(),
  orphan_book_references: db.loans.aggregate([
    { $lookup: { from: "books", localField: "book_id", foreignField: "book_id", as: "b" } },
    { $match: { b: { $size: 0 } } }, { $count: "count" }
  ]).toArray()
});
