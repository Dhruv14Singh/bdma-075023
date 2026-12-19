# Load the cleaned JSON into MongoDB

From the `assignment1-library-loans` folder, after starting a local MongoDB server:

```sh
mongoimport --uri "mongodb://127.0.0.1:27017" --db library_loans --collection members --drop --jsonArray --file data/clean/members.json
mongoimport --uri "mongodb://127.0.0.1:27017" --db library_loans --collection books --drop --jsonArray --file data/clean/books.json
mongoimport --uri "mongodb://127.0.0.1:27017" --db library_loans --collection loans --drop --jsonArray --file data/clean/loans.json
mongosh "mongodb://127.0.0.1:27017/library_loans" --file scripts/indexes.js
mongosh "mongodb://127.0.0.1:27017/library_loans" --file scripts/queries.js
```

These commands target a local MongoDB server. If using Atlas, replace the URI locally with your own connection string; do not commit it to the repository. `mongoimport` is included with MongoDB Database Tools.
