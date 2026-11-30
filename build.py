"""Build one animal's species library: checklist from GBIF, names and IDs from Wikidata.

    python build.py frogs            # uses cached raw downloads if present
    python build.py frogs --refresh  # download again
"""
import csv
import json
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
UA = "species-library-builder/0.1 (personal research script)"
GBIF_BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"

# animal folder -> (GBIF backbone key of the group, display name)
ANIMALS = {
    "frogs": (952, "Frogs and toads (order Anura)"),
}

# Wikidata properties pulled for every species
WD_IDS = {
    "P3151": "inaturalist",
    "P627": "iucn",
    "P5036": "amphibiaweb",
    "P685": "ncbi",
    "P830": "eol",
}
IUCN_STATUS = {  # Wikidata item -> IUCN code
    "Q211005": "LC", "Q719675": "NT", "Q278113": "VU", "Q11394": "EN", "Q219127": "CR",
    "Q239509": "EW", "Q237350": "EX", "Q3245245": "DD", "Q55424707": "NE",
}
GBIF_THREAT = {
    "LEAST_CONCERN": "LC", "NEAR_THREATENED": "NT", "VULNERABLE": "VU", "ENDANGERED": "EN",
    "CRITICALLY_ENDANGERED": "CR", "EXTINCT_IN_THE_WILD": "EW", "EXTINCT": "EX",
    "DATA_DEFICIENT": "DD", "NOT_EVALUATED": "NE",
}


def get_json(url, data=None):
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # rate limits and timeouts: back off and retry
            if attempt == 5:
                raise
            print(f"  retry {attempt + 1}: {e}")
            time.sleep(5 * (attempt + 1))


def fetch_gbif(taxon_key, out):
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({
            "datasetKey": GBIF_BACKBONE, "higherTaxonKey": taxon_key, "rank": "SPECIES",
            "status": "ACCEPTED", "limit": 1000, "offset": offset,
        })
        d = get_json(f"https://api.gbif.org/v1/species/search?{q}")
        for r in d["results"]:
            r.pop("descriptions", None)  # long free text, not needed
            rows.append(r)
        print(f"  gbif {len(rows)}/{d['count']}")
        if d["endOfRecords"]:
            break
        offset += 1000
    out.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def fetch_synonyms(keys, out):
    """Old names for each species. Wikidata often keeps the main item under an old name."""
    def one(k):
        d = get_json(f"https://api.gbif.org/v1/species/{k}/synonyms?limit=200")
        return k, [{"key": s["key"], "name": s.get("canonicalName")} for s in d["results"] if s.get("canonicalName")]

    result = {}
    with ThreadPoolExecutor(8) as pool:
        for i, (k, syn) in enumerate(pool.map(one, keys), 1):
            result[str(k)] = syn
            if i % 1000 == 0:
                print(f"  synonyms {i}/{len(keys)}")
    out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


def fetch_wikidata(match_prop, values, items, batch=250):
    """Fill `items` (qid -> record) with every Wikidata item whose match_prop is one of `values`."""
    opt = "\n".join(f"OPTIONAL {{ ?item wdt:{p} ?{n} . }}" for p, n in WD_IDS.items())
    for i in range(0, len(values), batch):
        vals = " ".join(json.dumps(v) for v in values[i:i + batch])
        query = f"""
        SELECT ?item ?gbif ?name ?links ?lang ?label {' '.join('?' + n for n in WD_IDS.values())} ?status WHERE {{
          VALUES ?v {{ {vals} }}
          ?item wdt:{match_prop} ?v .
          OPTIONAL {{ ?item wdt:P846 ?gbif . }}
          OPTIONAL {{ ?item wdt:P225 ?name . }}
          OPTIONAL {{ ?item wikibase:sitelinks ?links . }}
          {opt}
          OPTIONAL {{ ?item wdt:P141 ?status . }}
          OPTIONAL {{ ?item rdfs:label ?label . BIND(LANG(?label) AS ?lang) }}
        }}"""
        d = get_json("https://query.wikidata.org/sparql",
                     data=urllib.parse.urlencode({"query": query, "format": "json"}).encode())
        for b in d["results"]["bindings"]:
            qid = b["item"]["value"].rsplit("/", 1)[-1]
            rec = items.setdefault(qid, {"qid": qid, "gbif": [], "names": [], "labels": {}, "links": 0})
            if "gbif" in b and b["gbif"]["value"] not in rec["gbif"]:
                rec["gbif"].append(b["gbif"]["value"])
            if "name" in b and b["name"]["value"] not in rec["names"]:
                rec["names"].append(b["name"]["value"])
            if "links" in b:
                rec["links"] = int(b["links"]["value"])
            for n in WD_IDS.values():
                if n in b:
                    rec[n] = b[n]["value"]
            if "status" in b:
                rec["status"] = b["status"]["value"].rsplit("/", 1)[-1]
            if "label" in b:
                rec["labels"][b["lang"]["value"]] = b["label"]["value"]
        print(f"  wikidata {match_prop} {min(i + batch, len(values))}/{len(values)} ({len(items)} items)")
        time.sleep(1.5)


def slug(s):
    return s.strip().replace(" ", "_")


def build(animal, refresh=False):
    taxon_key, title = ANIMALS[animal]
    base = ROOT / animal
    raw, data = base / "raw", base / "data"
    raw.mkdir(parents=True, exist_ok=True)
    data.mkdir(exist_ok=True)

    gbif_file, syn_file, wd_file = raw / "gbif_species.json", raw / "gbif_synonyms.json", raw / "wikidata_items.json"
    if refresh or not gbif_file.exists():
        fetch_gbif(taxon_key, gbif_file)
    gbif = json.loads(gbif_file.read_text(encoding="utf-8"))
    # hybrids ("Bufo americanus x fowleri") and placeholder names ("Nidirana sp.") are not species
    gbif = [r for r in gbif if r.get("nameType") == "SCIENTIFIC" and len(r.get("canonicalName", "").split()) == 2]

    if refresh or not syn_file.exists():
        fetch_synonyms([r["key"] for r in gbif], syn_file)
    synonyms = json.loads(syn_file.read_text(encoding="utf-8"))

    # every GBIF key and name that points at an accepted species
    key_to_sp, name_to_sp = {}, defaultdict(set)
    for r in gbif:
        k = str(r["key"])
        key_to_sp[k] = k
        name_to_sp[r["canonicalName"]].add(k)
        for s in synonyms.get(k, []):
            key_to_sp[str(s["key"])] = k
            name_to_sp[s["name"]].add(k)
    # a synonym name shared by two species can't tell them apart, so skip it
    name_to_sp = {n: next(iter(ks)) for n, ks in name_to_sp.items() if len(ks) == 1}

    if refresh or not wd_file.exists():
        items = {}
        fetch_wikidata("P846", sorted(key_to_sp), items)
        fetch_wikidata("P225", sorted(name_to_sp), items)
        wd_file.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    items = json.loads(wd_file.read_text(encoding="utf-8"))

    # attach each Wikidata item to one species: by GBIF key first, else by name
    sp_items = defaultdict(list)
    for it in items.values():
        sp = next((key_to_sp[g] for g in it["gbif"] if g in key_to_sp), None) \
            or next((name_to_sp[n] for n in it["names"] if n in name_to_sp), None)
        if sp:
            sp_items[sp].append(it)

    species, fossils, name_rows, langs = [], [], [], Counter()
    for r in sorted(gbif, key=lambda r: (r.get("family") or "", r["canonicalName"])):
        sci, k = r["canonicalName"], str(r["key"])
        cands = sorted(sp_items.get(k, []), key=lambda it: (-it["links"], -len(it["labels"])))
        main = cands[0] if cands else {}
        # Wikidata bots copy the scientific name into many languages; keep only real common names.
        # The main item (most wiki pages) wins per language; other items fill gaps.
        sci_forms = {sci.lower()} | {s["name"].lower() for s in synonyms.get(k, [])}
        names = {}
        for it in cands:
            for lang, v in it["labels"].items():
                if lang not in names and v.strip().lower() not in sci_forms:
                    names[lang] = v
        gbif_en = next((v["vernacularName"] for v in r.get("vernacularNames", []) if v.get("language") == "eng"), None)
        if "en" not in names and gbif_en:
            names["en"] = gbif_en
        pick = lambda f: next((it[f] for it in cands if it.get(f)), None)
        status = IUCN_STATUS.get(pick("status")) or next(
            (GBIF_THREAT[t] for t in r.get("threatStatuses", []) if t in GBIF_THREAT), None)
        family, genus = r.get("family") or "Unknown", r.get("genus") or sci.split()[0]
        rec = {
            "id": slug(sci),
            "scientificName": sci,
            "authority": (r.get("authorship") or "").strip() or None,
            "en": names.get("en"),
            "taxonomy": {"order": r.get("order"), "family": family, "genus": genus},
            "iucnStatus": status,
            "extinctionStatus": "extinct" if status == "EX" else ("extinct in the wild" if status == "EW" else None),
            "ids": {"gbif": r["key"], "wikidata": main.get("qid"), **{n: pick(n) for n in WD_IDS.values()}},
            "synonyms": sorted({s["name"] for s in synonyms.get(k, [])} - {sci}),
            "names": dict(sorted(names.items())),
            "sticker": None,  # filled in once art exists: {"file": "stickers/<family>/<id>.webp", ...}
        }
        # GBIF marks fossil-only species extinct; recently extinct ones carry an IUCN EX status instead
        if r.get("extinct") and status != "EX":
            fossils.append(rec)
            continue
        species.append(rec)
        langs.update(names.keys())
        for lang, name in sorted(names.items()):
            name_rows.append({"id": rec["id"], "scientificName": sci, "lang": lang, "name": name})

    meta = {
        "animal": animal, "title": title, "built": date.today().isoformat(),
        "sources": {
            "checklist": f"GBIF Backbone Taxonomy, taxon {taxon_key} (https://www.gbif.org/species/{taxon_key})",
            "names_and_ids": "Wikidata (CC0), matched by GBIF ID (P846) and scientific name (P225), synonyms included",
        },
    }
    (data / "species.json").write_text(json.dumps({**meta, "count": len(species), "species": species},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    (data / "fossils.json").write_text(json.dumps({**meta, "count": len(fossils), "species": fossils},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")

    with open(data / "names.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "scientificName", "lang", "name"])
        w.writeheader()
        w.writerows(name_rows)

    with open(data / "checklist.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "scientificName", "en", "family", "genus", "iucnStatus", "gbif", "wikidata", "inaturalist", "nameLanguages"])
        for s in species:
            w.writerow([s["id"], s["scientificName"], s["en"] or "", s["taxonomy"]["family"], s["taxonomy"]["genus"],
                        s["iucnStatus"] or "", s["ids"]["gbif"], s["ids"]["wikidata"] or "",
                        s["ids"]["inaturalist"] or "", len(s["names"])])

    families = Counter(s["taxonomy"]["family"] for s in species)
    stats = {
        "species": len(species),
        "fossil_species_set_aside": len(fossils),
        "families": len(families),
        "genera": len({s["taxonomy"]["genus"] for s in species}),
        "with_wikidata": sum(1 for s in species if s["ids"]["wikidata"]),
        "with_english_name": sum(1 for s in species if s["en"]),
        "with_inaturalist_id": sum(1 for s in species if s["ids"]["inaturalist"]),
        "languages": len(langs),
        "top_languages": langs.most_common(20),
        "iucn": dict(Counter(s["iucnStatus"] or "none" for s in species).most_common()),
        "largest_families": dict(families.most_common(10)),
    }
    (data / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] not in ANIMALS:
        sys.exit(f"usage: python build.py <{'|'.join(ANIMALS)}> [--refresh]")
    build(args[0], refresh="--refresh" in sys.argv)
