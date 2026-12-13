# Mammal species library

A checklist of mammal species (class Mammalia, GBIF taxon 359) with names in many languages, identifiers and a small SVG portrait per species. Built 2026-12-13.

## Counts (from `data/stats.json`)

| What | Number |
|---|---|
| Species in the main checklist | 8,163 |
| Families | 214 |
| Genera | 1,607 |
| Languages with at least one name | 410 |
| Species with an English name | 6,693 |
| Species with a Wikidata item | 6,925 |
| Species with an iNaturalist ID | 5,723 |
| Species with body mass and diet from EltonTraits | 5,248 (5,253 with any appearance data; 5,251 of those from EltonTraits, 25 from Wikidata) |
| `gbifOnly` species (no Wikidata item and no IUCN status) | 1,230 |
| Conservative list (species minus `gbifOnly`) | 6,933 |
| Fossil species set aside in `fossils.json` | 12,806 |
| Marked extinct by IUCN | 86, plus 1 extinct in the wild |

IUCN status in the main list: LC 3,403, DD 759, VU 570, EN 557, NT 403, CR 235, EX 86, NE 6, EW 1, and 2,143 with no status.

## How this compares with published totals

The Mammal Diversity Database lists roughly 6,500 to 6,800 living species. The raw checklist here is 8,163, which is about 1,360 to 1,660 higher. The conservative list of 6,933 is about 130 to 430 above it.

The gap is mostly GBIF Backbone noise, not real extra species:
- The Backbone merges many sources and keeps split-off forms, old names and misspellings as accepted species. Examples in the `gbifOnly` set: `Capra caucasico`, `Gazella saudilla`, `Damaliscus phillipsi`.
- Some extinct and fossil genera are not flagged as fossil by GBIF. 17 species have family `Unknown`; most look like fossil or doubtful taxa (for example `Eosictis avinoffi`, `Leporidichnites malhaoi`, `Walshius pacificus`). Eight of them have an IUCN status or Wikidata item and so are not `gbifOnly`.
- The list includes 87 species IUCN marks as extinct (86) or extinct in the wild (1), for example Steller's sea cow, the thylacine and the sea mink (`Mustela macrodon`). They are kept because they have an IUCN assessment, and they carry `extinctionStatus`.

Use the `gbifOnly` column in `checklist.csv` (or `gbifOnly` in `species.json`) to get the conservative list.

## Files

- `data/checklist.csv`: `id, scientificName, en, family, genus, iucnStatus, gbif, wikidata, inaturalist, nameLanguages, gbifOnly`.
- `data/species.json`: full records with authority, taxonomy, identifiers, synonyms, names by language, body mass and diet where known, `extinctionStatus` and `gbifOnly`.
- `data/names.csv`: names by language.
- `data/fossils.json`: 12,806 species the library's filter treats as fossil-only, kept out of the main list.
- `data/stats.json`: the counts above.
- `svg/`: 8,163 small SVG portraits, one per species.
- `raw/`: cached downloads.

The largest data file is `species.json` at about 12.3 MB, so nothing is split by family.

## Checks run

- No duplicate `id` or GBIF key in the checklist or in `species.json`. No record has an empty family.
- 26 of the 29 names tested (checked again after the final rebuild) are present with a sensible English name and family: lion, tiger, blue whale, African bush elephant, human, house mouse, platypus, koala, polar bear, giant panda, common vampire bat, red kangaroo (as `Macropus rufus`), narwhal, aardvark, chimpanzee, grey wolf, bottlenose dolphin, Asian elephant, brown rat, giraffe and others. The three not found under the name tried were `Osphranter rufus` (the red kangaroo is listed as `Macropus rufus`), `Canis familiaris` (the dog is a form of `Canis lupus`) and `Mammuthus primigenius`.
- Woolly mammoth is in `fossils.json`, not the main list. Steller's sea cow, the thylacine and the sea mink are in the main list flagged EX. African bush elephant and blue whale are EN.
- No file in `data/` contains a local path or user name.

## Known gaps

- Many names are Wikidata labels with odd capitalization, for example "Polar Bear", "Red Kangaroo", "Domestic Cat", "Western Gorilla", "European Rabbit". Where three or more GBIF sources agree on a name, it replaces a Wikidata label no GBIF source uses (101 names changed).
- GBIF's search could not reach 36 of the 21,100 accepted mammal names. 21 of them were traced, and they are fossils under families GBIF marks doubtful. The other 15 were not traced.
- 1,470 species have no English name (406 of them are not `gbifOnly`).
- Human has no IUCN status. IUCN status prefers any Wikidata item over GBIF's list. The horse (`Equus caballus`) shows VU, which comes from the Wikidata item and is questionable for a domestic animal.
- Body mass exists for 5,253 species and diet for 5,248. Length and colour are almost empty (13 and 12 species).
- The SVGs use a shared stylized outline, not real anatomy.

## Rebuild

From the repository root: `python build.py mammals` then `python render_svg.py mammals`. GBIF's species search stops answering past an offset of 10,000, so `build.py` fetches one family at a time and caches each in `raw/pages/`, which lets an interrupted run resume. Pass `--refresh` only to re-download everything.

## Sources

- [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) (species list, taxonomy, synonyms).
- [Wikidata](https://www.wikidata.org/) (names, identifiers, IUCN status), CC0.
- [EltonTraits 1.0](https://doi.org/10.6084/m9.figshare.3559887.v1) (Wilman et al. 2014, Ecology), CC0, for body mass and diet.

Retain original dataset attribution when reusing the records.
