"""Build the Kentucky frog atlas from GBIF and the local Species Library."""
import argparse
import csv
import gzip
import json
import sqlite3
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
QUERY = ("https://api.gbif.org/v1/occurrence/search?taxonKey=952&gadmGid=USA.18_1"
         "&basisOfRecord=HUMAN_OBSERVATION&occurrenceStatus=PRESENT")
SNAPSHOT = ROOT / "gbif.json.gz"


def download():
    records = []
    offset = 0
    while True:
        for attempt in range(4):
            try:
                with urlopen(f"{QUERY}&limit=300&offset={offset}", timeout=90) as response:
                    page = json.load(response)
                break
            except OSError:
                if attempt == 3:
                    raise
                sleep(2 ** attempt)
        for row in page["results"]:
            area = row.get("gadm", {})
            records.append(dict(key=row["key"], species=row.get("speciesKey"),
                                county=area.get("level2", {}).get("name"),
                                state=area.get("level1", {}).get("gid"),
                                month=row.get("month"), year=row.get("year"),
                                dataset=row.get("datasetKey"), license=row.get("license"),
                                credit=row.get("rightsHolder") or row.get("recordedBy"),
                                status=row.get("occurrenceStatus")))
        offset += len(page["results"])
        if page["endOfRecords"]:
            break
        if not page["results"]:
            raise ValueError("GBIF pagination stalled")
    if not records or len({r["key"] for r in records}) != page["count"] or offset != page["count"]:
        raise ValueError("GBIF result set changed while paging. Retry the refresh.")
    return dict(retrieved=datetime.now(timezone.utc).isoformat(), query=QUERY, records=records)


def build(snapshot, folder):
    library = json.loads((ROOT.parent / "data/species.json").read_text(encoding="utf8"))
    species = {int(s["ids"]["gbif"]): s for s in library["species"] if s["ids"].get("gbif")}
    with (ROOT / "counties.csv").open(encoding="utf8") as f:
        counties = {r["name"].casefold(): r["name"] for r in csv.DictReader(f)}
    db = sqlite3.connect(folder / "atlas.sqlite")
    db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE species(gbif INTEGER PRIMARY KEY, library_id TEXT UNIQUE, scientific TEXT, common TEXT);
        CREATE TABLE names(gbif INTEGER REFERENCES species, language TEXT, name TEXT, PRIMARY KEY(gbif,language));
        CREATE TABLE sightings(gbif_occurrence INTEGER PRIMARY KEY, gbif INTEGER REFERENCES species,
          county TEXT, month INTEGER, year INTEGER, dataset TEXT, license TEXT, credit TEXT);
        CREATE INDEX lookup ON sightings(county,month,gbif);
        CREATE VIEW county_month AS SELECT county, month, gbif, count(*) AS observations,
          max(year) AS latest_year FROM sightings GROUP BY county,month,gbif;
    """)
    used = {}
    skipped = Counter()
    for r in snapshot["records"]:
        county = counties.get((r["county"] or "").casefold())
        key = r["species"]
        if r["state"] != "USA.18_1" or not county:
            skipped["unresolved county"] += 1
        elif r["status"] not in {"DETECTED", "PRESENT"} or r["month"] not in range(1, 13) or not r["year"]:
            skipped["missing date or presence"] += 1
        elif key not in species:
            skipped["unmatched species"] += 1
        else:
            if key not in used:
                s = species[key]
                used[key] = [s["en"], s["scientificName"], s["names"]]
                db.execute("INSERT INTO species VALUES (?,?,?,?)", (key,s["id"],s["scientificName"],s["en"]))
                db.executemany("INSERT INTO names VALUES (?,?,?)", [(key,k,v) for k,v in s["names"].items()])
            db.execute("INSERT INTO sightings VALUES (?,?,?,?,?,?,?,?)",
                       (r["key"],key,county,r["month"],r["year"],r["dataset"],r["license"],r["credit"]))
    rows = db.execute("SELECT * FROM county_month ORDER BY county,month,gbif").fetchall()
    db.commit()
    db.close()
    if not rows:
        raise ValueError("No matched observations")
    payload = dict(counties=sorted(counties.values()), species=used, rows=rows, date=snapshot["retrieved"][:10])
    template = (ROOT / "template.html").read_text(encoding="utf8")
    (folder / "index.html").write_text(template.replace("__DATA__", json.dumps(payload).replace("<", "\\u003c")), encoding="utf8")
    print(f"{sum(r[3] for r in rows)} sightings, {len(used)} species, {len(set(r[0] for r in rows))} counties. Excluded: {dict(skipped)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        folder = Path(temp)
        if args.refresh or not SNAPSHOT.exists():
            data = download()
            with gzip.open(folder / SNAPSHOT.name, "wt", encoding="utf8") as f:
                json.dump(data, f)
        else:
            with gzip.open(SNAPSHOT, "rt", encoding="utf8") as f:
                data = json.load(f)
        build(data, folder)
        for artifact in folder.iterdir():
            artifact.replace(ROOT / artifact.name)
