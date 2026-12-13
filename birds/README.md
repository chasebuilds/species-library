# Bird species library

A checklist of 12,616 bird species (class Aves) from the GBIF Backbone Taxonomy, with names and identifiers from Wikidata and body measurements from AVONET. It covers 251 families and 2,522 genera. [names.csv](data/names.csv) has names in 370 languages, including an English name for 11,386 species. Each species has a small stylized SVG portrait in [svg/](svg/).

## Which number to use

12,616 is higher than the roughly 11,000 species in the IOC World Bird List and Clements. The gap comes from three sources:

- 165 species are extinct or extinct in the wild (160 IUCN EX, 5 EW), for example the dodo, passenger pigeon and great auk. They are flagged in `extinctionStatus` and kept in the list.
- 969 species are `gbifOnly`: GBIF lists them, but they have no Wikidata item and no IUCN status. Many are old or alternate GBIF names and names not accepted by IOC or Clements. I did not check them one by one.
- GBIF follows its own taxonomy, which splits some species that IOC and Clements keep together.

For a conservative list, take species minus `gbifOnly`: 11,647 species. Removing the 165 extinct ones as well leaves 11,482, close to the published figures. Both numbers were computed from `species.json`. IUCN status comes from Wikidata when any item has one, and otherwise from GBIF's most common value. The 9 recently extinct birds whose Wikidata item sits under a newer name (for example the spectacled cormorant) are in the main list as EX, not in `fossils.json`. The `gbifOnly` flag is in each record, in a `gbifOnly` column of `checklist.csv` and as `gbif_only` in `stats.json`.

## Files

| File | What it is |
|---|---|
| `data/species.json` | All 12,616 species in one file (about 30 MB, not split). Names, IDs, synonyms, appearance, source fields. |
| `data/checklist.csv` | Flat table: name, family, genus, IUCN status, IDs, language count, `gbifOnly`. |
| `data/names.csv` | One row per species per language (about 18 MB). |
| `data/fossils.json` | 1,884 fossil-only species set aside from the main list. |
| `data/stats.json` | Counts and breakdowns. |
| `svg/` | 12,616 SVG portraits, each about 1 KB or less (12.3 MB in total). |
| `raw/` | Cached downloads, local only. |

## Appearance data

10,966 species have appearance data and 10,965 have a looks note. Measurements come from AVONET (Tobias et al. 2022, Ecology Letters): body mass, beak length, width and depth, wing, tail and tarsus length, habitat and trophic niche. Another 52 records got appearance fields from Wikidata. Almost no species have a sourced colour (14) or body length (8), so the SVGs use a shared stylized outline. 12 extinct species also have AVONET measurements.

## Known gaps

- 1,731 species have no IUCN status, and 969 of them are the `gbifOnly` names.
- 53 species have the family `Unknown` (44 of them are `gbifOnly`) and 52 have no order. They are mostly old or placeholder genus names.
- English names are inconsistent in case. For example "bald eagle" and "mallard" are lowercase, while "Emperor Penguin" is title case. This comes from Wikidata labels.
- Some English names differ from the usual field-guide name, for example "Western Barn Owl" and "Northern Raven" for the barn owl and common raven, and "South Island Takahe" for the takahe. Where no GBIF source uses a Wikidata label, a name that three or more GBIF sources agree on wins.
- GBIF's search could not reach 12 of the 14,641 accepted names. They likely sit under families GBIF marks doubtful, and they are not in the list.
- Taxonomy is GBIF's, so splits and lumps differ from IOC and Clements.

## Rebuild

From the repository root:

```
python build.py birds
python render_svg.py birds
```

The first build takes several hours because of GBIF rate limits. GBIF is fetched one family at a time and cached in `raw/`, so an interrupted build resumes. AVONET is downloaded into `traits_raw/avonet/` if missing. Pass `--refresh` only to download everything again.

## Sources

- [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei)
- [Wikidata](https://www.wikidata.org/) (CC0): names, languages and identifiers
- AVONET: Tobias et al. 2022, Ecology Letters (CC BY 4.0)

Retain the original attribution when reusing the records.
