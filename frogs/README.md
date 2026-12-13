# Frog species library

Browse the Frogs and toads tab in the downloaded [offline gallery](../gallery.html). The [checklist](data/checklist.csv) has 7,659 living species of frogs and toads (order Anura) in 57 families and 463 genera. [names.csv](data/names.csv) has common names in 178 languages, including an English name for 6,162 species. [species.json](data/species.json) holds the full records: names, identifiers, old names, IUCN status and body size where known. There is one stylized portrait per species in `svg/` (7,659 files).

The checklist follows GBIF Backbone Taxonomy, order Anura (key 952), whose own source for frogs is Amphibian Species of the World. 130 fossil-only species are kept apart in [fossils.json](data/fossils.json).

## Counts

- IUCN status: 3,395 LC, 382 NT, 694 VU, 1,096 EN, 640 CR, 803 DD, 33 EX, 2 EW, 4 NE, and 610 with no status in any source. The 35 extinct and extinct-in-the-wild species stay in the main list with `extinctionStatus` set (the golden toad is one).
- 7,503 species have a Wikidata item and 6,836 an iNaturalist ID.
- Body length is known for 4,519 species and body mass for 506, from AmphiBIO. Those 4,529 species get a portrait scaled by size and a one-sentence `looksNote`; the rest use a default size. Only 2 species have a sourced colour.

## A conservative list

130 species carry `gbifOnly: true`: GBIF is the only source that knows the name (no Wikidata item, no IUCN assessment). Many are real, recently described frogs that Wikidata has not caught up with. Some are stale names. Leave them out for a conservative list of 7,529.

## Known gaps

- 1,497 species have no English common name. Many small, recently described frogs have no common name in any language. That is a fact about the species, not a missing download.
- Navajo (`nv`) and Egyptian Arabic (`arz`) labels are mostly bot-made and often hold a generic word, not a real local name.
- Taxonomy follows GBIF, which lags a little behind Amphibian Species of the World. AmphibiaWeb's own download sits behind a human check, so it is not used.
- An earlier build counted 38 placeholder names such as "Bufo spec" as species (7,697 in all). They are dropped now.

From the repository root, run `python build.py frogs` and `python render_svg.py frogs`. Pass `--refresh` to the first command to download current source data.

The [Kentucky frog atlas](kentucky-atlas/README.md) and the [American bullfrog food web](bullfrog-food-web/README.md) build on this folder.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) (CC BY 4.0), [Wikidata](https://www.wikidata.org/) (CC0), and [AmphiBIO v1](https://doi.org/10.6084/m9.figshare.4644424.v5) (Oliveira et al. 2017, CC BY 4.0). Retain original dataset attribution when reusing the records.
