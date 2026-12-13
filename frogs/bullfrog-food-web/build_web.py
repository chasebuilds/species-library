"""Export cited feeding interactions indexed by GloBI for the American bullfrog."""
import csv
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FIELDS = ["source_taxon_name", "interaction_type", "target_taxon_name", "study_citation",
          "study_url", "study_source_citation"]


def main():
    species = json.loads((ROOT.parent / "data/species.json").read_text(encoding="utf8"))["species"]
    frog = next(r for r in species if r["id"] == "Lithobates_catesbeianus")
    names = {frog["scientificName"], *frog["synonyms"]}
    edges = set()
    for role in ("sourceTaxon", "targetTaxon"):
        offset = 0
        while True:
            args = {role: frog["scientificName"], "interactionType": "eats", "includeObservations": "true",
                    "fields": ",".join(FIELDS), "limit": 256, "offset": offset}
            request = Request("https://api.globalbioticinteractions.org/interaction?" + urlencode(args),
                              headers={"User-Agent": "SpeciesLibrary/1.0 (https://github.com/chasebuilds/species-library)"})
            with urlopen(request, timeout=90) as response:
                page = json.load(response)
            if page["columns"] != FIELDS:
                raise ValueError("Unexpected GloBI fields")
            for source, relation, target, cite, url, dataset in page["data"]:
                if ((source if role == "sourceTaxon" else target) not in names or not source or not target
                        or relation not in {"eats", "preysOn"} or not (cite or url) or not dataset):
                    continue
                edges.add((source, relation, target, cite or "", url or "", dataset))
            if len(page["data"]) < 256:
                break
            offset += len(page["data"])
    if not edges:
        raise ValueError("No cited feeding interactions")
    out = ROOT / "interactions.csv"
    temp = out.with_suffix(".tmp")
    with temp.open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["consumer", "relationship", "food", "study", "study_url", "source_dataset_citation"])
        writer.writerows(sorted(edges))
    temp.replace(out)
    print(f"{len(edges)} distinct cited rows")


if __name__ == "__main__":
    main()
