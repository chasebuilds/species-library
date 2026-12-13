# Kentucky frog atlas

Open [index.html](index.html) locally, pick any Kentucky county and month, and expand a species for its scientific and multilingual names. The page works offline. Each sighting counts one distinct GBIF occurrence record. Multiple reports can describe the same animal. Month filters combine all years.

## Coverage and sources

The importer requests human observations of Anura (frogs and toads) classified as present in Kentucky by GBIF's GADM geography. County comes from GBIF's level-two geographic assignment, matched to the 120 Kentucky county names in the local kycounties project. Location uncertainty can affect county assignment. Records must have a matched Species Library GBIF species key, county, observation month, and year. Empty results indicate no matching records in this snapshot. Report frequency varies with observer effort.

[GBIF source query](https://api.gbif.org/v1/occurrence/search?taxonKey=952&gadmGid=USA.18_1&basisOfRecord=HUMAN_OBSERVATION&occurrenceStatus=PRESENT&limit=0) · [Species Library](../../README.md)

## Database and rebuild

The public [SQLite database](county_month.sqlite) contains only species, names, and aggregated county/month counts. It covers 7,631 records across 120 counties and 26 species. The offline page contains the same counts. Twenty records lacked a matching Species Library key.

Contributing GBIF datasets:

- [GBIF dataset 1](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
- [GBIF dataset 2](https://www.gbif.org/dataset/6ac3f774-d9fb-4796-b3e9-92bf6c81c084)
- [GBIF dataset 3](https://www.gbif.org/dataset/f11db245-3f9f-4fc6-a0cc-12b4124d081b)

Run `python build_atlas.py --refresh` in this directory to query GBIF and create a detailed local database. The builder caches a reduced snapshot locally for subsequent rebuilds.

```sql
SELECT scientific, common, observations, latest_year
FROM county_month JOIN species USING (gbif)
WHERE county = 'Pike' AND month = 4
ORDER BY observations DESC, scientific;
```
