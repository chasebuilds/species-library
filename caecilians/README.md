# Caecilian species library

A checklist of living caecilians (order Gymnophiona, GBIF key 775): 215 species in 11 families and 33 genera, with names in 39 languages. 191 species have an English name, 213 have a Wikidata ID and 208 have an iNaturalist ID. IUCN status in the list: 87 LC, 4 NT, 4 VU, 15 EN, 4 CR, 93 DD, 8 not assessed. The biggest families are Ichthyophiidae (57 species), Caeciliidae (45) and Siphonopidae (27).

Files:

- [data/species.json](data/species.json): one record per species, with names, identifiers, synonyms and sources.
- [data/checklist.csv](data/checklist.csv): the same species as a flat table, including a `gbifOnly` column.
- [data/names.csv](data/names.csv): one row per species per language.
- [data/fossils.json](data/fossils.json): 19 fossil-only species set aside from the main list.
- [data/stats.json](data/stats.json): the counts above.
- [svg/](svg/): 215 portrait drawings, one SVG per species, named by the record `id`. They are stylized drawings from a shared outline, not photos or accurate portraits. The `sticker` field in `species.json` is still `null` for every species.

A conservative list: each record has a boolean `gbifOnly`, true when the species has no Wikidata item and no IUCN status. 2 species are flagged: Albanerpeton ektopistikon and Caecilia hypocyana. Drop them (213 species left) if you want only species a second source also knows.

Spot checks: the Rio Cauca caecilian (Typhlonectes natans), Ichthyophis glutinosus (English name "Ceylon Caecilian"), Dermophis mexicanus (English name "Mexican Caecilian") and Siphonops annulatus are all present with sensible names and families.

Known gaps:

- The list has 215 species. AmphibiaWeb reports roughly 220, so the list is a few short. I did not trace the gap species by species.
- One fossil is still in the main list: Albanerpeton ektopistikon (family Albanerpetontidae, no IUCN status, no Wikidata item, flagged `gbifOnly`). Albanerpetontids are an extinct group, not caecilians, but GBIF files them under Gymnophiona. The 16 other Albanerpetontidae species were set aside correctly, so dropping the `gbifOnly` records removes this one.
- 24 species have no English name.
- 93 species are listed as Data Deficient, so many conservation statuses say little.
- No species has appearance data, so the drawings use only the shared outline.

Rebuild from the repository root with `python build.py caecilians`, then `python render_svg.py caecilians` for the drawings. Pass `--refresh` to the first command to download current source data.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) for the species list, and [Wikidata](https://www.wikidata.org/) (CC0) for names and IDs.
