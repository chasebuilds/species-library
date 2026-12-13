"""Build county/month counts of observed adult butterflies and moths."""
import calendar
import csv
import json
import tempfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
QUERY = ("https://api.gbif.org/v1/occurrence/search?taxonKey=797&gadmGid=USA.18_1"
         "&year=2025&basisOfRecord=HUMAN_OBSERVATION&occurrenceStatus=PRESENT&lifeStage=Adult")


def fetch():
    counts, datasets, seen = Counter(), Counter(), set()
    offset = 0
    while True:
        with urlopen(f"{QUERY}&limit=300&offset={offset}", timeout=90) as response:
            page = json.load(response)
        for r in page["results"]:
            if r["key"] in seen:
                raise ValueError("GBIF results changed during download. Run again.")
            seen.add(r["key"])
            county = r.get("gadm", {}).get("level2", {}).get("name")
            if (county and r.get("month") in range(1, 13) and r.get("speciesKey") and r.get("species")
                    and r.get("lifeStage", "").lower() == "adult" and r.get("year") == 2025):
                counts[county, r["month"], r["speciesKey"], r["species"]] += 1
                datasets[r["datasetKey"]] += 1
        offset += len(page["results"])
        if page["endOfRecords"]:
            break
    if offset != page["count"] or not counts:
        raise ValueError("Incomplete GBIF snapshot")
    return counts, datasets, offset


def main():
    counts, datasets, fetched = fetch()
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        with (folder / "observations.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.writer(f)
            writer.writerow(["county", "month", "species_key", "scientific_name", "observations"])
            writer.writerows([*key, value] for key, value in sorted(counts.items()))
        with (folder / "sources.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.writer(f)
            writer.writerow(["gbif_dataset", "observations"])
            writer.writerows((f"https://www.gbif.org/dataset/{k}", n) for k, n in sorted(datasets.items()))
        counties = sorted({k[0] for k in counts})
        data = {"counties": counties, "months": list(calendar.month_name)[1:],
                "rows": [[*k, n] for k,n in sorted(counts.items())]}
        template = (ROOT / "template.html").read_text(encoding="utf8")
        (folder / "index.html").write_text(template.replace("__DATA__", json.dumps(data).replace("<","\\u003c")), encoding="utf8")
        for path in folder.iterdir():
            path.replace(ROOT / path.name)
    print(f"{sum(counts.values())}/{fetched} sightings, {len(counties)} counties, {len({k[2] for k in counts})} species")


if __name__ == "__main__":
    main()
