# Load and run the Assignment 2 data

The source CSV is included at `data/raw/SeoulBikeData.csv` under the UCI dataset's CC BY 4.0 licence with attribution in the README. To regenerate the normalized JSON array, run from this folder:

```sh
python3 scripts/prepare_data.py
```

With MongoDB running locally, import and query:

```sh
mongoimport --uri "mongodb://127.0.0.1:27017" --db seoul_bike --collection hourly_rentals --drop --jsonArray --file data/clean/hourly_rentals.json
mongosh "mongodb://127.0.0.1:27017/seoul_bike" --file scripts/indexes.js
mongosh "mongodb://127.0.0.1:27017/seoul_bike" --file scripts/queries.js
```

If using Atlas, replace the local URI on your own machine. Do not commit a connection string.
