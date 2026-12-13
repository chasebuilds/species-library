# Kentucky butterfly and moth flight calendar

Open [the calendar](index.html) locally and filter by county and month. [observations.csv](observations.csv) has one row per county, month and GBIF species key. Counts measure records of adults, including resting individuals. The calendar covers January through December 2025.

This edition includes 6,640 observations of 604 species across 117 Kentucky counties. The GBIF query returned 6,867 records. The importer requires a county assignment, a month and a species identification. Observer effort varies between seasons and counties.

The source is iNaturalist contributors, **iNaturalist Research-grade Observations**, via GBIF. Only aggregate counts and dataset links are included. [Source dataset](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7) · [GBIF query](https://api.gbif.org/v1/occurrence/search?taxonKey=797&gadmGid=USA.18_1&year=2025&basisOfRecord=HUMAN_OBSERVATION&occurrenceStatus=PRESENT&lifeStage=Adult&limit=0)

Run `python build_calendar.py` from this directory to refresh the CSV files and offline page. Counts can change when contributors add or revise records.
