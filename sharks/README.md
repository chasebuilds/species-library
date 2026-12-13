# Shark, ray and skate species library

A checklist of sharks, rays and skates (class Elasmobranchii) built from the GBIF Backbone Taxonomy, with names and identifiers from Wikidata. The main checklist, [data/checklist.csv](data/checklist.csv), has 1,588 species in 75 families and 268 genera. [data/names.csv](data/names.csv) holds 9,866 names in 164 languages, and 1,247 species have an English name. 1,357 species link to a Wikidata item, 1,215 to iNaturalist, and 1,201 carry an IUCN Red List status.

The list is not a clean count of living species. 227 records are flagged `gbifOnly`. Drop them for a conservative list of 1,361 species. See "Known gaps" below.

## Files

- [data/checklist.csv](data/checklist.csv): one row per species with English name, family, genus, IUCN status, the GBIF, Wikidata and iNaturalist IDs, the number of name languages and the `gbifOnly` flag.
- [data/species.json](data/species.json): full records with order, authority, identifiers, `gbifOnly`, synonyms, names in every language and source fields.
- [data/names.csv](data/names.csv): species, language code and name. Labels that are only a Latin name with an author and year, or a Latin name in another genus, are not counted as common names.
- [data/fossils.json](data/fossils.json): 1,862 records that GBIF marks extinct and that have no IUCN status from any source, set aside from the main list. A species GBIF marks extinct stays in the main list if it has an IUCN assessment.
- [data/stats.json](data/stats.json): the counts quoted here.
- `svg/`: 1,588 small stylized portraits, one per species, drawn by code. Sharks get a torpedo body with fins, rays and skates get a diamond disc with a tail. Only three species have recorded appearance data (mass, length or colour from Wikidata), so most portraits use default proportions and colours. They are not exact depictions.
- `raw/`: cached source downloads used by the build.

## Known gaps

**The species count is still higher than published totals.** Published figures for living sharks, rays and skates are roughly 1,200 to 1,300 (about 540 sharks and 650 or more rays and skates). The main list has 1,588. By order it holds 704 shark species and 854 rays and skates (my sums of the order counts in the data), and 30 records have no order.

**`gbifOnly` is the way to get a conservative list.** A record is `gbifOnly` when it has no Wikidata item and no IUCN status, so the only evidence that it exists is the GBIF Backbone. 227 records are flagged. The other 1,361 each have a Wikidata item or an IUCN status. All 227 have zero GBIF occurrence records, and only 6 have an English name. The bucket mixes these kinds of names:

- **Fossil taxa GBIF did not mark extinct.** 61 of the 227 are in genera with no IUCN-assessed species, for example Asteracanthus (8 records), Strophodus and Lissodus. 8 have family "Unknown".
- **Old nominal names GBIF still accepts.** Examples: Squalus cirratus (the nurse shark's old name), Raja fasciata, Raja uarnata, Carcharias javanicus, Squalus lamia. 21 of the 227 are also listed as a synonym of another record in the main list (29 across the whole list). The biggest groups are Squalus (40 records) and Raja (37).
- **A few valid living species with no assessment yet**, such as Neotrygon malaccensis (described 2017). Dropping `gbifOnly` loses these.

In a 40-record sample I drew from an earlier build of the same bucket, about 17 were fossil taxa, about 17 were old names or synonyms, and 2 to 3 looked like valid living species. I judged that from names and authorities, not from a taxonomy check, and I did not repeat it on the current file.

**Living rays filed as fossils.** Myliobatis australis (Australian bull ray) and Dasyatis hastata are in `fossils.json` because GBIF marks them extinct and no source gives them a status. Both are living rays. Neither is in the main list.

**Other gaps.**
- 387 species have no IUCN status. The zebra shark is one of them.
- 12 records have family "Unknown" and 30 have no order, mostly fossil taxa.
- Appearance data is almost empty: 3 species have any, and none have colours.
- Some English names keep source capitalization, for example "Blue Shark" and "Bull shark".
- 13 records in the main list carry GBIF's extinct flag and stay because they have an IUCN assessment. Their GBIF flag reflects a fossil record, not extinction.

**Checked species.** Shortfin mako (Isurus oxyrinchus, EN, English name "shortfin mako"), largetooth sawfish (Pristis pristis, CR) and thornback ray (Raja clavata, NT) are in the main list and are not `gbifOnly`. Giant oceanic manta ray (Mobula birostris) is EN, whale shark EN, great white shark VU. The zebra shark is filed as Stegostoma fasciatum (family Stegostomatidae, English name "zebra shark") with no IUCN status. Stegostoma tigrinum is not a record, but "Stegostoma tigrinum naucum" is listed as a synonym of the zebra shark.

**Megalodon** is in `fossils.json` as "Carcharias megalodon" (GBIF's accepted name), not in the main list. "Otodus megalodon" and "Carcharocles megalodon" are not main records.

A check of the data files found no duplicate `id` values, no empty family fields, and no local paths or user names.

## Rebuild

From the repository root, run `python build.py sharks` and `python render_svg.py sharks`. Pass `--refresh` to the first command to download current source data.

## Sources

- Species list: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei), taxon 121.
- Names and identifiers: [Wikidata](https://www.wikidata.org/) (CC0), matched by GBIF ID and scientific name, synonyms included.
- Appearance fields: Wikidata properties for mass, length and colour.

Keep the original dataset attribution when you reuse the records.
