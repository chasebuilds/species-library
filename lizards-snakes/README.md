# Lizard and snake species library

Browse the Lizards and snakes tab in the downloaded [offline gallery](../gallery.html). The [checklist](data/checklist.csv) covers 12,244 living species in 73 families and 1,185 genera, from the GBIF Backbone Taxonomy taxon Squamata (key 11592253). [names.csv](data/names.csv) has names in 245 languages, including English names for 10,654 species.

Counting by family, about 7,700 are lizards, 4,300 are snakes and 200 are worm lizards (amphisbaenians). The Reptile Database lists roughly 11,800 squamates (about 7,500 lizards, 4,100 snakes, 200 amphisbaenians). This list is about 4 percent larger. GBIF keeps some names that other checklists treat as synonyms, and it counts species that are newly described or split.

## Conservative list

Each record has a boolean `gbifOnly`. It is true when the species has no Wikidata item and no IUCN status, which means GBIF is the only source that knows it. 560 species are `gbifOnly`. Drop them (the `gbifOnly` column in `checklist.csv`, or `gbif_only` in `stats.json`) and 11,684 species remain, which sits close to the Reptile Database figure. Use that number if you want a conservative count.

## Files in `data/`

- `checklist.csv`: one row per species, with IDs, family, genus, IUCN status and `gbifOnly`.
- `species.json`: names, identifiers, synonyms and source fields for every species (11.2 MB, one file).
- `names.csv`: species names by language.
- `fossils.json`: 453 records that the library's filter set aside as fossil-only (Titanoboa cerrejonensis is here). A species GBIF marks extinct stays in the main list if it has any IUCN assessment, so the main list holds 24 extinct and 2 extinct-in-the-wild species.
- `stats.json`: the counts used here.

`svg/` has one stylized portrait per species (12,244 files). Snake and limbless families get a coiled outline and the rest get a four-legged outline. These are shared shapes, not drawings of each species.

## Known gaps

- The `order` field in every record's `taxonomy` block is null. GBIF reports Squamata as a class, so no order is filled. The family and genus fields are filled for all records.
- Families that other taxonomies split out (Dipsadidae, Natricidae, Erycidae, Charinidae and similar) do not appear. GBIF files those species under Colubridae (2,186 species) and Boidae. That is why Colubridae is the largest family.
- 2,277 species have no IUCN status, and 1,460 more are Data Deficient.
- 1,590 species have no English name.
- Appearance data is sparse: only 182 species have sourced mass, length or colour from Wikidata.
- Limbless species inside families that otherwise have legs (for example the slow worm and glass lizards in Anguidae) are drawn with four legs.
- Mosasaurs such as Mosasaurus hoffmannii are in neither file, because GBIF does not file them under Squamata. Only Titanoboa cerrejonensis is in `fossils.json`.

## Rebuild

From the repository root, run `python build.py lizards-snakes`, then `python render_svg.py lizards-snakes`. Downloads are cached in `raw/`; pass `--refresh` to the first command to fetch current source data. A full download takes about an hour.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) for the species list, and [Wikidata](https://www.wikidata.org/) (CC0) for names and identifiers. Retain original dataset attribution when reusing the records.
