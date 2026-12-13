"""Build one animal's species library: checklist from GBIF, names and IDs from Wikidata.

    python build.py frogs            # uses cached raw downloads if present
    python build.py frogs --refresh  # download again
"""
import csv
import json
import re
import traits
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).parent
UA = "species-library-builder/0.1 (personal research script)"
GBIF_BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"

# animal folder -> (GBIF backbone key of the group, display name)
ANIMALS = {
    "octopuses": (459, "Octopuses (order Octopoda)"),
    "frogs": (952, "Frogs and toads (order Anura)"),
    "birds": (212, "Birds (class Aves)"),
    "mammals": (359, "Mammals (class Mammalia)"),
    "sharks": (121, "Sharks, rays and skates (class Elasmobranchii)"),
    "turtles": (11418114, "Turtles, tortoises and terrapins (order Testudines)"),
    "lizards-snakes": (11592253, "Lizards and snakes (Squamata)"),
    "crocodilians": (11493978, "Crocodiles, alligators and gharials (Crocodylia)"),
    "salamanders": (953, "Salamanders and newts (order Caudata)"),
    "caecilians": (775, "Caecilians (order Gymnophiona)"),
}
MAX_FILE = 45_000_000  # keep every data file under 50 MB: past this, split by family
GBIF_DEEP_PAGING = 9_500
PLACEHOLDER_EPITHETS = {"spec", "sp", "indet", "hybrid", "unisexual"}  # "Ambystoma unisexual" is a hybrid complex
GONE = ("EX", "EW")
# a Latin name followed by its author and year: "Rana typhonia Latreille, 1801", "Agama hispida (Kaup, 1827)"
AUTHORSHIP = re.compile(r"^([A-Z][a-z]+(?: [a-z-]+){1,2}) \(?[A-Z].*\d{4}\)?$")

# Wikidata properties pulled for every species
WD_IDS = {
    "P3151": "inaturalist",
    "P627": "iucn",
    "P5036": "amphibiaweb",
    "P685": "ncbi",
    "P830": "eol",
}
IUCN_STATUS = {  # Wikidata item -> IUCN code
    "Q211005": "LC", "Q719675": "NT", "Q278113": "VU", "Q11394": "EN", "Q96377276": "EN", "Q219127": "CR",
    "Q239509": "EW", "Q237350": "EX", "Q3245245": "DD", "Q55424707": "NE", "Q3350324": "NE",
}
IUCN_IGNORED = {"Q158862"}  # "conservation dependent", a category the Red List retired
GBIF_THREAT = {
    "LEAST_CONCERN": "LC", "NEAR_THREATENED": "NT", "VULNERABLE": "VU", "ENDANGERED": "EN",
    "CRITICALLY_ENDANGERED": "CR", "EXTINCT_IN_THE_WILD": "EW", "EXTINCT": "EX",
    "DATA_DEFICIENT": "DD", "NOT_EVALUATED": "NE",
}


def get_json(url, data=None):
    for attempt in range(7):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception as e:  # rate limits and timeouts: back off (exponential, honour Retry-After) and retry
            if attempt == 6:
                raise
            wait = 5 * 2 ** attempt
            retry_after = getattr(getattr(e, "headers", None), "get", lambda *_: None)("Retry-After")
            if retry_after and retry_after.isdigit():
                wait = max(wait, int(retry_after))
            print(f"  retry {attempt + 1} in {wait}s: {e}")
            time.sleep(wait)


def gbif_search(**params):
    """(count, every result) of one GBIF backbone search. Only safe for searches under GBIF_DEEP_PAGING records."""
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"datasetKey": GBIF_BACKBONE, "limit": 500, "offset": offset, **params})
        d = get_json(f"https://api.gbif.org/v1/species/search?{q}")
        for r in d["results"]:
            r.pop("descriptions", None)  # long free text, not needed
        rows.extend(d["results"])
        if d["endOfRecords"] or not d["results"]:
            if len(rows) < d["count"]:  # never cache a search GBIF cut short
                raise RuntimeError(f"GBIF returned {len(rows)} of {d['count']} records for {params}")
            return d["count"], rows
        offset += 500
        time.sleep(0.3)


def fetch_gbif(taxon_key, out):
    """Every accepted species under a taxon. Each search is cached in raw/pages/ so an interrupted run resumes.

    GBIF's search stops answering once the offset passes 10,000 (birds, mammals and squamates all stalled
    there), so a big group is fetched one family at a time, then every genus whose family was not in
    that list (no family at all, or a family GBIF calls doubtful).
    """
    pages = out.parent / "pages"
    pages.mkdir(exist_ok=True)

    def cached(name, **params):
        f = pages / f"gbif_{name}.json"
        if not f.exists():
            f.write_text(json.dumps(gbif_search(**params)[1], ensure_ascii=False), encoding="utf-8")
        return json.loads(f.read_text(encoding="utf-8"))

    q = urllib.parse.urlencode({"datasetKey": GBIF_BACKBONE, "status": "ACCEPTED", "limit": 0,
                                "higherTaxonKey": taxon_key, "rank": "SPECIES"})
    total = get_json(f"https://api.gbif.org/v1/species/search?{q}")["count"]
    if total < GBIF_DEEP_PAGING:
        rows = cached("all", higherTaxonKey=taxon_key, rank="SPECIES", status="ACCEPTED")
    else:
        found = {}
        families = cached("families_any_status", higherTaxonKey=taxon_key, rank="FAMILY")
        for i, fam in enumerate(families, 1):
            found.update((r["key"], r) for r in cached(f"family_{fam['key']}", higherTaxonKey=fam["key"], rank="SPECIES", status="ACCEPTED"))
            if i % 50 == 0 or i == len(families):
                print(f"  gbif families {i}/{len(families)}: {len(found)}/{total} species", flush=True)
        family_keys = {fam["key"] for fam in families}
        for genus in cached("genera", higherTaxonKey=taxon_key, rank="GENUS", status="ACCEPTED"):
            if genus.get("familyKey") not in family_keys:
                found.update((r["key"], r) for r in cached(f"genus_{genus['key']}", higherTaxonKey=genus["key"], rank="SPECIES", status="ACCEPTED"))
        rows = list(found.values())
    print(f"  gbif {len(rows)}/{total}" + ("" if len(rows) >= total else " (the rest sit under no family or genus this search could reach)"), flush=True)
    out.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    for f in pages.glob("gbif_*.json"):
        f.unlink()


def fetch_synonyms(keys, out):
    """Old names for each species. Wikidata often keeps the main item under an old name."""
    def one(k):
        time.sleep(0.05)  # spread the requests out
        d = get_json(f"https://api.gbif.org/v1/species/{k}/synonyms?limit=200")
        return k, [{"key": s["key"], "name": s.get("canonicalName")} for s in d["results"] if s.get("canonicalName")]

    result = {}
    with ThreadPoolExecutor(6) as pool:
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


def most_used(names):
    """The name that appears most often, ignoring case; ties go to the one listed first. None for no names."""
    counts = Counter(n.strip().lower() for n in names)
    return max(names, key=lambda n: counts[n.strip().lower()]).strip() if names else None


def slug(s):
    return s.strip().replace(" ", "_")


def write_worms_crosswalk(raw, data, records, refresh):
    """Link exact GBIF backbone matches to the WoRMS checklist published through GBIF."""
    dataset = "2d59e5db-57ad-41ff-97d6-11f5fb264527"
    cache = raw / "worms_octopoda.json"
    if refresh or not cache.exists():
        url = f"https://api.gbif.org/v1/species/search?datasetKey={dataset}"
        orders = get_json(url + "&rank=ORDER&q=Octopoda")["results"]
        order = next(r for r in orders if r.get("canonicalName") == "Octopoda" and r.get("nubKey") == 459)
        rows = []
        while True:
            page = get_json(f"{url}&higherTaxonKey={order['key']}&rank=SPECIES&limit=500&offset={len(rows)}")
            rows.extend(page["results"])
            if page["endOfRecords"]:
                break
        cache.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf8")
    rows = json.loads(cache.read_text(encoding="utf8"))
    by_key = {r["key"]: r for r in rows}
    by_name = {r["scientificName"]: r["id"] for r in records}
    with (data / "worms_names.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["library_id", "worms_name", "worms_status", "aphia_id", "accepted_name", "accepted_aphia_id"])
        for r in sorted(rows, key=lambda row: row["key"]):
            accepted = by_key.get(r.get("acceptedKey", r["key"]), {})
            if accepted.get("taxonomicStatus") != "ACCEPTED":
                accepted = {}
            name = accepted.get("canonicalName", "")
            w.writerow([by_name.get(name) or by_name.get(r.get("canonicalName")) or "",
                        r.get("canonicalName"), r.get("taxonomicStatus"), r.get("taxonID","").split(":")[-1],
                        name, accepted.get("taxonID","").split(":")[-1]])


def write_records(data, name, meta, records):
    """data/<name>.json, or one file per family in data/<name>/ plus an index when it would pass MAX_FILE."""
    one = data / f"{name}.json"
    folder = data / name
    text = json.dumps({**meta, "count": len(records), "species": records}, ensure_ascii=False, indent=1)
    for f in folder.glob("*.json") if folder.exists() else []:
        f.unlink()
    if len(text.encode("utf-8")) <= MAX_FILE:
        one.write_text(text, encoding="utf-8")
        return
    folder.mkdir(exist_ok=True)
    by_family = defaultdict(list)
    for r in records:
        by_family[r["taxonomy"]["family"]].append(r)
    files = {}
    for fam, recs in sorted(by_family.items()):
        path = folder / f"{slug(fam)}.json"
        path.write_text(json.dumps({**meta, "family": fam, "count": len(recs), "species": recs},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        files[fam] = {"file": f"{name}/{path.name}", "count": len(recs)}
    one.write_text(json.dumps({**meta, "count": len(records), "split": True,
                               "note": f"too large for one file: one file per family in {name}/", "files": files},
                              ensure_ascii=False, indent=1), encoding="utf-8")


def write_names(data, rows, family_of):
    """data/names.csv, or one CSV per family in data/names/ (no top-level file) when it would pass MAX_FILE."""
    import io
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=["id", "scientificName", "lang", "name"])
    w.writeheader()
    w.writerows(rows)
    folder, one = data / "names", data / "names.csv"
    for f in folder.glob("*.csv") if folder.exists() else []:
        f.unlink()
    if len(buf.getvalue().encode("utf-8")) <= MAX_FILE:
        one.write_text(buf.getvalue(), encoding="utf-8", newline="")
        return
    if one.exists():
        one.unlink()
    folder.mkdir(exist_ok=True)
    by_family = defaultdict(list)
    for r in rows:
        by_family[family_of[r["id"]]].append(r)
    for fam, recs in sorted(by_family.items()):
        with open(folder / f"{slug(fam)}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["id", "scientificName", "lang", "name"])
            w.writeheader()
            w.writerows(recs)


def build(animal, refresh=False):
    taxon_key, title = ANIMALS[animal]
    base = ROOT / animal
    raw, data = base / "raw", base / "data"
    raw.mkdir(parents=True, exist_ok=True)
    data.mkdir(exist_ok=True)

    if refresh:
        for f in (raw / "pages").glob("gbif_*.json"):
            f.unlink()
    gbif_file, syn_file, wd_file = raw / "gbif_species.json", raw / "gbif_synonyms.json", raw / "wikidata_items.json"
    if refresh or not gbif_file.exists():
        fetch_gbif(taxon_key, gbif_file)
    gbif = json.loads(gbif_file.read_text(encoding="utf-8"))
    # hybrids ("Bufo americanus x fowleri") and placeholder names ("Nidirana sp.") are not species
    # GBIF also files "Bufo spec" style placeholders as accepted two-word names
    gbif = [r for r in gbif if r.get("nameType") == "SCIENTIFIC" and len(r.get("canonicalName", "").split()) == 2
            and r["canonicalName"].split()[1] not in PLACEHOLDER_EPITHETS]

    if refresh or not syn_file.exists():
        fetch_synonyms([r["key"] for r in gbif], syn_file)
    synonyms = json.loads(syn_file.read_text(encoding="utf-8"))

    # every GBIF key and name that points at an accepted species
    key_to_sp, old_names = {}, defaultdict(set)
    for r in gbif:
        k = str(r["key"])
        key_to_sp[k] = k
        for s in synonyms.get(k, []):
            key_to_sp[str(s["key"])] = k
            old_names[s["name"]].add(k)
    # an old name shared by two species can't tell them apart, so skip it; an accepted name always
    # means its own species, even when GBIF also lists it as an old name of another
    name_to_sp = {n: next(iter(ks)) for n, ks in old_names.items() if len(ks) == 1}
    name_to_sp.update({r["canonicalName"]: str(r["key"]) for r in gbif})
    genera = {n.split()[0].lower() for n in name_to_sp}
    epithets = {w.lower() for n in name_to_sp for w in n.split()[1:]}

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

    # Wikidata mass / length / colour for each species' main item, cached like the other downloads
    ranked = {k: sorted(v, key=lambda it: (-it["links"], -len(it["labels"]))) for k, v in sp_items.items()}
    wdt_file = raw / "wikidata_traits.json"
    if refresh or not wdt_file.exists():
        qids = sorted({c[0]["qid"] for c in ranked.values()})
        wdt_file.write_text(json.dumps(traits.fetch_wikidata_traits(qids, get_json)), encoding="utf-8")
    wd_traits = json.loads(wdt_file.read_text(encoding="utf-8"))

    # open trait datasets (AVONET, EltonTraits, AmphiBIO), matched by accepted name, then by unique old name
    tables = traits.LOADERS[animal]() if animal in traits.LOADERS else []

    def dataset_rec(sci, k):
        for table in tables:
            if sci in table:
                return table[sci]
        for table in tables:
            for s in synonyms.get(k, []):
                if s["name"] in table and name_to_sp.get(s["name"]) == k:
                    return table[s["name"]]
        return None

    species, fossils, name_rows, langs, unknown_status = [], [], [], Counter(), set()
    for r in sorted(gbif, key=lambda r: (r.get("family") or "", r["canonicalName"])):
        sci, k = r["canonicalName"], str(r["key"])
        cands = sorted(sp_items.get(k, []), key=lambda it: (-it["links"], -len(it["labels"])))
        main = cands[0] if cands else {}
        # Wikidata bots copy the scientific name into many languages; keep only real common names.
        # The main item (most wiki pages) wins per language; other items fill gaps.
        sci_forms = {sci.lower()} | {s["name"].lower() for s in synonyms.get(k, [])}
        genus_starts = {f[:4] for f in sci_forms}

        def latin_name(label):
            """True for the scientific name, an old one, or a near miss of either ("Crocodilus lucius")."""
            low = AUTHORSHIP.sub(r"\1", label.strip()).lower()
            words = low.split()
            if low in sci_forms:
                return True
            if 2 <= len(words) <= 3 and words[0] in genera and all(w in epithets for w in words[1:]):
                return True  # a Latin name in another genus of the group ("Boulenophrys ..." for a Megophrys)
            return (low[:4] in genus_starts and 2 <= len(words) <= 3
                    and any(SequenceMatcher(None, low, f).ratio() >= 0.85 for f in sci_forms))

        names = {}
        for it in cands:
            for lang, v in it["labels"].items():
                if lang not in names and not latin_name(v):
                    names[lang] = v
        # English name: a label from an item filed under the accepted name, else the name GBIF's sources
        # use most often, else a label from an old-name item. (An old-name item first gave the green sea
        # turtle the name "Galapagos green turtle"; GBIF's first-listed name for the olive ridley is a slur.)
        own_en = next((it["labels"]["en"] for it in cands if sci in it["names"]
                       and it["labels"].get("en", "").strip() and not latin_name(it["labels"]["en"])), None)
        gbif_names = [v["vernacularName"] for v in r.get("vernacularNames", []) if v.get("language") == "eng"]
        gbif_en = most_used(gbif_names)
        # A Wikidata label no GBIF source uses, against a GBIF name three or more sources agree on, is
        # more likely vandalism than a better name (the European rabbit's label was once "Poponejo").
        lower = [n.strip().lower() for n in gbif_names]
        if own_en and gbif_en and own_en.strip().lower() not in lower and lower.count(gbif_en.lower()) >= 3:
            own_en = None
        if own_en or gbif_en:
            names["en"] = own_en or gbif_en
        pick = lambda f: next((it[f] for it in cands if it.get(f)), None)
        # IUCN status: items filed under the accepted name first, then GBIF, then old-name items. An old-name
        # item can describe a different, extinct animal (GBIF lists the extinct Cylindraspis indica as an old
        # name of the living Aldabra giant tortoise), so those never make a species extinct. When sources
        # disagree, a living assessment beats an extinct one: one extinct subspecies does not end the species.
        iucn = lambda its: [IUCN_STATUS[it["status"]] for it in its if it.get("status") in IUCN_STATUS]
        # The one exception: when GBIF itself marks the species extinct, an old-name item saying EX is
        # about this animal (the spectacled cormorant's item sits under a newer name). GBIF's own list
        # mixes national red lists with the global one, so it comes last, most common value.
        unknown_status.update(it["status"] for it in cands if it.get("status") and it["status"] not in IUCN_STATUS)
        found = (iucn([it for it in cands if sci in it["names"]])
                 or [s for s in iucn(cands) if s not in GONE or r.get("extinct")]
                 or [s for s in [most_used([GBIF_THREAT[t] for t in r.get("threatStatuses", []) if t in GBIF_THREAT])] if s])
        status = next((s for s in found if s not in GONE), found[0] if found else None)
        appearance, sources = traits.build_appearance(animal, dataset_rec(sci, k), wd_traits.get(main.get("qid")))
        note = traits.looks_note(animal, appearance)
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
            # True when GBIF is the only source that knows the name: no Wikidata item, no IUCN assessment.
            # Real for newly described species, but also where unflagged fossils and stale names collect.
            "gbifOnly": not cands and status is None,
            "synonyms": sorted({s["name"] for s in synonyms.get(k, [])} - {sci}),
            "names": dict(sorted(names.items())),
            "appearance": appearance,
            "sources": sources,
            "looksNote": note,
            "noteSource": traits.NOTE_SOURCE if note else None,
            "sticker": None,  # filled in once art exists: {"file": "stickers/<family>/<id>.webp", ...}
        }
        # GBIF marks fossil-only species extinct, but also living species that have a fossil record
        # (shortfin mako, thornback ray). Any IUCN assessment means the animal lived in modern times.
        if r.get("extinct") and status is None:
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
            "appearance": {k: traits.SOURCES[k] for k in ([traits.TRAIT_SOURCE[animal]] if animal in traits.TRAIT_SOURCE else []) + ["wikidata"]},
        },
    }
    write_records(data, "species", meta, species)
    write_records(data, "fossils", meta, fossils)
    if animal == "octopuses":
        write_worms_crosswalk(raw, data, species + fossils, refresh)
    write_names(data, name_rows, {r["id"]: r["taxonomy"]["family"] for r in species})

    with open(data / "checklist.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "scientificName", "en", "family", "genus", "iucnStatus", "gbif", "wikidata", "inaturalist", "nameLanguages", "gbifOnly"])
        for s in species:
            w.writerow([s["id"], s["scientificName"], s["en"] or "", s["taxonomy"]["family"], s["taxonomy"]["genus"],
                        s["iucnStatus"] or "", s["ids"]["gbif"], s["ids"]["wikidata"] or "",
                        s["ids"]["inaturalist"] or "", len(s["names"]), "yes" if s["gbifOnly"] else ""])

    families = Counter(s["taxonomy"]["family"] for s in species)
    stats = {
        "species": len(species),
        "fossil_species_set_aside": len(fossils),
        "families": len(families),
        "genera": len({s["taxonomy"]["genus"] for s in species}),
        "gbif_only": sum(1 for s in species if s["gbifOnly"]),
        "with_wikidata": sum(1 for s in species if s["ids"]["wikidata"]),
        "with_english_name": sum(1 for s in species if s["en"]),
        "with_inaturalist_id": sum(1 for s in species if s["ids"]["inaturalist"]),
        "with_appearance_data": sum(1 for s in species if traits.has_data(s["appearance"])),
        "with_looks_note": sum(1 for s in species if s["looksNote"]),
        "appearance_fields_filled": {f: sum(1 for s in species if s["appearance"].get(f) is not None)
                                     for f in traits.FIELDS[animal]},
        "appearance_from": dict(Counter(src for s in species for src in s["sources"])),
        "languages": len(langs),
        "top_languages": langs.most_common(20),
        "iucn": dict(Counter(s["iucnStatus"] or "none" for s in species).most_common()),
        "largest_families": dict(families.most_common(10)),
    }
    (data / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    if unknown_status - IUCN_IGNORED:
        sys.exit(f"Wikidata conservation status not in IUCN_STATUS: {sorted(unknown_status - IUCN_IGNORED)}")
    print(json.dumps(stats, ensure_ascii=False))


def table():
    """The README's group table, from each built group's stats.json."""
    print("| Group | Folder | Living species | Known only from GBIF | Fossil names set aside | Families | Languages | Built |")
    print("|---|---|---:|---:|---:|---:|---:|---|")
    total = 0
    for animal, (_, title) in ANIMALS.items():
        stats = ROOT / animal / "data" / "stats.json"
        if not stats.exists():
            continue
        s = json.loads(stats.read_text(encoding="utf-8"))
        if "gbif_only" not in s:
            sys.exit(f"{animal}/data was built by an older build.py: run python build.py {animal}")
        built =json.loads((ROOT / animal / "data" / "fossils.json").read_text(encoding="utf-8"))["built"]
        total += s["species"]
        print(f"| {title} | [`{animal}/`]({animal}/) | {s['species']:,} | {s['gbif_only']:,} | "
              f"{s['fossil_species_set_aside']:,} | {s['families']} | {s['languages']} | {built} |")
    print(f"\n{total:,} living species in all.")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args == ["table"]:
        sys.exit(table())
    if not args or args[0] not in ANIMALS:
        sys.exit(f"usage: python build.py <{'|'.join(ANIMALS)}|table> [--refresh]")
    build(args[0], refresh="--refresh" in sys.argv)
