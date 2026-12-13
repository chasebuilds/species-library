# species-library

Every living species of one animal group, one folder per group, with names in as many languages as
exist. Art comes later: each record has a `sticker` slot that stays `null` until an illustration exists.

| Group | Folder | Species | Families | Languages | Built |
|---|---|---|---|---|---|
| Frogs and toads (order Anura) | [`frogs/`](frogs/) | 7,697 | 58 | 179 | 2026-11-30 |

## Octopuses

The [octopus collection](octopuses/README.md) includes 377 species, names in 85 languages and a WoRMS name crosswalk. Download [gallery.html](gallery.html) and select Octopuses to browse the collection offline.

## Kentucky flight calendar

Browse 2025 adult butterfly and moth sightings by county and month in the [Kentucky flight calendar](butterflies-moths/kentucky-calendar/README.md).

## American bullfrog food web

[Browse cited feeding records](frogs/bullfrog-food-web/README.md) from GloBI in both directions.

## Kentucky frog atlas

[Explore county and month sightings](frogs/kentucky-atlas/README.md) using the frog collection.

## Build a group

```
python build.py frogs            # uses the cached downloads in frogs/raw/
python build.py frogs --refresh  # download everything again
```

Standard library only, no installs. A fresh build takes about 10 minutes (GBIF + Wikidata).

Add a new animal by adding one line to `ANIMALS` in `build.py`: the folder name and the group's
GBIF backbone key (look it up at `https://api.gbif.org/v1/species/match?name=<Group>`).

## Files in each group folder

| File | What it is |
|---|---|
| `data/species.json` | One record per living species (full data, see below). |
| `data/checklist.csv` | Same species as a flat table: name, family, genus, IUCN status, IDs, how many languages. |
| `data/names.csv` | One row per species per language: `id, scientificName, lang, name`. |
| `data/fossils.json` | Fossil-only species, kept out of the main list. |
| `data/stats.json` | Counts: species, families, languages, IUCN breakdown, biggest families. |
| `raw/` | Cached API downloads (local only, not in the repo; `--refresh` recreates them). |

## A record

```json
{
 "id": "Lithobates_catesbeianus",
 "scientificName": "Lithobates catesbeianus",
 "authority": "(Shaw, 1802)",
 "en": "American Bullfrog",
 "taxonomy": {"order": "Anura", "family": "Ranidae", "genus": "Lithobates"},
 "iucnStatus": "LC",
 "extinctionStatus": null,
 "ids": {"gbif": 2427091, "wikidata": "Q159404", "inaturalist": "65979", "iucn": "58565", ...},
 "synonyms": ["Rana catesbeiana", ...],
 "names": {"de": "Nordamerikanischer Ochsenfrosch", "fr": "Ouaouaron", "ja": "ウシガエル", ...},
 "sticker": null
}
```

- `id` is the scientific name with `_`, and will be the sticker file name: `stickers/<family>/<id>.webp`.
- `names` uses Wikidata language codes (`en`, `zh-hans`, `pt-br`, ...).
- `iucnStatus`: LC, NT, VU, EN, CR, EW, EX, DD, NE, or null when nobody has assessed it.
- `extinctionStatus` is set for species the IUCN lists as extinct (EX) or extinct in the wild (EW).
  They stay in the main list.

## Where the data comes from

- **Species list:** [GBIF Backbone Taxonomy](https://www.gbif.org/dataset/d7dddbf4-2cf0-4f39-9b2a-bb099caae36c).
  For frogs its source is Amphibian Species of the World. Accepted species only, hybrids and
  `sp.` placeholders dropped.
- **Names and IDs:** [Wikidata](https://www.wikidata.org/) (CC0). Matched on GBIF ID and scientific
  name, including old names: Wikidata often keeps the well-known item under an older name (the
  bullfrog's main item is filed as *Rana catesbeiana*). When several items match one species, the
  one with the most Wikipedia pages wins and the others fill in missing languages.
- Labels that are just the scientific name copied into another language (bots did this for
  thousands of species) are thrown out, so `names` holds real common names only.

## Known gaps

- 1,516 of 7,697 species have no English common name, and many small, recently described frogs have no
  common name in any language. That is a fact about the species, not a missing download.
- Names come from Wikidata volunteers. Most are right; some are rare or regional. A few languages
  are mostly bot-made: Navajo (`nv`, 1,699 frogs) and Egyptian Arabic (`arz`) often hold a generic
  word or the Latin name in another script, not a real local name. Filter them out if that matters.
- 194 species (3%) had no Wikidata item at all, so they only have GBIF data and maybe an English name.
- Taxonomy follows GBIF, which lags a little behind Amphibian Species of the World.
  AmphibiaWeb's own download sits behind a human check, so it is not used.

## License

Data: MIT for this compilation. Wikidata content is CC0. GBIF backbone: CC BY 4.0, cite
"GBIF Secretariat. GBIF Backbone Taxonomy. https://doi.org/10.15468/39omei".
