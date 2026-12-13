# Crocodilian species library

A checklist of crocodiles, alligators, caimans and gharials (Crocodylia, GBIF key 11493978): 36 entries in 3 families and 9 genera, with names in 130 languages. 28 entries have an English name, 30 have a Wikidata ID and 27 have an iNaturalist ID. IUCN status: 12 LC, 3 VU, 1 EN, 7 CR, 13 not assessed. Families: Crocodylidae (25 entries), Alligatoridae (9) and Gavialidae (2).

Files:

- [data/species.json](data/species.json): one record per entry, with names, identifiers, synonyms and sources.
- [data/checklist.csv](data/checklist.csv): the same entries as a flat table, including a `gbifOnly` column.
- [data/names.csv](data/names.csv): one row per entry per language.
- [data/fossils.json](data/fossils.json): 201 fossil-only species set aside from the main list.
- [data/stats.json](data/stats.json): the counts above.
- [svg/](svg/): 36 portrait drawings, one SVG per entry, named by the record `id`. They are stylized drawings from a shared outline, not photos or accurate portraits. The `sticker` field in `species.json` is still `null` for every entry.

A conservative list: each record has a boolean `gbifOnly`, true when the entry has no Wikidata item and no IUCN status. 6 entries are flagged: Alligator missisipensis, Crocodilus stavelianus, Crocodylus americanus, Crocodylus lowingae, Crocodylus selaslophensis and Crocodylus shireenae. Dropping them leaves 30 entries, against the 26 to 28 living species usually published.

Spot checks: American alligator, Chinese alligator, Nile crocodile, saltwater crocodile, gharial, false gharial, spectacled caiman, black caiman and American crocodile are all present with an English name and family.

Known gaps:

- GBIF lists all 36 entries as accepted species, but some are not living species a reader would expect. Even after the `gbifOnly` filter, three more look wrong: Crocodylus lucius and Crocodylus raninus (a Wikidata item, but no IUCN status and no English name) and Crocodilus priscus (filed under Gavialidae, with a Wikidata item but no IUCN status and no English name). Crocodylus americanus is also flagged: it carries the English name "American crocodile", the same as Crocodylus acutus, and has no IUCN status. I did not check the status of these names beyond the data in the files, so treat the 30-entry list as an upper bound.
- `taxonomy.order` is `null` for every record. GBIF files Crocodylia as a class, with no order above the family.
- Tomistoma schlegelii sits in Crocodylidae because that is how GBIF has it.
- 8 entries have no English name.
- No entry has appearance data, so the drawings use only the shared outline.

Rebuild from the repository root with `python build.py crocodilians`, then `python render_svg.py crocodilians` for the drawings. Pass `--refresh` to the first command to download current source data.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) for the species list, and [Wikidata](https://www.wikidata.org/) (CC0) for names and IDs.
