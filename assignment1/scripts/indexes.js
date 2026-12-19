// Constraints and common lookup paths for the library-loans model.
db.members.createIndex({ member_id: 1 }, { unique: true });
db.books.createIndex({ book_id: 1 }, { unique: true });
db.loans.createIndex({ loan_id: 1 }, { unique: true });
db.loans.createIndex({ member_id: 1, checkout_date: -1 });
db.loans.createIndex({ book_id: 1, checkout_date: -1 });
