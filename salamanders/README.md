# Salamander species library

A checklist of living salamanders and newts (order Caudata, GBIF key 953): 795 species in 9 families and 72 genera, with names in 128 languages. 774 species have an English name, 786 have a Wikidata ID and 730 have an iNaturalist ID. IUCN status in the list: 218 LC, 106 VU, 183 EN, 129 CR, 68 NT, 47 DD, 2 EX, 42 not assessed. The biggest family is Plethodontidae (500 species), then Salamandridae (136) and Hynobiidae (93).

Files:

- [data/species.json](data/species.json): one record per species, with names, identifiers, synonyms and sources.
- [data/checklist.csv](data/checklist.csv): the same species as a flat table, including a `gbifOnly` column.
- [data/names.csv](data/names.csv): one row per species per language.
- [data/fossils.json](data/fossils.json): 117 fossil-only species set aside from the main list.
- [data/stats.json](data/stats.json): the counts above.
- [svg/](svg/): 795 portrait drawings, one SVG per species, named by the record `id`. They are stylized drawings from a shared outline, not photos or accurate portraits. The `sticker` field in `species.json` is still `null` for every species.

A conservative list: each record has a boolean `gbifOnly`, true when the species has no Wikidata item and no IUCN status. 6 species are flagged: Pseudohynobius kuangkoushuiensis, Thorius pennatribus, Airophrys balia, Owensus arktoperates, Tylototriton lizhengchangi and Tylototriton sini. Drop them (789 species left) if you want only species a second source also knows.

Spot checks: axolotl, Chinese giant salamander, hellbender, fire salamander, eastern newt, tiger salamander, olm, mudpuppy, eastern red-backed salamander and the great crested newt are all present, each with an English name and the expected family. The great crested newt's English name is "Crested newt".

Known gaps:

- The list has 795 species. AmphibiaWeb reports roughly 820, so the list is a little smaller. The source is the GBIF Backbone (built from Amphibian Species of the World), which lags the newest descriptions and counts some groups differently. I did not trace the gap species by species.
- Placeholder names such as "Genus spec" and "Ambystoma unisexual" are dropped by the build.
- 21 species have no English name, and 9 have no Wikidata ID.
- Only one species has appearance data (mass and length from Wikidata), so the drawings do not encode real colors for almost all species.

Rebuild from the repository root with `python build.py salamanders`, then `python render_svg.py salamanders` for the drawings. Pass `--refresh` to the first command to download current source data.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) for the species list, and [Wikidata](https://www.wikidata.org/) (CC0) for names and IDs.
